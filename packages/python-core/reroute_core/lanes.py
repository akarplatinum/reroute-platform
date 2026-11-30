"""One ASIN, one lane, one time — the arbiter that stops three services buying the same fact.

THE PROBLEM THIS EXISTS FOR
---------------------------
There are now three independent ways to learn what an ASIN sells per month, and they have nothing
in common except the bill:

    keepa      1 token/ASIN. 20 tokens/min, hard. The highest-trust figure there is.
    vendor     1-10 credits/page across 6 badge-capable accounts. Free, but finite and mostly
               NON-RENEWING — 22,043 of the 26,460 pages never come back once spent.
    spapi      free, but structurally cannot answer this question at all. It owns offers.

Left alone, all three walk the same `sales_rank ASC` worklist, because that is the correct order
for every one of them. So the same head-of-queue ASIN gets bought three times: once for a token,
once for a Crawlbase request, once for an Oxylabs result. The rows are idempotent so the DATA stays
right — which is exactly why nobody notices. What is destroyed is budget, and it is destroyed
silently, in the order that costs the most.

The `harvest_queue.status` column cannot fix this. It is one field describing one lane's progress
(offers), it moves forward only, and it has no notion of who is holding a row right now.

WHAT THIS DOES
--------------
A single claim table, keyed on ASIN, spanning every lane. To work an ASIN you must hold its claim;
claims expire so a killed worker cannot deadlock the queue; and `already_satisfied()` refuses to
hand out a claim for a fact the database already has.

    from core import lanes
    for asin in lanes.next_batch(db, "vendor", worker="crawlbase-1", size=200):
        ...
        lanes.release(db, asin, worker="crawlbase-1", got=True)

WHY A LOCAL TABLE AND NOT KV
----------------------------
`core/checkpoint.py` keeps the *sweep cursor* in Cloudflare KV, and says plainly that its leases are
advisory because KV is eventually consistent. That is the right trade for a cursor: a collision
costs duplicate free SP-API quota. It is the wrong trade here, because a collision costs a
non-renewing credit. SQLite gives a real atomic compare-and-set on one box, and one box is where
every one of these passes runs.

THE RULE THAT IS EASY TO GET WRONG
----------------------------------
Releasing with `got=False` must NOT mark the ASIN done. A page source that comes back empty has
proved nothing — Amazon serves blocked clients a full-size page with the badge stripped 15% of the
time. `release(got=False)` therefore frees the claim and leaves the row exactly as it was, so a
different lane can try. Only a positive reading closes an ASIN. This is the same asymmetry
DATA_STANDARD.md §6 states for `no_badge`, enforced here instead of remembered.
"""
from __future__ import annotations

import sqlite3
import time

# How long a lane may hold an ASIN before another lane may take it. Sized to the slowest realistic
# fetch: a 2.6MB raw-HTML page through a queued vendor with retries, not a structured 24KB call.
CLAIM_TTL = 900

# The head of the rank-ordered queue is nearly worthless, and `sales_rank ASC` serves it first.
#
# MEASURED on RANDOM worklist draws, 2026-08-06 — 40 ASINs per band, badge present:
#
#     rank 1-10          8%    (193 rows left)      <- served FIRST by ASC
#     rank 11-100        6%    (3,537 rows)         <- served SECOND
#     rank 101-1k       65%    (20,852 rows)
#     rank 1k-10k       60%    (64,888 rows)
#     rank 10k-100k     62%    (155,155 rows)
#     rank 100k+        18%    (12,698 rows)
#
# The draw has to be random. An earlier version of this table used the bake-off's numbers for the
# upper bands and read 86-100% there, because those ASINs were HAND-PICKED for carrying a badge.
# Comparing a random sample against a curated one and calling the gap a band effect is how a
# non-renewing allowance gets committed to the wrong queue.
#
# WHY THE FIRST TWO BANDS FAIL. `listings.sales_rank` is `SalesRankings[0].Rank` from SP-API, and
# that entry is only sometimes the broad category. Where an ASIN is ranked solely in a narrow node,
# "rank 5" is fifth in a tiny subcategory — no volume, and Amazon prints no "bought in past month"
# below roughly 50 units. `rank_node` would separate the two but is set on 4,694 of 367,453 rows,
# so the band stands in for the node. Sampled from that band: "The Frighteners [Limited Edition]
# [4K Ultra HD]" — a complete 623KB page with no badge in it. Not blocked, not stripped: it has none.
#
# Skipping ranks 1-100 costs 3,730 rows and about 250 badges. It moves the sweep's yield from 6-8%
# to ~62%, and there are 240,895 rows in the good band against 51,463 pages of budget — so the floor
# costs nothing that the budget would ever have reached. ASC then walks 101 upward and never gets as
# far as the 100k+ band, which is why no ceiling is needed here.
MIN_SALES_RANK = 100

# Which lanes may answer which question. A lane asking for a fact it structurally cannot produce is
# a bug worth failing on rather than a request worth serving — spapi has no units, and pointing the
# units sweep at it would burn a day discovering that.
LANE_ANSWERS = {
    "vendor": "units",
    "keepa": "units",
    "spapi": "offers",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS asin_claim (
  asin       TEXT PRIMARY KEY,
  lane       TEXT NOT NULL,
  worker     TEXT NOT NULL,
  fact       TEXT NOT NULL,
  claimed_at INTEGER NOT NULL,
  expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_asin_claim_exp ON asin_claim(expires_at);

-- Created here, POPULATED by analysis/brand_priority.py. `next_batch` LEFT JOINs it to order the
-- units lane brand-first, and a missing table would raise on every claim in a fresh database — a
-- test DB, a scratch copy, the relay's staging file. Empty is a valid state and means exactly what
-- it should: no brand has proven reseller revenue yet, so fall back to rank order.
CREATE TABLE IF NOT EXISTS brand_priority (
  brand         TEXT PRIMARY KEY,
  tp_rev_cents  INTEGER NOT NULL DEFAULT 0,
  measured      INTEGER NOT NULL DEFAULT 0,
  todo          INTEGER NOT NULL DEFAULT 0,
  updated_at    TEXT
);
CREATE INDEX IF NOT EXISTS idx_bp_rev ON brand_priority(tp_rev_cents DESC);

-- HOW MANY TIMES WE HAVE ALREADY PAID FOR THIS ASIN. Not "does it have a badge" — that question
-- stays unanswered on purpose (rule 1: Amazon serves a suspicious client a full-size page with the
-- figure removed, so one empty read proves nothing and must never retire a row).
--
-- But recording NOTHING has its own cost, and it is not small. A missing badge frees the claim and
-- leaves the row exactly as it was, so the ASIN returns to the head of a rank-ordered queue and is
-- bought again. Measured 2026-08-06: 96% of the worklist head had already been fetched, every one
-- of them had yielded nothing, and 258 of 300 had been paid for MORE THAN ONCE. Across every run,
-- 1,058 ASINs bought twice or more. That is why a sweep that measured 91% on fresh rows fell to 2%
-- on the head — the head had filled with everything that had already failed.
--
-- So: count the attempts, claim nothing about the result, and let the ORDER carry the weight.
-- Never-tried rows go first; a row tried three times goes last, not in the bin.
CREATE TABLE IF NOT EXISTS units_attempt (
  asin      TEXT PRIMARY KEY,
  attempts  INTEGER NOT NULL DEFAULT 0,
  last_at   TEXT
);
"""


def ensure(db: sqlite3.Connection) -> None:
    db.executescript(SCHEMA)


def already_satisfied(db: sqlite3.Connection, asin: str, fact: str) -> bool:
    """Is the fact already in the database? The cheapest request is the one not made.

    `monthly_units IS NOT NULL` is the test, never `units_source IS NOT NULL` — the latter counts
    "we looked and found nothing" as an answer, which would permanently retire an ASIN nobody has
    actually measured. DATA_STANDARD.md §5 spells this out; it is repeated here because this is the
    function that would otherwise silently act on the wrong one.
    """
    if fact == "units":
        r = db.execute("SELECT monthly_units FROM listings WHERE asin=?", (asin,)).fetchone()
        return bool(r and r[0] is not None)
    if fact == "offers":
        r = db.execute("SELECT offer_count FROM listings WHERE asin=?", (asin,)).fetchone()
        return bool(r and r[0] is not None and r[0] > 0)
    return False


def claim(db: sqlite3.Connection, asin: str, lane: str, worker: str,
          ttl: int = CLAIM_TTL) -> bool:
    """Take exclusive ownership of one ASIN. True if we got it.

    The INSERT and the expiry check are one statement on purpose. Read-then-write would leave a
    window in which two lanes both see a free row — which is the exact race this file exists to
    close, and it would show up as a double-spend rather than as an error.
    """
    fact = LANE_ANSWERS.get(lane)
    if fact is None:
        raise ValueError(f"unknown lane {lane!r} — expected one of {sorted(LANE_ANSWERS)}")
    if already_satisfied(db, asin, fact):
        return False
    now = int(time.time())
    cur = db.execute(
        "INSERT INTO asin_claim (asin, lane, worker, fact, claimed_at, expires_at) "
        "VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(asin) DO UPDATE SET "
        "  lane=excluded.lane, worker=excluded.worker, fact=excluded.fact, "
        "  claimed_at=excluded.claimed_at, expires_at=excluded.expires_at "
        "WHERE asin_claim.expires_at < ?",
        (asin, lane, worker, fact, now, now + ttl, now))
    db.commit()
    return cur.rowcount > 0


def release(db: sqlite3.Connection, asin: str, worker: str, got: bool) -> None:
    """Give the ASIN back.

    `got` is recorded nowhere on purpose. A positive reading has already been written to
    `listings.monthly_units` by the caller, so `already_satisfied` will refuse the next claim on its
    own; a negative reading must leave no trace at all, or it becomes the "checked, found nothing"
    state that permanently hides an unmeasured ASIN from every lane.
    """
    db.execute("DELETE FROM asin_claim WHERE asin=? AND worker=?", (asin, worker))
    db.commit()


def sweep_expired(db: sqlite3.Connection) -> int:
    """Drop dead claims. A worker killed mid-batch must not hold ASINs until the heat death."""
    now = int(time.time())
    n = db.execute("DELETE FROM asin_claim WHERE expires_at < ?", (now,)).rowcount
    db.commit()
    return n


def next_batch(db: sqlite3.Connection, lane: str, worker: str, size: int,
               max_rank: int | None = None, ttl: int = CLAIM_TTL) -> list[str]:
    """The next `size` ASINs this lane may work, head-first by sales rank.

    `sales_rank ASC` is not a preference. Measured on this store, the badge is present on 76-90% of
    pages taken in rank order versus 10% taken by held revenue — so the same spend returns roughly
    nine times the data. With 22,043 of the vendor pages non-renewing, getting the order wrong once
    is not recoverable.

    Over-selects and filters in Python rather than joining against `asin_claim` in SQL: the claim
    table is small and short-lived, and a NOT EXISTS subquery over it would be re-planned on every
    batch while contending with the same write lock the claims themselves need.

    `ttl` is exposed because a batch is not always worked by the process that claimed it. The local
    vendor relay claims here, sweeps on another machine, and applies minutes later; if the claim
    expires in between, the Keepa lane picks the same ASIN up and buys the same fact a second time
    — which is the one thing this module exists to prevent.
    """
    ensure(db)
    sweep_expired(db)
    fact = LANE_ANSWERS.get(lane)
    if fact is None:
        raise ValueError(f"unknown lane {lane!r}")
    if fact == "units":
        # BRAND FIRST, RANK SECOND — and the order of those two is the difference between the pool
        # finishing 672 brands and finishing none.
        #
        # The pool holds ~48,815 badge-capable pages against 257,677 waiting ASINs, so it cannot
        # measure everything. Spread by rank it reaches ~12% of each of 12,146 brands and completes
        # nothing; a brand measured 12% of the way through understates its own held revenue by
        # whatever it did not reach, silently, in the direction that weakens the pitch. Spent brand
        # by brand it completes 672 of them, carrying $1,204M/mo — 77% of all the third-party held
        # revenue in the store. The first ten cost 541 pages.
        #
        # `brand_priority` is refreshed by analysis/brand_priority.py; a LEFT JOIN so a brand it has
        # not seen yet still gets served, just behind every brand with proven reseller revenue.
        # Rank still decides the order WITHIN a brand, and the floor still applies — see
        # MIN_SALES_RANK, where ranks 1-100 measure 6-8% against ~62% above them.
        # ATTEMPTS FIRST, then brand, then rank. Never-tried rows lead; everything already paid
        # for sorts behind them without being retired. This is the ordering that stops the sweep
        # re-buying its own failures — see units_attempt.
        # LIVE CLAIMS ARE EXCLUDED IN SQL, not filtered out afterwards.
        #
        # The candidate window is `size * 4` rows and the ordering is deterministic, so the same
        # head of the queue comes back on every call. Once the number of live claims exceeds that
        # window, every candidate is already claimed, `claim()` rejects all of them, and the batch
        # returns EMPTY — while 285,154 unmeasured ranked ASINs sit behind them.
        #
        # That is not a hypothetical: with 1,015 claims held on 2026-08-07 a 250-ASIN request came
        # back with nothing and the relay printed "box has no unclaimed ranked ASIN without units",
        # which reads as "the work is finished". The paid-scraper lane showed a queue of 8 against
        # a real backlog of 285,154 for the same reason.
        #
        # Filtering in SQL means the window is 1,000 UNCLAIMED rows rather than 1,000 rows that may
        # all be spoken for. `claim()` still does the atomic insert, so the race it exists to close
        # stays closed — this only stops the candidate list being wasted on rows we cannot have.
        sql = ("SELECT l.asin FROM listings l "
               "LEFT JOIN brand_priority bp ON bp.brand = l.brand "
               "LEFT JOIN units_attempt ua ON ua.asin = l.asin "
               "LEFT JOIN asin_claim c ON c.asin = l.asin AND c.expires_at > ? "
               "WHERE l.monthly_units IS NULL AND l.sales_rank > ? AND c.asin IS NULL "
               # A dead listing will never publish a figure; excluding it here is what
               # stops the units lanes re-buying it on every pass, forever.
               "AND (l.is_live IS NULL OR l.is_live <> 0) "
               + ("AND l.sales_rank <= ? " if max_rank else "")
               + "ORDER BY COALESCE(ua.attempts, 0) ASC, "
               + "COALESCE(bp.tp_rev_cents, 0) DESC, l.sales_rank ASC LIMIT ?")
    else:
        sql = ("SELECT asin FROM listings "
               "WHERE (offer_count IS NULL OR offer_count = 0) AND sales_rank > ? "
               + ("AND sales_rank <= ? " if max_rank else "")
               + "ORDER BY sales_rank ASC LIMIT ?")
    # The units lane carries its own floor; the offers lane keeps `> 0` because it is not
    # buying a badge and a narrow-node rank is still a real listing to it.
    # The units lane's statement takes the expiry cutoff first, because its LEFT JOIN on
    # asin_claim is bound before the WHERE clause.
    lead = ([int(time.time()), MIN_SALES_RANK] if fact == "units" else [0])
    args = lead + ([max_rank] if max_rank else []) + [size * 4]
    out = []
    for (asin,) in db.execute(sql, args):
        if claim(db, asin, lane, worker, ttl=ttl):
            out.append(asin)
            if len(out) >= size:
                break
    return out


def record_attempts(db: sqlite3.Connection, asins) -> int:
    """One row per ASIN we spent a page on, whatever came back.

    Deliberately says nothing about the outcome. `already_satisfied` still keys on
    `monthly_units IS NOT NULL`, so a counted attempt does not hide an unmeasured ASIN from any
    lane — it only moves it behind the rows nobody has tried yet.
    """
    if not asins:
        return 0
    db.executemany(
        "INSERT INTO units_attempt (asin, attempts, last_at) VALUES (?, 1, datetime('now')) "
        "ON CONFLICT(asin) DO UPDATE SET attempts = units_attempt.attempts + 1, "
        "  last_at = datetime('now')", [(a,) for a in asins])
    db.commit()
    return len(asins)


def status(db: sqlite3.Connection) -> dict:
    """Who is holding what, for the ops dashboard's diagnosis panel."""
    ensure(db)
    now = int(time.time())
    rows = db.execute(
        "SELECT lane, COUNT(*), SUM(CASE WHEN expires_at < ? THEN 1 ELSE 0 END) "
        "FROM asin_claim GROUP BY lane", (now,)).fetchall()
    return {"held": {r[0]: {"claims": r[1], "expired": r[2] or 0} for r in rows},
            "total": sum(r[1] for r in rows)}
