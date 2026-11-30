"""Is the database sound, and did we get it here the right way?

Two different questions, and this answers both because they fail in the same direction — a number
that reaches a brand and is wrong.

STRUCTURAL checks are SQLite's own: `integrity_check` and `foreign_key_check`. They catch a torn
file, a half-written page, a truncated restore. A raw `cp` of a live SQLite file is the usual way
to manufacture one, which is why every backup path in deploy/ takes a `.backup` or `VACUUM INTO`
snapshot instead, and why `test_db_health.py` asserts they still do.

INVARIANT checks are ours: things the schema permits but the marketplace does not. An ASIN cannot
have two current buy-box winners. `owner_class` cannot hold a value no reader knows. These do not
show up as corruption — the file opens fine and every query returns a number. They show up as a
recovery board that overstates what a brand can take back.

    python3 -m core.db_health                 # the live database
    python3 -m core.db_health --db path.db    # a restored snapshot, before trusting it
    python3 -m core.db_health --json          # for a timer or an alert

Exit status is 1 if any check FAILs, so a restore script can gate on it. WARN never fails the run:
it marks a landmine that is expected in the raw data and must be handled by the reader — Amazon
Resale being the one that keeps coming back.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.identity import AMAZON_RESALE_IDS, AMAZON_RETAIL_IDS

FAIL, WARN, OK = "FAIL", "WARN", "OK"

# Not every SQLite file here is the harvest database, and demanding harvest tables of the others
# is a check that cries wolf — which is worse than no check, because it trains you to ignore it.
#
#   harvest   data/reroute.db — the live queue. Everything, including keepa_cache.
#   snapshot  data/explorer.db and the S3 restores. Same marketplace tables, but keepa_cache is
#             STRIPPED on purpose (explorer/refresh.py) — it is 79% of the file and no reader can
#             use a stale entry. Demanding it here flags a correct snapshot as broken.
#   other     mission-control/mc.db and friends: a different product with a different schema.
#             SQLite integrity still applies; none of the marketplace invariants do.
HARVEST_TABLES = ("listings", "offers", "sellers", "harvest_queue", "keepa_cache")
SNAPSHOT_TABLES = ("listings", "offers")

# The vocabularies. A value outside these is not a new category — it is a writer that got ahead of
# every reader, and the reader's WHERE clause silently drops the row.
# `amazon_resale` appears only in an Explorer snapshot: explorer/build_analysis.py resolves
# A2L77EE7U53NWQ by seller id and moves it out of third_party, which is the reclassification this
# whole file exists to protect. Seeing it is the pipeline working, not a stray value.
OWNER_CLASSES = ("brand_own", "amazon_1p", "amazon_resale", "third_party")
SOURCES = ("keepa", "spapi")
QUEUE_STATUSES = ("pending", "harvested", "dead")

AMAZON_IDS = tuple(sorted(AMAZON_RETAIL_IDS | AMAZON_RESALE_IDS))


class Finding:
    """One check's result. `count` is the size of the violation, for triage."""

    def __init__(self, name: str, status: str, detail: str, count: int = 0):
        self.name, self.status, self.detail, self.count = name, status, detail, count

    def as_dict(self) -> dict:
        return {"check": self.name, "status": self.status, "detail": self.detail,
                "count": self.count}

    def __repr__(self) -> str:
        n = f" ({self.count:,})" if self.count else ""
        return f"{self.status:4} {self.name}{n} — {self.detail}"


def _tables(db) -> set:
    return {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def shape(db) -> str:
    """Which of the three kinds of file this is. Decides which checks even apply."""
    t = _tables(db)
    if "keepa_cache" in t and "harvest_queue" in t:
        return "harvest"
    if set(SNAPSHOT_TABLES) <= t:
        return "snapshot"
    return "other"


def _count(db, sql: str, args=()) -> int:
    """0 for a table this database does not have — an older snapshot is missing, not corrupt."""
    try:
        return db.execute(sql, args).fetchone()[0]
    except sqlite3.OperationalError:
        return 0


# -- structural ---------------------------------------------------------------------------------

def check_integrity(db) -> Finding:
    """SQLite's own page-level audit. This is the one that catches a torn `cp`."""
    rows = [r[0] for r in db.execute("PRAGMA integrity_check")]
    if rows == ["ok"]:
        return Finding("integrity_check", OK, "no page-level damage")
    return Finding("integrity_check", FAIL, "; ".join(rows[:5]), len(rows))


def check_foreign_keys(db) -> Finding:
    rows = db.execute("PRAGMA foreign_key_check").fetchall()
    if not rows:
        return Finding("foreign_key_check", OK, "no dangling references")
    return Finding("foreign_key_check", FAIL, f"first: {rows[0]}", len(rows))


def check_required_tables(db) -> Finding:
    kind = shape(db)
    if kind == "other":
        return Finding("required_tables", OK,
                       "not a marketplace database — SQLite integrity checked, invariants skipped")
    expected = HARVEST_TABLES if kind == "harvest" else SNAPSHOT_TABLES
    missing = [t for t in expected if t not in _tables(db)]
    if not missing:
        return Finding("required_tables", OK, f"{kind}: all {len(expected)} present")
    return Finding("required_tables", FAIL,
                   f"{kind} missing: " + ", ".join(missing), len(missing))


def check_not_empty(db) -> Finding:
    """A restore that opens cleanly and holds nothing passes every other check on this list."""
    if shape(db) == "other":
        return Finding("not_empty", OK, "not a marketplace database")
    listings = _count(db, "SELECT COUNT(*) FROM listings")
    offers = _count(db, "SELECT COUNT(*) FROM offers")
    if listings and offers:
        return Finding("not_empty", OK, f"{listings:,} listings · {offers:,} offers")
    return Finding("not_empty", FAIL, f"{listings:,} listings · {offers:,} offers — empty restore?")


# -- invariants ---------------------------------------------------------------------------------

def check_vocabularies(db) -> Finding:
    """A value no reader knows is dropped by the reader's WHERE clause, not reported by it."""
    bad = []
    for table, col, allowed, nullable in (
            ("offers", "owner_class", OWNER_CLASSES, True),
            ("offers", "source", SOURCES, False),
            ("harvest_queue", "status", QUEUE_STATUSES, False)):
        if table not in _tables(db):
            continue
        placeholders = ",".join("?" * len(allowed))
        null_ok = f"AND {col} IS NOT NULL" if nullable else ""
        n = _count(db, f"SELECT COUNT(*) FROM {table} WHERE {col} NOT IN ({placeholders}) {null_ok}",
                   allowed)
        if n:
            vals = [r[0] for r in db.execute(
                f"SELECT DISTINCT {col} FROM {table} WHERE {col} NOT IN ({placeholders}) {null_ok}",
                allowed)][:5]
            bad.append(f"{table}.{col}={vals}")
    if not bad:
        return Finding("vocabularies", OK, "owner_class / source / status all known values")
    return Finding("vocabularies", FAIL, "; ".join(bad), len(bad))


def check_one_buy_box_per_asin(db) -> Finding:
    """An ASIN has ONE buy box. `offers` is keyed (asin, seller_id) and `is_dominant` is current
    state, not history, so two flagged sellers on one ASIN is not a second observation — it is two
    contradictory answers, and every reader counts both. It inflates `SUM(is_dominant)` in
    authorize.py and fires 'a reseller holds your buy box' in alerts.py twice for one buy box.

    Grouped by source: keepa and spapi legitimately disagree about who holds it, since they were
    observed at different times. Two winners inside ONE source is the defect.
    """
    if "offers" not in _tables(db):
        return Finding("one_buy_box_per_asin", OK, "no offers table")
    total = _count(db, "SELECT COUNT(DISTINCT asin) FROM offers WHERE is_dominant=1")

    # OBSERVED and MODELLED buy boxes are different claims and only one of them can be checked this
    # way. Splitting them is not a loosening of the rule — it is the rule finally matching what each
    # source means.
    #
    #   spapi   an OBSERVATION. Amazon says who holds it, so two is a contradiction. It used to be
    #           23,850 ASINs, because `IsBuyBoxWinner` marks a featured offer PER SEGMENT — Prime
    #           and non-Prime each have one — and the pass stored both.
    #   keepa   a MODEL. core/buybox.py deliberately treats an FBA rotation band (+/-2.5%) as the
    #           dominant SET and splits the 90% across it, because those offers genuinely rotate.
    #           Ten flagged sellers each holding share 0.09 is the model working, not a defect, and
    #           `share` is where it is recorded.
    #
    # So: a modelled group must be a COHERENT rotation — its shares sum to no more than the 90% the
    # buy box is worth. A group whose shares sum past that is double-counting volume, which is the
    # failure actually worth catching here.
    observed = _count(db, """SELECT COUNT(*) FROM (SELECT asin FROM offers
                             WHERE is_dominant=1 AND source <> 'keepa'
                             GROUP BY asin, source HAVING COUNT(*) > 1)""")
    # WITHOUT `share` THERE IS NO ROTATION TO VALIDATE, so the old strict rule stands. `_count`
    # answers 0 for a query naming a column the database lacks, which would otherwise turn "this
    # cannot be checked" into "nothing is wrong" — the exact failure shape this module exists to
    # refuse. Older snapshots predate the column.
    has_share = any(c[1] == "share" for c in db.execute("PRAGMA table_info(offers)"))
    if not has_share:
        modelled = _count(db, """SELECT COUNT(*) FROM (SELECT asin FROM offers
                                 WHERE is_dominant=1 AND source='keepa'
                                 GROUP BY asin HAVING COUNT(*) > 1)""")
        if observed + modelled:
            return Finding("one_buy_box_per_asin", FAIL,
                           f"{observed + modelled:,} of {total:,} ASINs have 2+ sellers flagged "
                           "within one source (no `share` column, so a rotation band cannot be "
                           "told from a defect)", observed + modelled)
        return Finding("one_buy_box_per_asin", OK, f"{total:,} ASINs, one winner each")

    # A rotation band has to actually BE one. Three ways it is not:
    #   shares sum past 0.90   the group is double-counting the volume the buy box is worth
    #   a share is NULL        nothing recorded how the rotation splits, so the group is two bare
    #                          flags — indistinguishable from the observed defect above
    #   shares sum to zero     same, by another route
    incoherent = _count(db, """SELECT COUNT(*) FROM (
                               SELECT asin FROM offers WHERE is_dominant=1 AND source = 'keepa'
                                GROUP BY asin HAVING COUNT(*) > 1
                                   AND (COALESCE(SUM(share), 0) > 0.9001
                                     OR SUM(CASE WHEN share IS NULL THEN 1 ELSE 0 END) > 0
                                     OR COALESCE(SUM(share), 0) <= 0))""")
    n = observed + incoherent
    if not n:
        rot = _count(db, """SELECT COUNT(*) FROM (SELECT asin FROM offers
                            WHERE is_dominant=1 AND source='keepa'
                            GROUP BY asin HAVING COUNT(*) > 1)""")
        note = f"{total:,} ASINs, one observed winner each"
        if rot:
            note += f" · {rot:,} modelled rotation bands, shares coherent"
        return Finding("one_buy_box_per_asin", OK, note)
    parts = []
    if observed:
        parts.append(f"{observed:,} observed ASINs have 2+ sellers flagged within one source")
    if incoherent:
        parts.append(f"{incoherent:,} modelled rotation bands have shares summing past 90%")
    return Finding("one_buy_box_per_asin", FAIL, " · ".join(parts), n)


def check_dominant_is_boolean(db) -> Finding:
    if "offers" not in _tables(db):
        return Finding("dominant_is_boolean", OK, "no offers table")
    n = _count(db, "SELECT COUNT(*) FROM offers WHERE is_dominant NOT IN (0,1)")
    if not n:
        return Finding("dominant_is_boolean", OK, "is_dominant is 0/1")
    return Finding("dominant_is_boolean", FAIL, "is_dominant holds non-boolean values", n)


def check_money_is_not_negative(db) -> Finding:
    """price_cents is cents/unit and revenue_cents is cents/month (docs/DATA-SOURCES.md). Neither
    can be negative, and a negative one means a unit mix-up upstream, not a discount."""
    if "offers" not in _tables(db):
        return Finding("money_not_negative", OK, "no offers table")
    n = _count(db, "SELECT COUNT(*) FROM offers WHERE price_cents < 0 OR revenue_cents < 0")
    if not n:
        return Finding("money_not_negative", OK, "no negative prices or revenue")
    return Finding("money_not_negative", FAIL, "negative price_cents or revenue_cents", n)


def check_no_orphan_offers(db) -> Finding:
    """An offer on an ASIN with no listing row has no title, brand or units — it cannot be shown
    to anyone and it silently drops out of every join that builds a brand's board."""
    if not {"offers", "listings"} <= _tables(db):
        return Finding("no_orphan_offers", OK, "tables absent")
    n = _count(db, """SELECT COUNT(*) FROM offers o LEFT JOIN listings l ON l.asin = o.asin
                      WHERE l.asin IS NULL""")
    if not n:
        return Finding("no_orphan_offers", OK, "every offer has a listing")
    return Finding("no_orphan_offers", FAIL, "offers with no listings row", n)


def check_rev_rank_unique(db) -> Finding:
    """rev_rank is the harvest order AND the stop line's coordinate. A duplicate means the cursor
    can step over one of the pair — the stranding class of bug this repo keeps rediscovering."""
    if "harvest_queue" not in _tables(db):
        return Finding("rev_rank_unique", OK, "no harvest_queue table")
    n = _count(db, """SELECT COUNT(*) FROM (SELECT rev_rank FROM harvest_queue
                      WHERE rev_rank IS NOT NULL GROUP BY rev_rank HAVING COUNT(*) > 1)""")
    if not n:
        return Finding("rev_rank_unique", OK, "no duplicate ranks")
    return Finding("rev_rank_unique", FAIL, "duplicate rev_rank values", n)


def check_amazon_not_a_reseller(db) -> Finding:
    """WARN, not FAIL, and the distinction is the whole point.

    Keepa classes A2L77EE7U53NWQ (Amazon Resale) as third_party because it literally is a 3P
    account. That is a correct raw answer, so the raw table is not wrong and cannot be "fixed" by
    rewriting owner_class. The rule lives on the READ side: anything that reports reseller-held
    revenue or reseller buy-box control resolves Amazon by SELLER ID, never by owner_class
    (core/identity.py, explorer/build_analysis.py). Counting it as an independent reseller
    overstated the recoverable layer by 83% once already.

    This reports the exposure so the number is never a surprise. The guard that it is actually
    handled is a code test, not a data check — see test_db_health.py.
    """
    if "offers" not in _tables(db):
        return Finding("amazon_not_a_reseller", OK, "no offers table")
    placeholders = ",".join("?" * len(AMAZON_IDS))
    n = _count(db, f"""SELECT COUNT(*) FROM offers
                       WHERE seller_id IN ({placeholders}) AND owner_class = 'third_party'""",
               AMAZON_IDS)
    if not n:
        return Finding("amazon_not_a_reseller", OK, "no Amazon account sits in third_party")
    bb = _count(db, f"""SELECT COUNT(*) FROM offers
                        WHERE seller_id IN ({placeholders}) AND owner_class = 'third_party'
                          AND is_dominant = 1""", AMAZON_IDS)
    return Finding("amazon_not_a_reseller", WARN,
                   f"{n:,} Amazon-account rows carry owner_class='third_party' ({bb:,} of them "
                   "holding a buy box) — readers MUST exclude them by seller id", n)


def check_held_within_total(db) -> Finding:
    """Third-party held revenue can never exceed a brand's total. The parts cannot exceed the whole.

    This broke once and it was invisible for weeks: `x_brand_profile.rev_usd_mo` was computed from
    `listings` as units x BUY-BOX price, while every component beside it is summed from `offers`,
    which apportion values at each SEAT's own price. A seat priced above the buy box makes the
    parts exceed the whole, and a listing with no `buy_box_cents` collapses the total to zero while
    its seats still carry revenue. Measured 2026-08-10: 231 brands, Pokémon at 1.13x, Safety 1st at
    1.28x — arithmetically impossible figures sitting on the sales board.

    The fix made the total the sum of the seats it decomposes into, so this now holds by
    construction. The check stays because "held exceeds total" is the shape of the failure whatever
    causes it next, and nothing else would notice.

    TOLERANCE IS REQUIRED, not laziness: both figures are float sums over the same seats in
    different groupings, so the last bit legitimately differs. One brand sits 1.8e-16 over, which is
    one ULP of a double. A strict `>` comparison reports that as a data fault forever.
    """
    if "x_brand_profile" not in _tables(db):
        return Finding("held_within_total", OK, "no x_brand_profile table")
    n = _count(db, """SELECT COUNT(*) FROM x_brand_profile
                       WHERE rev_usd_mo > 0
                         AND tp_rev_usd_mo > rev_usd_mo * 1.000001""")
    if not n:
        return Finding("held_within_total", OK, "held revenue is within total on every brand")
    worst = db.execute("""SELECT brand, tp_rev_usd_mo / rev_usd_mo FROM x_brand_profile
                           WHERE rev_usd_mo > 0 AND tp_rev_usd_mo > rev_usd_mo * 1.000001
                           ORDER BY 2 DESC LIMIT 1""").fetchone()
    return Finding("held_within_total", FAIL,
                   f"{n:,} brands publish third-party held revenue above their own total "
                   f"(worst: {worst[0]} at {worst[1]:.2f}x) — the parts exceed the whole", n)


# `integrity_check` and `foreign_key_check` READ EVERY PAGE. That was minutes on the 4.6GB store
# this module was written against; the live database is now 13.6GB and the pair takes over 40, so
# the 6-hourly quality run started hitting its 50-minute timeout and the report that surfaces every
# other fault stopped being produced at all.
#
# They are still the right checks. Torn pages come from crashes, bad hardware and `cp` of a live
# file, none of which happen on a six-hour rhythm, so they belong on a slow cadence and are split
# out here rather than dropped.
DEEP = (check_integrity, check_foreign_keys)
STRUCTURAL = DEEP + (check_required_tables, check_not_empty)
INVARIANTS = (check_vocabularies, check_one_buy_box_per_asin, check_dominant_is_boolean,
              check_money_is_not_negative, check_no_orphan_offers, check_rev_rank_unique,
              check_amazon_not_a_reseller, check_held_within_total)


def run_checks(db, structural_only: bool = False, deep: bool = True) -> list:
    # The marketplace invariants are meaningless against a schema that has no offers table, and
    # running them would report a healthy task board as broken.
    #
    # `deep=False` skips the two full-file scans. It does NOT silently return fewer checks: callers
    # are expected to state that the deep pass was skipped and when it last ran, because a report
    # that quietly drops a check reads exactly like one where the check passed. See
    # analysis/quality.py's deep_scan_age().
    structural = STRUCTURAL if deep else tuple(c for c in STRUCTURAL if c not in DEEP)
    if structural_only or shape(db) == "other":
        return [c(db) for c in structural]
    return [c(db) for c in structural + INVARIANTS]


def open_readonly(path: Path):
    """Read-only so a health check can never be the thing that damages the database."""
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def main() -> int:
    from integrations.keepa.store import DB_PATH

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default=None, help="database to check (default: the live one)")
    ap.add_argument("--structural-only", action="store_true",
                    help="SQLite integrity only — for gating a restore before data is trusted")
    ap.add_argument("--no-deep", action="store_true",
                    help="skip integrity_check and foreign_key_check, which read every page")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    path = Path(a.db) if a.db else DB_PATH
    if not path.exists():
        print(f"no such database: {path}", file=sys.stderr)
        return 2

    db = open_readonly(path)
    try:
        findings = run_checks(db, a.structural_only, deep=not a.no_deep)
    finally:
        db.close()

    failed = [f for f in findings if f.status == FAIL]
    if a.json:
        print(json.dumps({"db": str(path), "ok": not failed,
                          "findings": [f.as_dict() for f in findings]}, indent=2))
    else:
        size_mb = path.stat().st_size / 1024 / 1024
        print(f"db health · {path} · {size_mb:,.0f} MiB")
        for f in findings:
            print("  " + repr(f))
        print(f"\n{len(failed)} failed · "
              f"{sum(1 for f in findings if f.status == WARN)} warned · "
              f"{sum(1 for f in findings if f.status == OK)} ok")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
