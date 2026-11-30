"""One append-only record per fetch, classified four ways, so rates come from data not documents.

    from core.observation import classify, record, rates

    verdict, figure = classify(text, http=200)
    record(asin="B0...", lane="exa", verdict=verdict, figure=figure,
           sales_rank=1234, bytes=len(text), ms=812)

    rates()                      # measured yields, by lane and by rank band

WHY THIS EXISTS. Every yield figure this project has planned against came from a markdown file or a
one-off script, and on 2026-08-21 three of them contradicted each other inside a single hour:

    docs said        badge yield 67% / 26.3% / 5% / 1.4% by rank band
    a live drain     1.77% over 5,189 real pages
    a paired test    55% over 40 ASINs, same day, same store

All three were "true". They measured different populations with no record of which. There was no
way to reconcile them because **nothing kept the individual observations** — only the aggregates,
written into prose, months apart. This file is the missing layer.

FOUR STATES, AND THE FOURTH IS THE ONE THAT WAS MISSING
-------------------------------------------------------
    badge          the figure is on the page. The only outcome that produces data.
    dead           the LISTING is gone: "Currently unavailable", "no longer available", a 404 body.
                   No fetch will ever produce a figure for it, at any price, from any vendor.
    live_no_badge  a real product page, price and content present, no figure published.
    wall           Amazon's robot page. Our failure, not the listing's.
    stripped       a full-size page with the figure removed — the datacenter soft-block.

`dead` is the addition. A first pass reported "22 badge, 18 dead, zero live_no_badge" on 40 ASINs
and that was an artifact of a too-loose DEAD regex — see `classify`. Do not quote it. The dead rate
is still unknown and this log exists to establish it.

`empty` is the other addition and it is OUR failure, not the listing's. Measured 2026-08-21: Exa
returned no content for ~50% of a random gap sample, with `CRAWL_HTTP_500` and
`CRAWL_LIVECRAWL_TIMEOUT`. Retrying converted 1 of 10. Crawlbase then pulled full 1MB+ pages for
those same ASINs — so the two lanes fail on DIFFERENT listings and are complementary, not
redundant. Any drain should try one and fall back to the other; either alone leaves half the
sample unmeasured and silently books it as an absence.

The store already has both `harvest_queue.status='dead'` and `listings.is_live`. Neither is
populated: 140 rows marked dead out of 6.6M, and `is_live` is NULL on 99.7% of listings. So dead
ASINs are claimed, fetched, found empty, and returned to the queue on every cycle.

WHAT NOT TO DO WITH THIS
------------------------
`stripped` and `live_no_badge` must never be merged. The first says our egress was detected; the
second says Amazon publishes nothing. Collapsing them is how a disputed "405,773 listings have no
badge" figure was manufactured from what may have been our own blocked requests.

And `sales_rank` here is a CATEGORY rank, not a global one — 288 listings share rank 1 and 335
share rank 2. Band aggregates over it compare a niche leader with a top-of-Electronics product.
It is recorded because it is what we have, and `rates()` labels it accordingly.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = Path(os.environ.get("OBSERVATION_LOG", ROOT / "reports" / "live" / "observations.jsonl"))

_lock = threading.Lock()

BADGE = re.compile(r'a-text-bold\\?">\s*([\d.,]+[KM]?)\+?\s*bought', re.I)
BADGE_TEXT = re.compile(r'([\d.,]+[KM]?)\+?\s*bought in past month', re.I)
BADGE_JSON = re.compile(r'"(?:sales_volume|past_month_sales|recent_sales|bought_last_month|'
                        r'purchase_history_message|bought_activity|recent_purchases)"\s*:\s*'
                        r'(?:\{[^}]*?"raw"\s*:\s*)?"([^"]*?bought[^"]*)"', re.I)
WALL = re.compile(r"api-services-support@amazon\.com|validateCaptcha|Robot Check", re.I)
# Deliberately narrow. "out of stock" alone appears on live pages for one variant of a live
# product, so it is not here — a false `dead` permanently removes a measurable listing, which is
# far more expensive than a false `live_no_badge` that merely gets retried.
DEAD = re.compile(r"Currently unavailable|no longer available|"
                  r"not a functioning page|Page Not Found|we couldn't find that page", re.I)
# Evidence the page is a REAL product page rather than a stub, so `live_no_badge` means something.
PRICE = re.compile(r"\$\s?\d+[\.,]\d{2}")
CONTENT = re.compile(r"About this item|Product information|Customer Reviews|Product Details", re.I)

# A full-size page with no figure is the datacenter strip; a small one is a stub or an error page.
# 200KB is well below a real PDP (700KB-1.5MB observed) and well above any error body.
FULL_PAGE_BYTES = 200_000


def to_units(raw: str) -> int | None:
    s = (raw or "").strip().upper().replace(",", "").replace("+", "")
    s = re.sub(r"\s*BOUGHT.*$", "", s).strip()
    try:
        if s.endswith("K"):
            return int(float(s[:-1]) * 1_000)
        if s.endswith("M"):
            return int(float(s[:-1]) * 1_000_000)
        return int(float(s))
    except ValueError:
        return None


def classify(text: str, http: int | None = 200) -> tuple[str, int | None]:
    """Return (verdict, figure). Order matters: wall and dead outrank the absence of a figure."""
    if http != 200:
        return "error", None
    if not text:
        return "empty", None
    if WALL.search(text):
        return "wall", None
    m = BADGE_JSON.search(text) or BADGE.search(text) or BADGE_TEXT.search(text)
    if m:
        return "badge", to_units(m.group(1))
    # DEAD REQUIRES THE ABSENCE OF A PRODUCT PAGE, not just the phrase.
    #
    # "Currently unavailable" appears on LIVE pages whenever one variant is out of stock, and the
    # first version of this returned `dead` for a 2,389,049-byte page that was plainly a real
    # listing. A false `dead` is the expensive direction: it permanently removes a measurable ASIN
    # from the worklist, where a false `live_no_badge` only costs one retry.
    #
    # So the phrase is necessary and not sufficient — a real product page carries both a price and
    # a content block, and a genuinely dead one carries neither.
    real_page = bool(PRICE.search(text) and CONTENT.search(text))
    if DEAD.search(text) and not real_page:
        return "dead", None
    if real_page:
        return "live_no_badge", None
    if len(text) >= FULL_PAGE_BYTES:
        return "stripped", None
    return "thin", None


def record(*, asin: str, lane: str, verdict: str, figure: int | None = None,
           sales_rank: int | None = None, bytes: int = 0, ms: int = 0,
           http: int | None = 200, run: str = "", note: str = "") -> None:
    """Append one observation. Never raises — accounting must not cost a measurement."""
    row = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "asin": asin,
           "lane": lane, "verdict": verdict, "figure": figure, "sales_rank": sales_rank,
           "bytes": bytes, "ms": ms, "http": http, "run": run}
    if note:
        row["note"] = note[:120]
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(row, separators=(",", ":")) + "\n"
        with _lock, open(LOG, "a") as f:
            f.write(line)
    except Exception:                                                        # noqa: BLE001
        pass


BANDS = [("<=100", 0, 100), ("101-1k", 101, 1_000), ("1k-10k", 1_001, 10_000),
         ("10k-100k", 10_001, 100_000), (">100k", 100_001, 10**9)]


def _band(r):
    if r is None:
        return "unranked"
    for name, lo, hi in BANDS:
        if lo <= r <= hi:
            return name
    return "unranked"


def rates(path: Path | None = None) -> dict:
    """Measured yields from the log. The denominator question is the whole point.

    Two rates are reported and they answer different questions:

        raw    badge / everything fetched          "what does a credit buy"
        live   badge / (everything - dead - wall)  "does Amazon publish for this listing"

    The gap between them is the dead rate, which is the number nobody was tracking.
    """
    p = path or LOG
    by_lane: dict = defaultdict(lambda: defaultdict(int))
    by_band: dict = defaultdict(lambda: defaultdict(int))
    if not p.exists():
        return {"rows": 0}
    n = 0
    with open(p) as f:
        for line in f:
            try:
                r = json.loads(line)
            except Exception:                                                # noqa: BLE001
                continue
            n += 1
            by_lane[r.get("lane", "?")][r.get("verdict", "?")] += 1
            by_band[_band(r.get("sales_rank"))][r.get("verdict", "?")] += 1

    def summarise(d):
        out = {}
        for k, c in d.items():
            tot = sum(c.values())
            dead = c.get("dead", 0) + c.get("wall", 0) + c.get("error", 0) + c.get("empty", 0)
            live = tot - dead
            out[k] = {"n": tot, "badge": c.get("badge", 0),
                      "raw": round(c.get("badge", 0) / tot, 4) if tot else 0.0,
                      "live": round(c.get("badge", 0) / live, 4) if live > 0 else None,
                      "dead_rate": round(c.get("dead", 0) / tot, 4) if tot else 0.0,
                      "counts": dict(sorted(c.items()))}
        return out

    return {"rows": n, "by_lane": summarise(by_lane), "by_band": summarise(by_band),
            "note": "sales_rank is a CATEGORY rank; bands compare unlike things"}


if __name__ == "__main__":
    import sys
    r = rates()
    if not r.get("rows"):
        print(f"no observations yet at {LOG}", file=sys.stderr)
        raise SystemExit(1)
    print(f"{r['rows']:,} observations · {LOG}\n")
    for title, key in (("BY LANE", "by_lane"), ("BY RANK BAND (category rank — see note)", "by_band")):
        print(title)
        print(f"  {'':<14}{'n':>7}{'badge':>7}{'raw':>8}{'live':>8}{'dead':>8}   counts")
        for k, v in sorted(r[key].items(), key=lambda x: -x[1]["n"]):
            live = f"{v['live']:.0%}" if v["live"] is not None else "  -"
            print(f"  {k:<14}{v['n']:>7,}{v['badge']:>7,}{v['raw']:>8.1%}{live:>8}"
                  f"{v['dead_rate']:>8.1%}   {v['counts']}")
        print()
