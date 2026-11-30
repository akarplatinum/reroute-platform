"""The exit layer: pick an address, keep its session warm, and know when it has burned.

This is the part of Firecrawl that Firecrawl does not open-source. Their AGPL repo is the crawler —
queueing, Playwright, markdown, extract. `fire-engine`, the anti-bot and stealth-proxy layer, is
cloud-only, and it is the only part we need. So we build that part, for one target, from measured
behaviour rather than from a vendor's marketing.

SIX FACTS THIS MODULE IS SHAPED BY. Every one was measured on 2026-08-12; none came from docs.

1. EXIT QUALITY IS PER-ENDPOINT, NOT GLOBAL. The single most expensive mistake of the day.
   Residential (Shifter) held 0 walls across 39 /dp/ fetches, then walled repeatedly on
   /s?rh=p_89 and collapsed a 500-page run to 26 pages. Datacenter is the reverse: 5/5 and
   3,179-pages-0-walls on the search endpoints, unremarkable on /dp/.
   A router with one health score per exit will therefore route confidently and wrongly. Health is
   keyed (exit, endpoint_class) and nothing else is trustworthy.

2. THE STRIP IS PER-ASIN, NOT PER-EXIT. Four exits — datacenter+python TLS, datacenter+chrome TLS,
   residential+chrome TLS, proxied-residential — against the SAME 30 ASINs returned IDENTICAL
   verdicts, 0 of 30 differing. So on /dp/ no exit buys yield, and any router that "learns" an exit
   is better at units is learning noise. Only walls and skeletons are exit-attributable.

3. EXITS BURN UNDER SUSTAINED LOAD, NOT ON CONTACT. One Shifter sticky session survived a 5-request
   probe cleanly and cooked partway through ~500. ProxyScrape's pool burned at ~8,000 cumulative.
   So the health signal has to be a RATE OVER A WINDOW, and each exit needs a per-run request
   ceiling, or the router discovers the burn by causing it.

4. WARM-UP COSTS 7 REQUESTS AND BINDS TO ONE ADDRESS. Two site pages plus five throwaway /dp/;
   six cold requests wall, everything after succeeds. The jar belongs to the address that earned
   it, so per-request rotation is a permanently cold session. Sessions must be LONG and rotation
   must be triggered by detection, never by a timer. At 20 requests a session, warm-up is 35% of
   the spend; at 500 it is 1.4%.

5. THERE ARE FOUR OUTCOMES. `wall | incomplete | stripped | ok`. Amazon serves a ~325KB skeleton of
   a live page — right title, working cart, no price, no figure — which cleared the old 50KB floor
   and was recorded as "Amazon showed no figure". Measured on B092VHYJ28: 327KB no figure, then
   3.39MB figure=200, seconds apart. `incomplete` is a statement about our fetch, never about the
   product, and it is retried rather than recorded.

6. THE FAILURE MODE OF THIS WHOLE SYSTEM IS SUCCESS-SHAPED. units-worker reported "91% blocked" for
   a page that answered. discovery reported "nothing missing" over 3.7M unadmitted ASINs.
   brand_search swept 26 pages of an intended 500 and exited 0. A lane that cannot distinguish
   "did no work" from "found nothing" will always report the flattering one, so `claimed` and
   `landed` are recorded separately here and reconciled by the auditor.

WHAT THIS MODULE IS NOT. It is not a fetcher and not a parser — `reroute_crawl` and
`brand_search_pass` own those. It owns exit selection, session lifetime, and the health ledger.
"""
from __future__ import annotations

import os
import sqlite3
import time
from dataclasses import dataclass, field

# Endpoint classes. Kept coarse on purpose: these are the groupings whose exit behaviour was
# actually MEASURED to differ. Splitting finer than the evidence invents distinctions.
EP_PRODUCT = "dp"            # /dp/<asin>          — residential clean, datacenter clean, strip is per-ASIN
EP_SEARCH = "search"         # /s?k= and /s?rh=    — datacenter clean, residential BURNS
EP_STOREFRONT = "storefront"  # /sp?seller=        — ProxyScrape datacenter ~96%, per storefront_names

# Per-run request ceiling per exit, by kind. Fact 3: the burn is cumulative, so this is the only
# lever that prevents the router discovering a limit by crossing it. Datacenter is uncapped because
# 3,179 sequential pages produced zero walls and no ceiling has been observed.
CEILING = {"datacenter": 0, "residential": 150, "mobile": 400}

WARMUP_COST = 7              # fact 4 — amortised against session length, not paid per request
WINDOW = 25                  # fact 3 — health is a rate over a window, never a lifetime total
BURN_RATE = 0.25             # bad/window above which an exit is retired for this endpoint class

# Shifter selects country and sticky session through USERNAME SUFFIXES, not through ports or
# headers, and an untagged username exits wherever the pool happens to put it.
#
# MEASURED 2026-08-14, consecutive sticky sessions off the same credential:
#
#     <user>-sid-rr0    24.17.62.41     US   Comcast
#     <user>-sid-rr1    156.201.22.55   EG   TE-AS
#
# Both connect and both return 200, so nothing downstream can tell them apart — but Amazon serves
# a different storefront, different prices and a different units figure to a non-US address. Every
# lane in this project was building `-sid-rrN` with no country, so roughly half the residential
# streams have been reading the wrong site while reporting success. That is the failure shape this
# module's fact 6 is about: success-shaped, and invisible without checking where the exit landed.
#
# The suffix vocabulary is narrow. `-country-us` works in either position; `-region-us` and
# `-country-us-session-N` are both refused at CONNECT with a 400, so this builds only the two
# forms that were measured to work and does not guess at others.
SHIFTER_COUNTRY = "us"


def tag_shifter(proxy: str, sid: str | None = None, country: str | None = None) -> str:
    """Add country (and an optional sticky session id) to a Shifter proxy URL's username.

    Idempotent on the country: a URL that already carries `-country-` is returned with only the
    session applied, so callers that compose this with a credential someone has already tagged by
    hand do not end up with two country suffixes and a 400.
    """
    if not proxy:
        return proxy
    cc = (os.environ.get("SHIFTER_COUNTRY", SHIFTER_COUNTRY) if country is None else country)
    cc = (cc or "").strip().lower()
    scheme, rest = proxy.split("://", 1)
    user, tail = rest.split(":", 1)
    if cc and "-country-" not in user:
        user = f"{user}-country-{cc}"
    if sid:
        user = f"{user}-sid-{sid}"
    return f"{scheme}://{user}:{tail}"


@dataclass
class Exit:
    """One address, or one sticky session that behaves as one address."""

    exit_id: str
    kind: str                        # datacenter | residential | mobile
    proxy: str | None = None         # None means this machine's own egress
    cost_per_gb: float = 0.0         # datacenter ingress is free; residential is $1-8; mobile ~$0.10
    session: object | None = None    # the warm curl_cffi session, once established
    warmed_at: float = 0.0
    served: int = 0                  # requests this run, against CEILING
    recent: list[str] = field(default_factory=list)   # rolling outcomes, len <= WINDOW

    @property
    def warm(self) -> bool:
        return self.session is not None and self.warmed_at > 0

    @property
    def exhausted(self) -> bool:
        cap = CEILING.get(self.kind, 0)
        return bool(cap) and self.served >= cap

    def note(self, outcome: str) -> None:
        self.served += 1
        self.recent.append(outcome)
        if len(self.recent) > WINDOW:
            self.recent.pop(0)

    @property
    def burning(self) -> bool:
        """Bad rate over the window. `incomplete` is NOT bad — it is our fetch, not their refusal."""
        if len(self.recent) < WINDOW:
            return False
        bad = sum(1 for o in self.recent if o == "wall")
        return bad / len(self.recent) > BURN_RATE


SCHEMA = """
CREATE TABLE IF NOT EXISTS exit_health (
  exit_id       TEXT NOT NULL,
  endpoint      TEXT NOT NULL,          -- EP_* — fact 1, health is meaningless without it
  day           TEXT NOT NULL,
  ok            INT DEFAULT 0,
  walled        INT DEFAULT 0,
  incomplete    INT DEFAULT 0,          -- tracked apart: our fetch, not their refusal
  stripped      INT DEFAULT 0,          -- fact 2: per-ASIN, so NOT evidence about the exit
  bytes         INT DEFAULT 0,
  PRIMARY KEY (exit_id, endpoint, day)
);
CREATE TABLE IF NOT EXISTS exit_run (
  run_id        TEXT PRIMARY KEY,
  exit_id       TEXT, endpoint TEXT, started_at TEXT, finished_at TEXT,
  claimed       INT DEFAULT 0,          -- what the lane says it did      \\ fact 6:
  landed        INT DEFAULT 0,          -- what is actually in the store  / reconciled, never assumed
  note          TEXT
);
"""


def ensure(db: sqlite3.Connection) -> None:
    db.executescript(SCHEMA)


def record(db: sqlite3.Connection, exit_id: str, endpoint: str, outcome: str, nbytes: int = 0):
    """One fetch outcome. `outcome` is one of wall | incomplete | stripped | ok."""
    col = {"ok": "ok", "wall": "walled", "incomplete": "incomplete",
           "stripped": "stripped"}[outcome]
    ensure(db)
    db.execute(
        "INSERT INTO exit_health(exit_id, endpoint, day, %s, bytes) "
        "VALUES (?,?,date('now'),1,?) "
        "ON CONFLICT(exit_id, endpoint, day) DO UPDATE SET %s = %s + 1, bytes = bytes + ?"
        % (col, col, col), (exit_id, endpoint, nbytes, nbytes))


def yields(db: sqlite3.Connection, endpoint: str, days: int = 7) -> dict:
    """Measured wall rate per exit FOR THIS ENDPOINT. The router's only input. See fact 1."""
    ensure(db)
    out = {}
    for eid, ok, walled, inc in db.execute(
            "SELECT exit_id, sum(ok), sum(walled), sum(incomplete) FROM exit_health "
            " WHERE endpoint = ? AND day >= date('now', ?) GROUP BY exit_id",
            (endpoint, "-%d days" % days)):
        tried = (ok or 0) + (walled or 0)
        out[eid] = {"tried": tried, "wall_rate": (walled or 0) / tried if tried else None,
                    "incomplete": inc or 0}
    return out


def choose(db: sqlite3.Connection, pool: list[Exit], endpoint: str) -> Exit | None:
    """Cheapest exit that is warm, unexhausted, not burning, and has no measured wall history here.

    ORDER MATTERS AND IT IS NOT COST-FIRST. An exit that walls is not cheap, it is infinite: the run
    it kills costs more than the bandwidth it saved. So eligibility is decided on measured wall rate
    for THIS endpoint, and only the survivors are ranked by price.

    An exit with no history here is tried — but it is tried LAST among equals, because fact 3 says
    the burn shows up under load and an untested exit is a liability, not an opportunity.
    """
    hist = yields(db, endpoint)
    live = [e for e in pool if not e.exhausted and not e.burning]
    if not live:
        return None

    def rank(e: Exit):
        h = hist.get(e.exit_id)
        wall = h["wall_rate"] if h and h["wall_rate"] is not None else None
        untested = wall is None
        # (disqualified, untested, wall rate, price, prefer already-warm)
        return (1 if (wall is not None and wall > BURN_RATE) else 0,
                1 if untested else 0,
                wall if wall is not None else 0.0,
                e.cost_per_gb,
                0 if e.warm else 1)

    best = sorted(live, key=rank)[0]
    return None if rank(best)[0] else best


def reconcile(db: sqlite3.Connection, run_id: str, claimed: int, landed: int, note: str = ""):
    """Fact 6. A lane that claims more than it deposits is failing, whatever its exit code said.

    brand_search reported Result=success having swept 26 pages of an intended 500, because one
    benched lane made every remaining brand 'no lane free' and that is not an error. The gap between
    these two numbers is the only signal that catches that class of failure, and it is the reason
    this table exists rather than trusting a lane's own summary line.
    """
    ensure(db)
    db.execute("INSERT INTO exit_run(run_id, claimed, landed, finished_at, note) "
               "VALUES (?,?,?,datetime('now'),?) "
               "ON CONFLICT(run_id) DO UPDATE SET claimed=excluded.claimed, "
               "  landed=excluded.landed, finished_at=excluded.finished_at, note=excluded.note",
               (run_id, claimed, landed, note))


def from_env() -> list[Exit]:
    """The pool this machine can actually reach right now.

    Datacenter first and deliberately: it is free (AWS ingress is not billed), it is the only class
    measured clean on the search endpoints, and it has no observed request ceiling.
    """
    pool = [Exit("local", "datacenter", None, 0.0)]
    shifter = os.environ.get("SHIFTER_PROXY", "").strip()
    if shifter:
        # Sticky sessions, one per lane. Fact 4: the jar binds to the address, so lanes must not
        # share an exit; fact 3: each is capped so no single session eats a whole run. The country
        # tag is not optional — see `tag_shifter`: without it these four lanes land in four
        # unrelated countries and only some of them are reading amazon.com's US storefront.
        for i in range(4):
            pool.append(Exit("shifter-%d" % i, "residential",
                             tag_shifter(shifter, sid="rr%d" % i), 3.0))
    return pool
