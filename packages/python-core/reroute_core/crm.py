"""The CRM layer: pipeline state a human owns, kept strictly apart from measured facts.

    python3 -m core.crm --init            # create the tables
    python3 -m core.crm --stats           # what is in them

WHY THIS IS A SEPARATE SET OF TABLES. Everything else in this store is DERIVED: rerun the pass and
you get the same answer. Stage, owner and notes are the opposite — they are the only rows a person
authors, they cannot be recomputed, and losing them loses work that has no other copy. Mixing them
into `brands` or `x_brand_profile` would put hand-typed state inside tables that a rebuild
truncates, and both of those get rebuilt.

So: `brand_channel` is derived and disposable. `crm_brand` and `crm_event` are authored and
precious. Nothing in analysis/ may write to the two below.

THE OVERRIDE IS PART OF THE DESIGN, NOT AN ESCAPE HATCH. `brand_channel.channel` is a classifier
output and it will be wrong sometimes — 901 brands land in `flagged` precisely because the evidence
does not settle it. `crm_brand.channel_override` lets a human correct one without editing derived
data that the next run would overwrite. Readers take the override when present; the classifier never
sees it, so its accuracy stays measurable against the cases a human had to fix.
"""
from __future__ import annotations

import argparse
import sqlite3
import time

# The pipeline. Ordered, and every stage is a state somebody can actually observe — no "qualified"
# or "nurturing", which mean whatever the person typing them wanted that day.
STAGES = ("new", "researching", "contacted", "in_conversation", "proposal", "won", "lost", "parked")

# What a human can label an operator once they have looked. The classifier can tell you a seller
# dominates 22 brands; only a person can tell you it is an agency the brand hired versus an
# aggregator that bought the inventory versus a retailer with a legitimate wholesale account.
OPERATOR_KINDS = ("unreviewed", "agency", "aggregator", "authorized_distributor",
                  "retailer", "unauthorized", "ignore")

SCHEMA = """
CREATE TABLE IF NOT EXISTS crm_brand (
  brand            TEXT PRIMARY KEY,
  stage            TEXT NOT NULL DEFAULT 'new',
  owner            TEXT,
  channel_override TEXT,      -- beats brand_channel.channel when set; see the module docstring
  next_action      TEXT,
  next_action_due  TEXT,
  flag_reason      TEXT,      -- why a human parked or flagged this one
  created_at       TEXT NOT NULL,
  updated_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_crm_brand_stage ON crm_brand(stage);
CREATE INDEX IF NOT EXISTS idx_crm_brand_owner ON crm_brand(owner);

-- APPEND ONLY. Never updated, never deleted: the log is the audit trail for every stage change and
-- every note, and a CRM whose history can be edited is a CRM whose history cannot be trusted.
CREATE TABLE IF NOT EXISTS crm_event (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  brand    TEXT NOT NULL,
  ts       TEXT NOT NULL,
  kind     TEXT NOT NULL,     -- stage | note | owner | flag | contact
  actor    TEXT,
  body     TEXT,
  from_val TEXT,
  to_val   TEXT
);
CREATE INDEX IF NOT EXISTS idx_crm_event_brand ON crm_event(brand, ts DESC);

-- The people. One row per seller that dominates enough brands to be running a portfolio, plus
-- whatever a human has since decided about them. `kind` starts 'unreviewed' and only a person
-- changes it — this is the "flag it later" bucket, made explicit rather than left in someone's head.
CREATE TABLE IF NOT EXISTS crm_operator (
  seller_id        TEXT PRIMARY KEY,
  name             TEXT,
  kind             TEXT NOT NULL DEFAULT 'unreviewed',
  brands_dominated INTEGER,
  note             TEXT,
  reviewed_by      TEXT,
  reviewed_at      TEXT,
  updated_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_crm_operator_kind ON crm_operator(kind);
"""


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def ensure(db: sqlite3.Connection) -> None:
    db.executescript(SCHEMA)


def _row(db: sqlite3.Connection, brand: str) -> dict | None:
    c = db.execute("SELECT stage, owner, channel_override FROM crm_brand WHERE brand=?", (brand,))
    r = c.fetchone()
    return {"stage": r[0], "owner": r[1], "channel_override": r[2]} if r else None


def touch(db: sqlite3.Connection, brand: str) -> None:
    """Make sure a brand has a CRM row, without disturbing one that exists."""
    t = now()
    db.execute("INSERT INTO crm_brand (brand, stage, created_at, updated_at) VALUES (?,?,?,?) "
               "ON CONFLICT(brand) DO NOTHING", (brand, "new", t, t))


def set_stage(db: sqlite3.Connection, brand: str, stage: str, actor: str = "") -> None:
    if stage not in STAGES:
        raise ValueError(f"unknown stage {stage!r} — expected one of {', '.join(STAGES)}")
    prev = (_row(db, brand) or {}).get("stage")
    touch(db, brand)
    db.execute("UPDATE crm_brand SET stage=?, updated_at=? WHERE brand=?", (stage, now(), brand))
    event(db, brand, "stage", actor=actor, from_val=prev, to_val=stage)


def event(db: sqlite3.Connection, brand: str, kind: str, *, actor: str = "",
          body: str = "", from_val: str | None = None, to_val: str | None = None) -> None:
    db.execute("INSERT INTO crm_event (brand, ts, kind, actor, body, from_val, to_val) "
               "VALUES (?,?,?,?,?,?,?)", (brand, now(), kind, actor, body, from_val, to_val))


def sync_operators(db: sqlite3.Connection) -> int:
    """Refresh crm_operator from brand_channel, WITHOUT touching what a human decided.

    `brands_dominated` and `name` are derived and get overwritten every run. `kind`, `note`,
    `reviewed_by` and `reviewed_at` are authored and are never written here — that is the whole
    point of the table. A seller that stops dominating brands keeps its row and its review; the
    count simply falls.
    """
    ensure(db)
    # From channel_operator, NOT brand_channel. The index is counted over every brand in
    # seller_brand; brand_channel only covers the ones with a revenue profile, and sourcing from it
    # found 11 operators instead of 152.
    try:
        rows = db.execute("SELECT seller_id, name, brands_dominated FROM channel_operator").fetchall()
    except sqlite3.OperationalError:
        return 0
    t = now()
    for sid, name, n in rows:
        db.execute(
            "INSERT INTO crm_operator (seller_id, name, brands_dominated, updated_at) "
            "VALUES (?,?,?,?) "
            "ON CONFLICT(seller_id) DO UPDATE SET "
            "  name=excluded.name, brands_dominated=excluded.brands_dominated, "
            "  updated_at=excluded.updated_at",
            (sid, name, n, t))
    db.commit()
    return len(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/reroute.db")
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--sync-operators", action="store_true")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()
    db = sqlite3.connect(a.db, timeout=180)
    db.execute("PRAGMA busy_timeout=180000")

    if a.init:
        ensure(db)
        db.commit()
        print("crm_brand, crm_event, crm_operator ready")
    if a.sync_operators:
        print(f"{sync_operators(db):,} operators synced (kind/note/review left untouched)")
    if a.stats:
        ensure(db)
        for t in ("crm_brand", "crm_event", "crm_operator"):
            print(f"  {t:<14}{db.execute('SELECT COUNT(*) FROM ' + t).fetchone()[0]:>8,} rows")
        rows = db.execute("SELECT kind, COUNT(*) FROM crm_operator GROUP BY 1 ORDER BY 2 DESC").fetchall()
        if rows:
            print("\n  operators by review state:")
            for k, n in rows:
                print(f"    {k:<24}{n:>6,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
