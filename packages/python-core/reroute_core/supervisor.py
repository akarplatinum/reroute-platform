"""Which lane serves which fact, and what happens when one stops working.

WHAT THIS IS NOT. Not a fetcher, not a parser, not a spend authority. `Ledger.reserve()` stays the
only authority on money, `core.lanes` on who owns an ASIN, `core.governor` on address rate. This
decides ROUTING and nothing else.

THE MODEL ALREADY EXISTED IN MINIATURE. `analysis/units_drain.py` is an ordered chain with a
per-item `tried` set and an advance rule separating our failure from the listing's answer. What it
lacked was a persisted opinion about which lane deserves the head of the chain, a way to say "no
lane can serve this, refuse", and any way for a second process to know what the first learned. This
is that chain with its memory moved out of the process.

THE ONE ABSTRACTION, AND IT COLLAPSES FOUR VOCABULARIES RATHER THAN ADDING A FIFTH.
`core/observation.py` has six states, `core/exits.py` four, `governor.signal` five, `Ledger.record`
three. A router needs exactly one question answered: whose failure was it?

    ANSWER  the target answered. Do not retry, do not blame.
    OURS    our fetch broke. Retry elsewhere, blame softly.
    THEIRS  they refused US. Retry elsewhere, blame hard, back off.

That split drives retry, benching, backoff and metric tags at once. `incomplete` deliberately sits
in OURS, not THEIRS: a skeleton page is our fetch failing, and treating it as a rate signal would
back a healthy lane off for nothing.

CAPABILITY IS A MEASURED NUMBER, NOT A PARAGRAPH. Each lane declares `facts: {fact -> fidelity}`
with its denominator in a comment. `dp_direct` declares `units: 0.0 (0/5)`, so `pick("units")` can
never select it: docs/LANE_STATUS.md's "/dp/ owns nothing" stops being a line someone has to
remember and becomes enforcement.

STATE LIVES IN data/governor.db, NEVER data/reroute.db. Ten processes contend on the harvest store
and `database is locked` is a live problem there; per-request health writes must not join that
queue. Nothing in this schema is keyed by day, which is the governor bug restated as a rule.
"""
from __future__ import annotations

import contextlib
import os
import socket
import sqlite3
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # so `python3 core/supervisor.py` works

from core import governor, metrics

DB = Path(os.environ.get("REROUTE_GOVERNOR_DB",
                         Path(__file__).resolve().parents[1] / "data" / "governor.db"))

# ── verdict classes ──────────────────────────────────────────────────────────────────────────
ANSWER = frozenset({"badge", "dead", "live_no_badge", "ok", "unmatched"})
OURS = frozenset({"empty", "error", "thin", "incomplete", "timeout"})
THEIRS = frozenset({"wall", "stripped", "blocked", "503", "429"})
RETRY_ON = OURS | THEIRS


def klass(verdict: str) -> str:
    if verdict in ANSWER:
        return "answer"
    if verdict in THEIRS:
        return "theirs"
    if verdict in OURS:
        return "ours"
    return "ours"          # an unknown verdict is OUR problem until proven otherwise


# ── tuning, reused from the passes that measured it ──────────────────────────────────────────
WINDOW = 40                # badge_vendor_pass.WINDOW
MAX_LANES = 3              # badge_vendor_pass.MAX_TRIES
STRIKES_TO_BENCH = 3       # consecutive THEIRS
SOFT_TO_BENCH = 25         # badge_vendor_pass.BENCH_AFTER_LOCAL
BACKOFF_BASE = governor.BACKOFF_BASE
BACKOFF_MAX = governor.BACKOFF_MAX
SOFT_BACKOFF = 300         # our fault is usually transient: a short bench, not a half-day one
PROBE_N = 5                # clean results needed to leave probation
PROBE_FRACTION = 0.5       # an untested lane ranks at half the best PROVEN lane
FIDELITY_FLOOR = 0.5       # a fallback must reach half the best possible lane's measured fidelity
MIN_EVIDENCE = 4           # below this, a score is a guess


# A fact's value in `Lane.facts` has THREE meanings and they are not interchangeable. The
# labelling protocol makes the same distinction about data and it matters just as much about
# capability:
#
#   absent from the dict   this lane cannot produce the fact. Never selected.
#   0.0                    MEASURED to produce nothing usable. Never selected, and the measurement
#                          is the enforcement -- dp_direct on units, 0/5.
#   UNMEASURED (None)      declared capable, never measured on a fair denominator. Selectable, but
#                          only behind every measured lane, and the reading is flagged so nobody
#                          mistakes an unproven lane for a proven one.
#
# Collapsing the last two would mean either inventing a number or dropping a working lane, and this
# estate has done the first often enough that the third state is worth the complexity.
UNMEASURED = None


@dataclass(frozen=True)
class Lane:
    lane: str
    facts: dict                 # fact -> MEASURED fidelity (or UNMEASURED), denominator in comment
    endpoint: str | None = None # governor.EP_* when it leaves from our address
    address: str | None = None  # "box" for our egress; None for vendor-proxied (no governor)
    cost: int = 0               # 0 free · 1 metered-free · 2 bandwidth/credits · 3 money
    max_conc: int = 1           # HARD ceiling, enforced ACROSS processes
    # WHAT PACES THIS LANE. A plain "wired / not wired" flag reported nine lanes as unfinished
    # forever, including ones that will never route through here because there is no routing
    # decision to make -- and a drift item that can never be cleared is one people learn to skip.
    # Each value below was verified against the call sites, not assumed:
    #
    #   supervisor   routes through admit(), so it is paced, benched and governed in one place
    #   governor     calls core.governor directly: wait/check/signal. Honest, just not routed
    #   own_bucket   has its own rate authority (core.spapi_bucket, core.keepa_bucket)
    #   external     leaves someone else's pool, so our address is not the thing being limited
    #   in_run       paced only WITHIN a run, by badge_vendor_pass's per-lane rpm gap. THIS IS THE
    #                REAL GAP: the bench does not survive a restart and the governor's daily budget
    #                for that endpoint is never decremented, which is how an address gets throttled
    #   ""           nothing paces it at all
    paced_by: str = ""
    note: str = ""


# Every fidelity below is measured, with its denominator. Where a lane cannot produce a fact at all
# it is absent, and where it demonstrably produces a WRONG answer it is declared 0.0 so the router
# refuses it rather than relying on anyone remembering.
LANES: dict[str, Lane] = {l.lane: l for l in [
    Lane("jina_dp", {"units": 0.875},                       # 14/16
         endpoint=governor.EP_PRODUCT, address="box", cost=0, max_conc=6, paced_by="in_run",
         note="the only lane that RENDERS, so the only one that beats the /dp/ strip"),
    Lane("jina_sp", {"seller_name": 0.96, "seller_address": 1.0},   # 6/6 vs Keepa
         endpoint=governor.EP_STOREFRONT, address="box", cost=0, max_conc=4,
         paced_by="in_run"),
    Lane("brand_search", {"brand_asins": 1.0, "units": 0.38},       # 458/1203
         endpoint=governor.EP_SEARCH, address="box", cost=0, max_conc=1, paced_by="governor",
         note="STRICTLY SEQUENTIAL: 4-way concurrency returned HTTP 503 on everything"),
    Lane("asin_search", {"units": 0.917},                   # 11/12, 11/11 exact vs Keepa
         endpoint=governor.EP_SEARCH, address="box", cost=0, max_conc=1,
         note="NOT BUILT, and the premise is now false: measured 2026-08-26, Amazon returned "
              "503 to 6 of 6 ASIN-form and 6 of 7 brand-form search requests from our address, "
              "paced at 3-5s. The earlier 21.4/min with zero walls no longer holds"),
    Lane("dp_direct", {"units": 0.0, "merchant_id": 1.0, "buybox_price": 1.0},   # 0/5, 5/5, 5/5
         endpoint=governor.EP_PRODUCT, address="box", cost=0, max_conc=2, paced_by="in_run",
         note="units are STRIPPED here; declared 0.0 so the router can never pick it for them"),
    Lane("sp_proxyscrape", {"seller_name": 0.96},
         endpoint=governor.EP_STOREFRONT, address="proxyscrape", cost=2, max_conc=4,
         paced_by="in_run"),
    Lane("spapi_offers", {"offers": 1.0, "buybox_price": 1.0, "sales_rank": 1.0},
         cost=1, max_conc=1, paced_by="own_bucket"),
    Lane("keepa", {"units": 1.0, "history_90d": 1.0, "seller_name": 1.0},
         cost=3, max_conc=1, paced_by="own_bucket",
         note="the answer key. Only genuinely exclusive for history_90d"),
    # ── vendor page lanes, the units_drain chain ─────────────────────────────────────────────
    # Fidelity measured 2026-08-26 over 75,419 recorded observations, on the ONLY denominator that
    # compares lanes fairly: ASINs KNOWN TO PUBLISH A FIGURE, meaning some lane returned a badge
    # for them at some point (4,634 of them). Raw badge rate over the whole queue measures the
    # QUEUE and not the lane -- only 6-8% of listings below sales rank 100k publish a figure at
    # all, so a lane pointed at the tail scores 8% and one pointed at the head scores 86% whatever
    # either can actually read. On the fair denominator exa is 3,987/4,634 and crawlbase 651/681.
    Lane("exa", {"units": 0.860},                           # 3987/4634
         cost=2, max_conc=6, paced_by="supervisor",
         note="the largest lane by volume: 47k ASINs attempted"),
    Lane("crawlbase", {"units": 0.956},                     # 651/681
         cost=2, max_conc=4, paced_by="supervisor",
         note="higher fidelity than exa but a much smaller sample, and it sees `stripped` often"),
    Lane("youcom", {"units": 1.0},                          # 5/5 -- SMALL. See below.
         cost=2, max_conc=4, paced_by="supervisor",
         note="5 of 5 is not a fidelity measurement yet; score() will rank it on live results"),
    Lane("unwrangle", {"units": UNMEASURED},                # 0 ASINs with a known figure attempted
         cost=2, max_conc=2, paced_by="supervisor",
         note="8 attempts, none on an ASIN known to publish a figure, so there is NO denominator "
              "and declaring a number here would be inventing one"),

    Lane("replit_fc", {"brand_asins": 1.0, "units": 0.38},
         address="firecrawl", cost=2, max_conc=0, paced_by="external",
         note="exits Firecrawl's pool, never our address, so no governor pressure"),
]}

SCHEMA = """
CREATE TABLE IF NOT EXISTS lane_health (
  lane TEXT NOT NULL, fact TEXT NOT NULL,
  win  TEXT NOT NULL DEFAULT '',   -- last WINDOW outcomes, one char each: a=answer o=ours t=theirs
  ms_avg REAL NOT NULL DEFAULT 0,  -- EWMA, so the row stays fixed width forever
  -- Refusals since the last real ANSWER, not since the last non-refusal: a local error of ours
  -- says nothing about whether they are still refusing us, so it must not clear the count. An
  -- alternating wall/empty sequence therefore still benches, which is correct and is what the
  -- word "consecutive" here used to deny.
  strikes INT NOT NULL DEFAULT 0,  -- their refusals since the last answer. Drives backoff.
  soft    INT NOT NULL DEFAULT 0,  -- our own failures since the last answer
  state   TEXT NOT NULL DEFAULT 'live',   -- live | probation | benched | halted
  until   REAL NOT NULL DEFAULT 0,
  probes  INT NOT NULL DEFAULT 0,
  reason  TEXT NOT NULL DEFAULT '',
  since   REAL NOT NULL DEFAULT 0,        -- when the CURRENT state began: the age an operator reads
  updated_at REAL NOT NULL DEFAULT 0,
  PRIMARY KEY (lane, fact)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS lane_slot (
  lane TEXT NOT NULL, slot INT NOT NULL, holder TEXT NOT NULL, fact TEXT NOT NULL,
  taken_at REAL NOT NULL, expires_at REAL NOT NULL,
  PRIMARY KEY (lane, slot)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS lane_event (
  ts REAL NOT NULL, lane TEXT NOT NULL, fact TEXT NOT NULL, kind TEXT NOT NULL,
  other TEXT, reason TEXT, run TEXT
);
CREATE INDEX IF NOT EXISTS idx_lane_event_ts ON lane_event(ts);
"""
EVENT_DAYS = 14


def _db() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB, timeout=30)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA busy_timeout=30000")
    db.executescript(SCHEMA)
    return db


def _health(db, lane: str, fact: str) -> dict:
    db.execute("INSERT OR IGNORE INTO lane_health(lane, fact, since, updated_at) VALUES (?,?,?,?)",
               (lane, fact, time.time(), time.time()))
    r = db.execute("SELECT win, ms_avg, strikes, soft, state, until, probes, reason, since "
                   "  FROM lane_health WHERE lane=? AND fact=?", (lane, fact)).fetchone()
    return dict(zip(("win", "ms_avg", "strikes", "soft", "state", "until", "probes", "reason",
                     "since"), r))


def _health_for(lane: str, fact: str) -> dict:
    """One lane's health, opening and closing its own connection. For tests and the CLI."""
    db = _db()
    try:
        h = _health(db, lane, fact)
        db.commit()
        return h
    finally:
        db.close()


def score(h: dict) -> float:
    """Recent usefulness per second. badge_vendor_pass.score, read from disk not a deque.

    `secs` is floored so a lane answering in microseconds -- which in practice means it answered
    with an error -- cannot dominate the ranking on speed alone.
    """
    win = h.get("win") or ""
    if len(win) < MIN_EVIDENCE:
        return 0.0
    good = win.count("a") / len(win)
    secs = max((h.get("ms_avg") or 0.0) / 1000.0, 0.20)
    return good / secs


@dataclass
class Decision:
    lane: str | None
    fact: str
    reason: str
    code: str                       # ok | no_lane | cost_gate | all_benched | degraded_only | halt
    fallback: bool = False
    degraded: float | None = None
    exclusive: bool = False
    unmeasured: bool = False        # the chosen lane's capability has never been measured
    blocked: tuple = ()             # lanes the governor is currently refusing, and why
    gated: tuple = ()


def pick(fact: str, *, tried: Sequence[str] = (), allow_cost: int = 0,
         allow_degraded: bool = False, db=None) -> Decision:
    """Which lane should serve this fact right now. `lane=None` means REFUSE, never a substitute."""
    own = db is None
    db = db or _db()
    try:
        cands = [L for L in LANES.values()
                 if fact in L.facts and L.facts[fact] != 0.0 and L.lane not in tried]
        if not cands:
            return Decision(None, fact, f"no lane declares {fact}", "no_lane")

        # Best possible fidelity is computed over ALL MEASURED candidates, healthy or not.
        # Measuring degradation against the best lane that is UP would let a bench silently
        # redefine full fidelity downward, which is exactly the hiding this design exists to
        # prevent. Unmeasured lanes are excluded from the denominator for the same reason in
        # reverse: an unproven lane must not be able to raise or lower the bar.
        measured = [L for L in cands if L.facts[fact] is not UNMEASURED]
        best_fid = max((L.facts[fact] for L in measured), default=None)

        gated = tuple(L.lane for L in cands if L.cost > allow_cost)
        cands = [L for L in cands if L.cost <= allow_cost]
        if not cands:
            return Decision(None, fact, f"every lane for {fact} costs more than allow_cost="
                            f"{allow_cost}", "cost_gate", gated=gated)

        # THE GOVERNOR PASS RUNS FIRST, BEFORE ANY HEALTH WRITE, AND THAT ORDER IS LOAD-BEARING.
        #
        # governor.check() opens its own connection to this same file and writes. Called from
        # inside the loop below, after _health()'s INSERT has opened a write transaction on `db`,
        # it blocks on our own lock for the full 30s busy_timeout -- on every candidate, on every
        # pick. That is the second time this exact self-deadlock has appeared in this module
        # (report() had it against governor.signal), so the rule is now stated once: NEVER call
        # into core.governor while holding an open write on data/governor.db.
        #
        # Why the check is here at all: a single `wall` on the box's /dp/ endpoint makes the
        # governor back the ADDRESS off for 30 minutes, which stops jina_dp completely -- while
        # this module, having seen one strike of the three it benches at, went on reporting the
        # lane `live`. An operator saw a healthy lane that nothing routed to, with no way from
        # here to learn why. Selecting it would also burn one of max_lanes on a request admit()
        # is certain to refuse.
        blocked = []
        for L in cands:
            if L.address and L.endpoint:
                ok_now, why = governor.check(L.address, L.endpoint)
                if not ok_now:
                    blocked.append((L.lane, why))
        blocked_names = {n for n, _ in blocked}

        alive = []
        now = time.time()
        for L in cands:
            if L.lane in blocked_names:
                continue
            h = _health(db, L.lane, fact)
            if h["state"] == "halted":
                continue                      # permanent, and no automation may lift it
            if h["state"] == "benched":
                if h["until"] > now:
                    continue
                db.execute("UPDATE lane_health SET state='probation', probes=0, since=? "
                           " WHERE lane=? AND fact=?", (now, L.lane, fact))
                h["state"] = "probation"
            alive.append((L, h))
        db.commit()
        if not alive:
            detail = "every lane for this fact is benched or halted"
            if blocked:
                detail += "; " + ", ".join(f"{n} is {w}" for n, w in blocked)
            return Decision(None, fact, detail, "all_benched",
                            exclusive=(len(cands) == 1), gated=gated,
                            blocked=tuple(n for n, _ in blocked))

        # An unmeasured lane is not degraded, it is unknown, so the floor does not apply to it.
        ok = [(L, h) for L, h in alive
              if L.facts[fact] is UNMEASURED or best_fid is None
              or L.facts[fact] >= FIDELITY_FLOOR * best_fid]
        degraded = None
        if not ok:
            if not allow_degraded:
                return Decision(None, fact,
                                f"only lanes below {FIDELITY_FLOOR:.0%} of best fidelity remain",
                                "degraded_only", exclusive=(len(cands) == 1), gated=gated)
            ok = alive

        best_proven = max((score(h) for _, h in ok), default=0.0)
        def rank(item):
            L, h = item
            s = score(h)
            if s == 0.0:                      # untested: sampled, never primary
                s = best_proven * PROBE_FRACTION
            if h["state"] == "probation":
                s *= 0.25
            # A lane whose capability was never measured sorts behind every measured one at the
            # same cost, however well it happens to be performing. Good recent luck is not a
            # fidelity measurement, and promoting it on that basis is how an unproven lane becomes
            # the primary without anyone deciding it should be.
            return (L.cost, 0 if L.facts[fact] is not UNMEASURED else 1, -s)
        ok.sort(key=rank)
        L, _h = ok[0]
        unmeasured = L.facts[fact] is UNMEASURED
        if not unmeasured and best_fid and L.facts[fact] < best_fid:
            degraded = L.facts[fact] / best_fid
        how = "never measured" if unmeasured else f"fidelity {L.facts[fact]:.2f}"
        return Decision(L.lane, fact, f"{L.lane} at {how}", "ok",
                        fallback=bool(tried) or degraded is not None,
                        degraded=degraded, exclusive=(len(cands) == 1), gated=gated,
                        unmeasured=unmeasured, blocked=tuple(n for n, _ in blocked))
    finally:
        if own:
            db.close()


# ── admission ────────────────────────────────────────────────────────────────────────────────
HOLDER = f"{os.getpid()}@{socket.gethostname()}"


class Ticket:
    """One in-flight request on a lane. `report()` is what teaches the supervisor anything."""

    def __init__(self, lane: str, fact: str, slot: int, run: str):
        self.lane, self.fact, self.slot, self.run = lane, fact, slot, run
        self.t0 = time.time()

    def report(self, verdict: str, *, ms: int | None = None, note: str = "") -> str:
        """Record the outcome. Returns the lane's state after it. Never raises."""
        cls = klass(verdict)
        ms = ms if ms is not None else int((time.time() - self.t0) * 1000)
        tags = [f"lane:{self.lane}", f"fact:{self.fact}"]
        metrics.count("lane.attempt", 1, tags=tags + [f"verdict:{verdict}", f"class:{cls}"])
        metrics.timing("lane.latency_ms", ms, tags=tags)
        state, rate_signal = "live", None
        try:
            db = _db()
            try:
                h = _health(db, self.lane, self.fact)
                win = ((h["win"] or "") + {"answer": "a", "ours": "o", "theirs": "t"}[cls])[-WINDOW:]
                avg = h["ms_avg"] or ms
                avg = avg * 0.8 + ms * 0.2                    # EWMA: fixed-width row, forever
                strikes, soft, state = h["strikes"], h["soft"], h["state"]
                until, reason, since = h["until"], h["reason"], h["since"]
                if cls == "answer":
                    strikes = soft = 0
                    if state == "probation":
                        probes = h["probes"] + 1
                        if probes >= PROBE_N:
                            state, reason, since = "live", "", time.time()
                            self._event(db, "revive", reason=f"{PROBE_N} clean results")
                        db.execute("UPDATE lane_health SET probes=? WHERE lane=? AND fact=?",
                                   (probes, self.lane, self.fact))
                elif cls == "theirs":
                    strikes += 1                  # cleared only by an ANSWER, see the schema note
                    if self.address_of() and LANES[self.lane].endpoint:
                        # DEFERRED UNTIL AFTER THE COMMIT, DELIBERATELY. governor.signal() opens a
                        # second connection to this same file and writes. Calling it here, inside
                        # the open health transaction, is a self-deadlock: the caller blocks on its
                        # own write lock for the full 30s busy_timeout on every refusal, which is
                        # the slowest possible moment to add 30 seconds to. Same rule the governor
                        # applies to its own sleep: never hold the write lock across a wait.
                        rate_signal = (self.address_of(), LANES[self.lane].endpoint, verdict)
                    if strikes >= STRIKES_TO_BENCH and state != "halted":
                        back = min(BACKOFF_BASE * (2 ** (strikes - STRIKES_TO_BENCH)), BACKOFF_MAX)
                        state, until, since = "benched", time.time() + back, time.time()
                        reason = f"{strikes} consecutive refusals; backing off {back/60:.0f} min"
                        self._event(db, "bench", reason=reason)
                        metrics.event(f"{self.lane} benched on {self.fact}", reason,
                                      alert="warning", tags=tags)
                else:
                    soft += 1
                    if soft >= SOFT_TO_BENCH and state != "halted":
                        state, until, since = "benched", time.time() + SOFT_BACKOFF, time.time()
                        reason = f"{soft} consecutive local failures"
                        self._event(db, "bench", reason=reason)
                db.execute(
                    "UPDATE lane_health SET win=?, ms_avg=?, strikes=?, soft=?, state=?, until=?,"
                    "       reason=?, since=?, updated_at=? WHERE lane=? AND fact=?",
                    (win, avg, strikes, soft, state, until, reason, since, time.time(),
                     self.lane, self.fact))
                db.commit()
            finally:
                db.close()
        except sqlite3.OperationalError:
            # A health write lost to a lock must not end the caller's run, but a dropped write that
            # nobody counts is the same class of bug as a passive checkpoint reporting success.
            metrics.count("supervisor.state_write_failed", 1, tags=tags)
        if rate_signal:
            with contextlib.suppress(Exception):
                governor.signal(*rate_signal)
        return state

    def address_of(self) -> str | None:
        return LANES[self.lane].address

    def _event(self, db, kind: str, *, other: str = "", reason: str = "") -> None:
        db.execute("INSERT INTO lane_event(ts, lane, fact, kind, other, reason, run) "
                   "VALUES (?,?,?,?,?,?,?)",
                   (time.time(), self.lane, self.fact, kind, other, reason, self.run))


@contextlib.contextmanager
def admit(lane: str, fact: str, *, run: str = "", ttl: int = 120) -> Iterator[Ticket | None]:
    """Take a cross-process slot on `lane`, pace it, and yield a Ticket. None means refused.

    Yields None rather than raising: refusal is an ordinary routing outcome and the caller's next
    move is to ask pick() again, not to unwind.

    OPTING A LANE IN WIRES IT INTO THE GOVERNOR AS A SIDE EFFECT. The governor sits in 1 of the 4
    lanes named in its own origin incident because each lane had to remember to call it. Here one
    call site does both, which is the whole migration strategy.
    """
    L = LANES.get(lane)
    if L is None:
        yield None
        return
    slot, db = None, _db()
    try:
        now = time.time()
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM lane_slot WHERE expires_at < ?", (now,))
        for i in range(max(L.max_conc, 1)):
            try:
                db.execute("INSERT INTO lane_slot(lane, slot, holder, fact, taken_at, expires_at) "
                           "VALUES (?,?,?,?,?,?)", (lane, i, HOLDER, fact, now, now + ttl))
                slot = i
                break
            except sqlite3.IntegrityError:
                continue
        db.commit()
        n = db.execute("SELECT COUNT(*) FROM lane_slot WHERE lane=?", (lane,)).fetchone()[0]
        metrics.gauge("lane.slots_in_use", n, tags=[f"lane:{lane}"])
    except sqlite3.OperationalError:
        with contextlib.suppress(Exception):
            db.rollback()
        db.close()
        metrics.count("lane.refused", 1, tags=[f"fact:{fact}", "reason:slot_lock"])
        yield None
        return
    if slot is None:
        db.close()
        metrics.count("lane.refused", 1, tags=[f"fact:{fact}", "reason:no_slot"])
        yield None
        return
    if L.address and L.endpoint and not governor.wait(L.address, L.endpoint):
        db.execute("DELETE FROM lane_slot WHERE lane=? AND slot=?", (lane, slot))
        db.commit(); db.close()
        metrics.count("lane.refused", 1, tags=[f"fact:{fact}", "reason:governor"])
        yield None
        return
    try:
        yield Ticket(lane, fact, slot, run)
    finally:
        with contextlib.suppress(Exception):
            db.execute("DELETE FROM lane_slot WHERE lane=? AND slot=?", (lane, slot))
            db.commit()
        db.close()


@dataclass
class Outcome:
    served_by: str | None = None
    verdict: str = ""
    value: object = None
    tried: tuple = ()
    degraded: float | None = None
    refused: str | None = None


def attempt(fact: str, key: str, fn: Callable[[str, str], tuple], *, run: str = "",
            allow_cost: int = 0, allow_degraded: bool = False,
            max_lanes: int = MAX_LANES) -> Outcome:
    """Walk the chain until a lane gives a real ANSWER. Every attempt is reported.

    `fn(lane, key) -> (verdict, value, ms)` is the caller's dispatch, which is what
    units_drain.FETCHERS already is minus the ordering.
    """
    tried: list[str] = []
    while len(tried) < max_lanes:
        d = pick(fact, tried=tuple(tried), allow_cost=allow_cost, allow_degraded=allow_degraded)
        if d.lane is None:
            metrics.count("lane.refused", 1, tags=[f"fact:{fact}", f"reason:{d.code}"])
            if d.exclusive:
                # The fact is now unobtainable at fidelity. This is the loudest thing here.
                metrics.count("lane.exclusive_lost", 1, tags=[f"fact:{fact}"])
            return Outcome(tried=tuple(tried), refused=d.code)
        if tried:
            metrics.count("lane.handoff", 1,
                          tags=[f"from:{tried[-1]}", f"to:{d.lane}", f"fact:{fact}"])
        with admit(d.lane, fact, run=run) as t:
            if t is None:
                tried.append(d.lane)
                continue
            try:
                verdict, value, ms = fn(d.lane, key)
            except Exception as e:                              # noqa: BLE001
                verdict, value, ms = "error", None, None
                t.report(verdict, note=f"{type(e).__name__}")
                tried.append(d.lane)
                continue
            t.report(verdict, ms=ms)
            tried.append(d.lane)
            if klass(verdict) == "answer":
                metrics.count("lane.served", 1,
                              tags=[f"lane:{d.lane}", f"fact:{fact}",
                                    f"degraded:{'true' if d.degraded else 'false'}"])
                return Outcome(d.lane, verdict, value, tuple(tried), d.degraded)
    return Outcome(tried=tuple(tried), refused="exhausted")


# ── operator surface ─────────────────────────────────────────────────────────────────────────
def halt(lane: str, fact: str | None, who: str, reason: str) -> int:
    """Permanently stop a lane. NEVER called by automation.

    Two organisations in this estate are already suspended for terms violations. A scheduled
    re-probe of a STRUCTURAL source is what produces the third, so lifting this needs a person with
    a name and a reason.
    """
    if not who or not reason:
        raise ValueError("halt() requires a name and a reason")
    db = _db()
    try:
        facts = [fact] if fact else list(LANES[lane].facts)
        for f in facts:
            _health(db, lane, f)
            db.execute("UPDATE lane_health SET state='halted', until=0, reason=?, since=?, "
                       "       updated_at=? WHERE lane=? AND fact=?",
                       (f"halted by {who}: {reason}", time.time(), time.time(), lane, f))
            db.execute("INSERT INTO lane_event(ts, lane, fact, kind, other, reason, run) "
                       "VALUES (?,?,?,?,?,?,?)", (time.time(), lane, f, "halt", who, reason, ""))
        db.commit()
        metrics.event(f"{lane} halted", f"{who}: {reason}", alert="warning",
                      tags=[f"lane:{lane}"])
        return len(facts)
    finally:
        db.close()


def revive(lane: str, fact: str | None, who: str, reason: str) -> int:
    """Lift a halt or a bench. Lands in probation, never straight back to primary."""
    if not who or not reason:
        raise ValueError("revive() requires a name and a reason")
    db = _db()
    try:
        facts = [fact] if fact else list(LANES[lane].facts)
        for f in facts:
            _health(db, lane, f)
            db.execute("UPDATE lane_health SET state='probation', until=0, strikes=0, soft=0, "
                       "       probes=0, reason=?, since=?, updated_at=? WHERE lane=? AND fact=?",
                       (f"revived by {who}: {reason}", time.time(), time.time(), lane, f))
            db.execute("INSERT INTO lane_event(ts, lane, fact, kind, other, reason, run) "
                       "VALUES (?,?,?,?,?,?,?)", (time.time(), lane, f, "revive", who, reason, ""))
        db.commit()
        return len(facts)
    finally:
        db.close()


def snapshot() -> dict:
    """Everything an operator or a dashboard needs, in one read."""
    db = _db()
    try:
        now = time.time()
        db.execute("DELETE FROM lane_slot WHERE expires_at < ?", (now,))
        db.execute("DELETE FROM lane_event WHERE ts < ?", (now - EVENT_DAYS * 86400,))
        db.commit()
        rows = db.execute("SELECT lane, fact, win, ms_avg, strikes, soft, state, until, probes, "
                          "       reason, since, updated_at FROM lane_health").fetchall()
        # One governor read per address/endpoint pair, taken with no write held. Both parts matter:
        # per-pair rather than per-row keeps a 20-row report to a handful of reads, and doing it
        # outside the loop keeps it off our own write lock.
        gov = {}
        for L in LANES.values():
            if L.address and L.endpoint and (L.address, L.endpoint) not in gov:
                ok_now, why = governor.check(L.address, L.endpoint)
                gov[(L.address, L.endpoint)] = "" if ok_now else why
        cols = ("lane", "fact", "win", "ms_avg", "strikes", "soft", "state", "until", "probes",
                "reason", "since", "updated_at")
        raw = [dict(zip(cols, r)) for r in rows]
        # EVERY DECLARED LANE APPEARS, not only the ones that have a health row.
        #
        # A row is created the first time pick() considers a lane -- and pick() now skips lanes the
        # governor is refusing BEFORE it touches health, so a lane blocked at the address never got
        # a row and vanished from this report completely. That is worse than the `live` it used to
        # report wrongly: an operator could at least see the wrong state, not an absent lane.
        seen_pairs = {(h["lane"], h["fact"]) for h in raw}
        for L in LANES.values():
            for fact, fid in L.facts.items():
                if fid == 0.0 or (L.lane, fact) in seen_pairs:
                    continue
                raw.append({"lane": L.lane, "fact": fact, "win": "", "ms_avg": 0.0, "strikes": 0,
                            "soft": 0, "state": "live", "until": 0, "probes": 0,
                            "reason": "never asked to do anything yet", "since": now,
                            "updated_at": now})
        health = []
        for h in raw:
            win = h["win"] or ""
            h["n"] = len(win)
            h["good"] = round(win.count("a") / len(win), 3) if win else None
            h["theirs"] = round(win.count("t") / len(win), 3) if win else None
            h["score"] = round(score(h), 3)
            h["fidelity"] = LANES[h["lane"]].facts.get(h["fact"]) if h["lane"] in LANES else None
            # A lane the governor is refusing is not usable, whatever this table says about it.
            # Reporting `live` for a lane that cannot leave the box is the same shape of lie as a
            # unit reporting `active` through 13,713 rejected calls. `gov` is read ONCE per
            # address/endpoint before this loop -- see the rule in pick().
            L = LANES.get(h["lane"])
            h["governor"] = gov.get((L.address, L.endpoint), "") if L is not None else ""
            if h["governor"] and h["state"] == "live":
                h["state"] = "blocked"
            h["age_s"] = int(now - (h["updated_at"] or now))
            h["state_age_s"] = int(now - (h["since"] or now))
            h["benched_for_s"] = int(max(0, h["until"] - now))
            health.append(h)
        health.sort(key=lambda h: ({"halted": 0, "benched": 1, "blocked": 2, "probation": 3,
                                    "live": 4}.get(h["state"], 5), -(h["score"] or 0)))
        slots = [dict(zip(("lane", "slot", "holder", "fact", "taken_at", "expires_at"), r))
                 for r in db.execute("SELECT lane, slot, holder, fact, taken_at, expires_at "
                                     "  FROM lane_slot ORDER BY lane, slot")]
        events = [dict(zip(("ts", "lane", "fact", "kind", "other", "reason"), r))
                  for r in db.execute("SELECT ts, lane, fact, kind, other, reason "
                                      "  FROM lane_event ORDER BY ts DESC LIMIT 60")]
        # Coverage per fact, computed from the SAME pick() the callers use, so this cannot drift.
        # `!= 0.0` rather than `> 0`, so an UNMEASURED lane still counts as declaring the fact.
        # `None > 0` is a TypeError, and treating it as absent would hide the lane from the map.
        facts = sorted({f for L in LANES.values() for f in L.facts if L.facts[f] != 0.0})
        coverage = []
        for f in facts:
            d = pick(f, allow_cost=3, db=db)
            free = pick(f, allow_cost=0, db=db)
            declared = [L.lane for L in LANES.values()
                        if f in L.facts and L.facts[f] != 0.0]
            coverage.append({"fact": f, "serving": d.lane, "code": d.code,
                             "free_lane": free.lane, "degraded": d.degraded,
                             "unmeasured": d.unmeasured, "blocked": list(d.blocked),
                             "declared": declared, "exclusive": len(declared) == 1})
        # Two DIFFERENT findings, because they need different actions and a combined count told
        # you neither. `in_run` lanes leave from OUR address and are paced only within a run, so a
        # bench dies with the process and the governor's daily budget for that endpoint is never
        # decremented -- that is how an address gets throttled. `unpaced` is worse still.
        in_run = [L.lane for L in LANES.values()
                  if L.paced_by == "in_run" and L.address == "box"]
        unpaced = [L.lane for L in LANES.values() if not L.paced_by]
        return {"generated_at": now, "health": health, "slots": slots, "events": events,
                "coverage": coverage, "in_run": in_run, "unpaced": unpaced,
                "paced_by": {L.lane: L.paced_by for L in LANES.values()},
                "facts_uncovered": [c["fact"] for c in coverage if c["serving"] is None]}
    finally:
        db.close()


def emit() -> dict:
    """Push the snapshot to Datadog. MOVEMENT and CONSEQUENCE, never a `lane.up` status field."""
    s = snapshot()
    for h in s["health"]:
        tags = [f"lane:{h['lane']}", f"fact:{h['fact']}"]
        if h["good"] is not None:
            metrics.gauge("lane.good_rate", h["good"], tags=tags)
        metrics.gauge("lane.benched_sec", h["benched_for_s"], tags=tags)
        # ONE gauge for "is this lane usable at all", because an operator's question is not
        # "did the supervisor bench it" but "can it do work". benched_sec alone read 0 for a lane
        # the governor had stopped completely, so a monitor built on it would have stayed silent.
        metrics.gauge("lane.unavailable", 0 if h["state"] in ("live", "probation") else 1,
                      tags=tags + [f"state:{h['state']}"])
        metrics.gauge("lane.strikes", h["strikes"], tags=tags)
        metrics.service_check(
            "lane.state", {"live": 0, "probation": 1, "blocked": 1, "benched": 2, "halted": 2}
            .get(h["state"], 3), tags=tags,
            message=h.get("governor") or h["reason"] or h["state"])
        metrics.gauge("lane.governor_blocked", 1 if h.get("governor") else 0, tags=tags)
    for c in s["coverage"]:
        metrics.gauge("fact.covered", 1 if c["serving"] else 0, tags=[f"fact:{c['fact']}"])
        metrics.gauge("fact.free", 1 if c["free_lane"] else 0, tags=[f"fact:{c['fact']}"])
    # A lane that leaves our address with no persisted pacing is how the address got throttled.
    # Stay loud, and keep the two states apart: they need different fixes.
    metrics.gauge("lane.in_run_only", len(s["in_run"]))
    metrics.gauge("lane.unpaced", len(s["unpaced"]))
    metrics.gauge("supervisor.reporting", 1)
    return s


def _fmt_age(sec: float) -> str:
    sec = int(sec)
    if sec < 90:
        return f"{sec}s"
    if sec < 5400:
        return f"{sec // 60}m"
    if sec < 172800:
        return f"{sec // 3600}h"
    return f"{sec // 86400}d"


def render(s: dict) -> str:
    out = ["LANE SUPERVISOR", ""]
    bad = [c for c in s["coverage"] if c["serving"] is None]
    if bad:
        out.append(f"  {len(bad)} FACT(S) HAVE NO LANE: " + ", ".join(c["fact"] for c in bad))
    else:
        out.append("  Every declared fact has a lane that can serve it.")
    out.append("")
    out.append("  fact                serving              free lane        declared")
    for c in s["coverage"]:
        mark = "!" if c["serving"] is None else ("x" if c["exclusive"] else " ")
        serving = c["serving"] or f"REFUSED ({c['code']})"
        if c["degraded"]:
            serving += f" @{c['degraded']:.0%}"
        out.append(f"  {mark} {c['fact']:<18}{serving:<21}{(c['free_lane'] or '-'):<17}"
                   f"{len(c['declared'])}")
    out += ["", "  lane              fact             state       n   good  score  age    note"]
    if not s["health"]:
        out.append("  no lane has reported an outcome yet")
    for h in s["health"]:
        good = f"{h['good']:.0%}" if h["good"] is not None else "  -"
        state = h["state"]
        if h["state"] == "benched":
            state += f" {_fmt_age(h['benched_for_s'])}"
        why = h.get("governor") or h["reason"]
        out.append(f"  {h['lane']:<18}{h['fact']:<17}{state:<12}{h['n']:<4}{good:>5}"
                   f"{h['score']:>7.2f}  {_fmt_age(h['age_s']):<7}{why[:44]}")
    if s["slots"]:
        out += ["", f"  {len(s['slots'])} slot(s) in flight"]
        for sl in s["slots"]:
            out.append(f"    {sl['lane']:<18}{sl['fact']:<17}{sl['holder']:<26}"
                       f"{_fmt_age(time.time() - sl['taken_at'])}")
    if s["in_run"]:
        out += ["", "  PACED ONLY WITHIN A RUN, and they leave from our own address:",
                "    " + ", ".join(s["in_run"]),
                "    A bench dies with the process, and the governor's daily budget for these",
                "    endpoints is never decremented. That is how an address gets throttled."]
    if s["unpaced"]:
        out += ["", "  NOTHING PACES THESE AT ALL:", "    " + ", ".join(s["unpaced"])]
    ev = [e for e in s["events"] if e["kind"] in ("bench", "halt", "revive")]
    if ev:
        out += ["", "  recent state changes"]
        for e in ev[:12]:
            out.append(f"    {_fmt_age(time.time() - e['ts']):>5} ago  {e['kind']:<7}"
                       f"{e['lane']}/{e['fact']}  {(e['reason'] or '')[:52]}")
    return "\n".join(out)


def main(argv: Sequence[str] | None = None) -> int:
    import argparse
    import json

    p = argparse.ArgumentParser(description="lane routing: who serves which fact, and why")
    p.add_argument("--json", action="store_true")
    p.add_argument("--emit", action="store_true", help="push gauges to Datadog")
    p.add_argument("--why", metavar="FACT", help="explain the routing decision for one fact")
    p.add_argument("--cost", type=int, default=0, help="highest cost tier --why may spend")
    p.add_argument("--halt", metavar="LANE")
    p.add_argument("--revive", metavar="LANE")
    p.add_argument("--fact", help="restrict --halt/--revive to one fact")
    p.add_argument("--who"), p.add_argument("--reason")
    a = p.parse_args(argv)

    if a.halt or a.revive:
        lane = a.halt or a.revive
        if lane not in LANES:
            print(f"unknown lane {lane}; known: {', '.join(sorted(LANES))}")
            return 2
        if not a.who or not a.reason:
            print("--who and --reason are required: this is a decision, not an automation")
            return 2
        n = (halt if a.halt else revive)(lane, a.fact, a.who, a.reason)
        print(f"{'halted' if a.halt else 'revived'} {lane} for {n} fact(s)")
        return 0

    if a.why:
        d = pick(a.why, allow_cost=a.cost)
        print(json.dumps({"fact": d.fact, "lane": d.lane, "code": d.code, "reason": d.reason,
                          "degraded": d.degraded, "exclusive": d.exclusive,
                          "priced_out": list(d.gated)}, indent=2))
        return 0 if d.lane else 1

    s = emit() if a.emit else snapshot()
    print(json.dumps(s, indent=2, default=str) if a.json else render(s))
    return 1 if s["facts_uncovered"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
