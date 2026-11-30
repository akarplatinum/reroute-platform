"""One shared, persistent request budget per (address, endpoint). The thing whose absence cost a day.

WHY THIS EXISTS
---------------
On 2026-08-13 the box was throttled to uselessness against Amazon — first `/s?rh=p_89` (14 of 15
requests HTTP 503 at the lane's own production pacing), then `/dp/` as well (14 of 30 walls, on an
endpoint that had returned 0 walls all day). No single lane was misbehaving. Each one paced itself
politely and had no idea the others existed:

    brand_search_pass   2.0s sequential, 100 brands x 5 pages every 30 min   ~24,000/day
    reroute_crawl       2.5-4.0s jitter, run on demand
    exit_ab             4 arms x 37 requests
    ad-hoc probes       ~400 requests across the day

Politeness that cannot see the total is not politeness. A per-process pacer answers "am I going too
fast?" when the only question Amazon asks is "is this ADDRESS going too fast?"

WHAT THIS GUARANTEES
--------------------
1. **One budget per (address, endpoint), shared across processes**, held in SQLite so it survives
   restarts. A lane that restarts every 30 minutes must not get a fresh allowance each time.
2. **Refuse, don't degrade.** Over budget returns False and the caller stops. The alternative is
   what happened today: runs that "succeeded" having swept 0 of 500 pages.
3. **Backoff measured in hours, not seconds.** A 503 is a rate limit and it decays slowly. The 90s
   cooldown written earlier today was far too short and would have walked straight back into it.
4. **Endpoint-scoped**, because throttles are. Residential burned on `/s?rh=` while clean on `/dp/`;
   datacenter is the reverse. A global limiter would starve a healthy lane to protect a sick one.

WHAT IT DOES NOT DO
-------------------
It does not make scraping safe in the sense that matters most. It bounds request rate; it does not
change whose ToS is involved or which account the traffic is attributable to. Those are decided by
WHERE the lane runs, not how fast. See docs/EXIT_LAYER.md.
"""
from __future__ import annotations

import os
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get("REROUTE_GOVERNOR_DB", ROOT / "data" / "governor.db"))

# Endpoint identifiers. Same names as core.exits so the two modules key the same way — a governor
# that used different strings from the router would silently budget one endpoint and route another.
EP_SEARCH = "search"
EP_PRODUCT = "dp"
EP_STOREFRONT = "storefront"

# Daily ceilings per address per endpoint. DELIBERATELY BELOW where we were when it broke: 24,000/day
# on the search endpoint got the address throttled, so the starting budget is an eighth of that and
# the only honest way to raise it is a measured run that stays clean for a week.
DAILY = {"search": 3_000, "dp": 2_000, "storefront": 1_000}

# Seconds between requests, per endpoint. Floor, not target — the caller may be slower.
PACE = {"search": 3.0, "dp": 3.0, "storefront": 4.0}

# The values used for an endpoint NOT listed above. Named, because they were written as inline
# defaults in four places and a fifth reader (analysis/resource_map.py) picked 0 instead -- so the
# report showed "daily cap 0" for an unconfigured endpoint while the governor was enforcing 1,000.
# A report that contradicts the enforcement is worse than no report.
DEFAULT_DAILY = 1_000
DEFAULT_PACE = 3.0


def daily_for(endpoint: str) -> int:
    return DAILY.get(endpoint, DEFAULT_DAILY)


def pace_for(endpoint: str) -> float:
    return PACE.get(endpoint, DEFAULT_PACE)

# A 503 or a wall is a rate signal. Backoff doubles per consecutive strike and is capped at a day,
# because a throttle observed today was still refusing hours later.
BACKOFF_BASE = 1800          # 30 min
MAX_QUEUE_WAIT = 60   # refuse rather than stall; "refuse, don't degrade" is this module's own rule
BACKOFF_MAX = 86_400         # 24 h

SCHEMA = """
CREATE TABLE IF NOT EXISTS budget (
  address   TEXT NOT NULL,
  endpoint  TEXT NOT NULL,
  day       TEXT NOT NULL,
  spent     INT  DEFAULT 0,
  strikes   INT  DEFAULT 0,     -- consecutive rate signals; resets on a clean read
  until     REAL DEFAULT 0,     -- unix ts before which this pair must not be used
  last_at   REAL DEFAULT 0,
  PRIMARY KEY (address, endpoint, day)
);

-- BACKOFF IS NOT A DAILY QUANTITY, AND KEYING IT BY DAY DEFEATED IT.
-- `budget` is keyed (address, endpoint, day), so at midnight _row()'s INSERT OR IGNORE manufactures
-- a fresh row at strikes=0, until=0. The longest backoff this module can issue is BACKOFF_MAX =
-- 24h, and it could never outlive the calendar day it started in: a throttle earned at 23:50 was
-- cleared ten minutes later. The docstring's rule 3 ("backoff measured in hours, not seconds") was
-- defeated by the schema.
-- `spent` genuinely IS daily and stays above. strikes/until/next_at move here, day-free.
CREATE TABLE IF NOT EXISTS lane_backoff (
  address   TEXT NOT NULL,
  endpoint  TEXT NOT NULL,
  strikes   INT  DEFAULT 0,
  until     REAL DEFAULT 0,
  next_at   REAL DEFAULT 0,     -- the time the NEXT request may be issued, not the last one issued
  PRIMARY KEY (address, endpoint)
);

-- Carry forward whatever today's rows already know. Idempotent, and costs nothing after the first
-- run: this table is addresses x endpoints, about a dozen rows.
INSERT OR IGNORE INTO lane_backoff (address, endpoint, strikes, until, next_at)
  SELECT address, endpoint, MAX(strikes), MAX(until), MAX(last_at) FROM budget
   GROUP BY address, endpoint;
"""


def _db() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB, timeout=30)
    db.execute("PRAGMA journal_mode=WAL")       # many lanes, one budget
    db.executescript(SCHEMA)
    return db


def _row(db, address: str, endpoint: str):
    day = time.strftime("%Y-%m-%d")
    db.execute("INSERT OR IGNORE INTO budget(address, endpoint, day) VALUES (?,?,?)",
               (address, endpoint, day))
    return db.execute("SELECT spent, strikes, until, last_at FROM budget "
                      " WHERE address=? AND endpoint=? AND day=?",
                      (address, endpoint, day)).fetchone(), day


def _backoff(db, address: str, endpoint: str):
    """(strikes, until, next_at) from the day-free table, creating the row if absent."""
    db.execute("INSERT OR IGNORE INTO lane_backoff(address, endpoint) VALUES (?,?)",
               (address, endpoint))
    return db.execute("SELECT strikes, until, next_at FROM lane_backoff "
                      " WHERE address=? AND endpoint=?", (address, endpoint)).fetchone()


def check(address: str, endpoint: str) -> tuple[bool, str]:
    """May this address hit this endpoint right now? (ok, reason-if-not). Spends nothing."""
    db = _db()
    try:
        (spent, _s, _u, _last), _day = _row(db, address, endpoint)
        strikes, until, _next = _backoff(db, address, endpoint)   # day-free: survives midnight
        db.commit()
        now = time.time()
        if now < until:
            return False, "backing off %d min (%d consecutive rate signals)" % (
                (until - now) / 60, strikes)
        cap = daily_for(endpoint)
        if spent >= cap:
            return False, "daily budget spent (%d/%d for %s on %s)" % (spent, cap, endpoint, address)
        return True, ""
    finally:
        db.close()


def wait(address: str, endpoint: str) -> bool:
    """Reserve the next pace slot, then sleep until it arrives. False = refused.

    Reserving BEFORE the request rather than recording after is deliberate: a crash mid-request
    must not return the allowance, or a crash-looping lane gets unlimited retries for free.

    THE RACE THIS FIXES. The previous version called check() on its own connection, reopened, read
    `last_at`, slept OUTSIDE any transaction, then wrote. Two processes both passed check(), both
    read the same `last_at`, both slept the same gap and both fired at the same instant, so the
    pacing this module exists to enforce was violated at exactly the moment it mattered. It is the
    same shape as the SP-API incident: two instances each pacing correctly at 1.54 req/s ran ~3.1
    against a 2 req/s grant.

    The fix is to reserve the SLOT, not to record the LAST request. `next_at` is the time the next
    request may be issued; writing it inside the transaction before sleeping means two callers get
    T and T+PACE instead of both getting T. Moving the budget check into the same transaction also
    closes the matching double-spend at the daily cap.

    The sleep stays OUTSIDE the transaction on purpose: holding a SQLite write lock across a
    multi-second sleep would serialise every other lane behind this one, on a store where
    `database is locked` is already a live problem.
    """
    pace = pace_for(endpoint)
    db = _db()
    try:
        db.execute("BEGIN IMMEDIATE")
        (spent, _s, _u, _last), day = _row(db, address, endpoint)
        strikes, until, next_at = _backoff(db, address, endpoint)
        now = time.time()
        if now < until or spent >= daily_for(endpoint):
            db.rollback()
            return False
        mine = max(now, next_at)
        if mine - now > MAX_QUEUE_WAIT:
            # Refuse rather than stall. This module's own rule 2 is "refuse, don't degrade", and a
            # caller blocked for minutes behind a queue is a run that reports success having done
            # nothing.
            db.rollback()
            return False
        db.execute("UPDATE budget SET spent = spent + 1, last_at = ? "
                   " WHERE address=? AND endpoint=? AND day=?", (now, address, endpoint, day))
        db.execute("UPDATE lane_backoff SET next_at = ? WHERE address=? AND endpoint=?",
                   (mine + pace, address, endpoint))
        db.commit()
    except sqlite3.OperationalError:
        try:
            db.rollback()
        except Exception:                                          # noqa: BLE001
            pass
        return False
    finally:
        db.close()
    gap = mine - time.time()
    if gap > 0:
        time.sleep(gap)
    return True


def signal(address: str, endpoint: str, outcome: str) -> None:
    """Record what came back. `wall` and `503` are rate signals; `ok` clears the streak.

    `incomplete` is NOT a rate signal — a skeleton page is our fetch failing, not Amazon refusing,
    and treating it as a strike would back a healthy lane off for no reason.
    """
    db = _db()
    try:
        _row(db, address, endpoint)                     # keep today's budget row alive
        strikes, _until, _next = _backoff(db, address, endpoint)
        if outcome in ("wall", "503", "blocked"):
            strikes += 1
            until = time.time() + min(BACKOFF_BASE * (2 ** (strikes - 1)), BACKOFF_MAX)
            db.execute("UPDATE lane_backoff SET strikes=?, until=? WHERE address=? AND endpoint=?",
                       (strikes, until, address, endpoint))
        elif outcome == "ok":
            db.execute("UPDATE lane_backoff SET strikes=0, until=0 WHERE address=? AND endpoint=?",
                       (address, endpoint))
        db.commit()
    finally:
        db.close()


def report() -> list[tuple]:
    """(address, endpoint, day, spent, strikes, backoff_min) per row.

    strikes and until moved to the day-free `lane_backoff` table, so this LEFT JOINs rather than
    reading the dead columns still present on `budget`. Reading them there would have reported
    every address as unthrottled with a clean streak, which is a quieter lie than the bug the move
    was fixing.
    """
    db = _db()
    try:
        return db.execute(
            "SELECT b.address, b.endpoint, b.day, b.spent, "
            "       COALESCE(k.strikes, 0), "
            "       CAST(MAX(0, COALESCE(k.until, 0) - strftime('%s','now')) / 60 AS INT) "
            "  FROM budget b "
            "  LEFT JOIN lane_backoff k ON k.address = b.address AND k.endpoint = b.endpoint "
            " ORDER BY b.day DESC, b.spent DESC").fetchall()
    finally:
        db.close()


def emit() -> int:
    """Push the current budget and backoff state to DogStatsD. Returns rows emitted.

    GAUGES, NOT COUNTS. A backoff that began before a monitor existed is invisible in a counter
    forever, so the throttle is re-stated as a level every time this runs. That is what lets an
    alert say "this address has been held for two hours" rather than needing to have been watching
    at the moment it happened.
    """
    from core import metrics
    n = 0
    for address, endpoint, day, spent, strikes, backoff_min in report():
        if day != time.strftime("%Y-%m-%d"):
            continue                                   # only today's budget is a live quantity
        tags = [f"address:{address}", f"endpoint:{endpoint}"]
        metrics.gauge("governor.spent", spent, tags=tags)
        metrics.gauge("governor.remaining", max(0, daily_for(endpoint) - spent), tags=tags)
        metrics.gauge("governor.strikes", strikes, tags=tags)
        metrics.gauge("governor.backoff_sec", backoff_min * 60, tags=tags)
        n += 1
    return n


if __name__ == "__main__":
    print("%-14s %-11s %-11s %7s %8s %10s" % ("address", "endpoint", "day", "spent", "strikes",
                                              "backoff_m"))
    for r in report():
        print("%-14s %-11s %-11s %7d %8d %10d" % r)
