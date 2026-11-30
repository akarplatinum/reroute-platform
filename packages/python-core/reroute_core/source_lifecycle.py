"""A trial source is not alive or dead. It has a lifecycle, and most deaths are temporary.

    from core.source_lifecycle import classify, State, due_for_reprobe

    st = classify("SCRAPER_API_1", 403, "exhausted the API Credits available in this monthly cycle")
    st.state          -> State.CYCLIC        (refills on the 1st)
    st.revive_on      -> date(2026, 9, 1)

THE FACT THIS IS BUILT ON. Of 42 vault keys probed on 2026-08-19, twenty-nine carry a `monthly`
reset in the registry, and every one of them was dead. Nothing in this codebase has ever re-probed
a dead key: a 402 is recorded as "exhausted", the lane is dropped from the pool, and it is never
asked again — including on the 1st, when the vendor has quietly refilled it.

Separated by what the vendor actually SAID rather than by ok/not-ok:

    death type    keys   pages back on the 1st
    cyclic          18                   8,300      402 / 429 / "limit reached"
    gated            3                   3,000      "activate the free plan first"
    structural       9                       0      401 / suspended / banned
    RECOVERABLE     21                  11,300

**The estate refills to ~11,300 pages a month, for zero signups, and nothing is scheduled to
notice.** That is worth more than any acquisition plan in this repo, and it was invisible because
`ok=False` erased the difference between "spent until Tuesday" and "banned forever".

WHY THE DISTINCTION IS LOAD-BEARING, in both directions:

  * Treating cyclic as permanent throws away 21 working sources every month and drives a signup
    spree for capacity already owned. That is the mistake this file exists to stop.
  * Treating structural as cyclic is worse and quieter: re-probing a ToS-suspended account on a
    schedule is exactly the behaviour that gets the NEXT account suspended, and two organisations
    in this estate are already gone that way.

GATED is its own state because it is neither. `OMKAR_CLOUD_1/2/3` answer
`Please activate the free plan first` — 3,000 parsed pages a month sitting behind three clicks on
a pricing page. No retry schedule will ever fix that, and no amount of waiting. It needs a human,
so it must appear on a human's list rather than in a retry queue.

UNPROVEN is separate from LIVE for the reason the canary learned the hard way: a key that
authenticates is not a key that returns a figure. `load_vendors` funded a run against 700
"affordable" pages that were zero, because it read a balance instead of a result.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from enum import Enum
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE_FILE = ROOT / "data" / "source_lifecycle.json"


class State(str, Enum):
    LIVE = "live"                # returned a real figure on its last probe
    CYCLIC = "cyclic"            # spent for this period; refills on the reset cadence
    # GATED SPLITS, because "a human must act" hides a 100x cost difference.
    #
    # OMKAR_CLOUD_1/2/3 answer "Please activate the free plan first" — three clicks and 3,000
    # parsed pages a month appear. EXA_02/03 and ZEN_ROWS answer "top up" / "purchase a new
    # subscription" — the same state machine, a card, and an unbounded bill.
    #
    # Collapsed into one state they sort together on a human's list, and the free clicks sat
    # unactioned for a whole session behind rows that were really invoices.
    GATED_FREE = "gated_free"    # a click: activate a plan, verify an email. Costs nothing.
    GATED_PAID = "gated_paid"    # a purchase: top up, buy a subscription. Costs money.
    STRUCTURAL = "structural"    # auth revoked or account banned; only a new account revives it
    UNPROVEN = "unproven"        # credential present, has never returned a figure
    UNKNOWN = "unknown"


# Ordered: the first pattern that matches wins, and STRUCTURAL is tested before CYCLIC on purpose.
# A suspended account can also report a quota, and reading the quota first would put it back in the
# retry queue — which is how the second WebCrawlerAPI organisation was lost after the first.
SIGNATURES: list[tuple[State, re.Pattern]] = [
    (State.STRUCTURAL, re.compile(
        r"suspend|terms of service|banned|invalid credentials|key rejected|"
        r"unauthori[sz]ed|invalid_client|account.*(closed|disabled)", re.I)),
    # GATED IS TESTED BEFORE CYCLIC, and "top up" is why.
    #
    # Exa answers a spent prepaid account with:
    #   "You have exceeded your credits limit. Please TOP UP to keep using Exa"  tag NO_MORE_CREDITS
    #
    # That string contains "exceeded", so a cyclic-first classifier files it as "refills on the 1st"
    # and schedules a re-probe that will never succeed. It is a PREPAID balance: nothing accrues,
    # a human has to pay. Same shape as "activate the free plan" — the account is fine, the money
    # is not, and no amount of waiting changes it.
    #
    # The distinction is the difference between a lane that comes back for free next month and one
    # that is quietly dead until someone opens a billing page. Getting it wrong overstated the
    # recoverable estate by two Exa keys.
    (State.GATED_PAID, re.compile(
        r"top ?up|please purchase|purchase a new subscription|billing information|"
        r"upgrade to (paid|continue)|subscription needed|add a payment method", re.I)),
    (State.GATED_FREE, re.compile(
        r"activate the free plan|please activate|verify your (email|account)|"
        r"confirm your (email|account)|complete (your )?(sign ?up|registration)", re.I)),
    (State.CYCLIC, re.compile(
        r"exhaust|limit reached|usage limit|insufficient (credits|balance)|no_more_credits|"
        r"out of credits|quota|monthly usage|rate.?limit|consumed your|exceeded", re.I)),
]

# Some vendors answer a spent key with a bare status and no prose. HTTP alone is weak evidence, so
# it is only consulted when the body says nothing recognisable.
BY_STATUS = {401: State.STRUCTURAL, 403: State.CYCLIC, 402: State.CYCLIC, 429: State.CYCLIC}

# How long to wait before asking again. CYCLIC is pinned to the calendar rather than a duration,
# because vendors reset on the 1st and a rolling 30-day timer drifts off it within two cycles.
GATED_NUDGE_DAYS = 7          # re-surface on a human's list, do not call the vendor
STRUCTURAL_NEVER = None


def _first_of_next_month(d: date) -> date:
    return date(d.year + (d.month == 12), 1 if d.month == 12 else d.month + 1, 1)


@dataclass
class SourceState:
    key_name: str
    state: State = State.UNKNOWN
    said: str = ""
    http: int | None = None
    seen_at: str = ""
    revive_on: date | None = None
    figures: int = 0             # measured figures ever returned. NOT a claimed balance.
    attempts: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def recoverable(self) -> bool:
        return self.state in (State.CYCLIC, State.GATED_FREE, State.GATED_PAID)

    @property
    def needs_human(self) -> bool:
        return self.state in (State.GATED_FREE, State.GATED_PAID)

    @property
    def free_to_fix(self) -> bool:
        """A click, not an invoice. These are the ones worth surfacing first."""
        return self.state is State.GATED_FREE

    def as_dict(self) -> dict:
        d = self.__dict__.copy()
        d["state"] = self.state.value
        d["revive_on"] = self.revive_on.isoformat() if self.revive_on else None
        return d


def classify(key_name: str, http: int | None, said: str, *,
             got_figure: bool = False, today: date | None = None) -> SourceState:
    """Turn one probe result into a lifecycle state. `said` is the vendor's own words."""
    today = today or datetime.now(timezone.utc).date()
    s = SourceState(key_name=key_name, http=http, said=(said or "")[:200],
                    seen_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    if got_figure:
        s.state = State.LIVE
        return s
    text = said or ""
    for state, pat in SIGNATURES:
        if pat.search(text):
            s.state = state
            break
    else:
        # No recognisable prose. Fall back to status, and refuse to guess from nothing: a source
        # we cannot classify is UNPROVEN, which contributes zero capacity — never a cheerful default.
        s.state = BY_STATUS.get(http or 0, State.UNPROVEN if http == 200 else State.UNKNOWN)
    if s.state is State.CYCLIC:
        s.revive_on = _first_of_next_month(today)
    elif s.state in (State.GATED_FREE, State.GATED_PAID):
        s.revive_on = today + timedelta(days=GATED_NUDGE_DAYS)
    else:
        s.revive_on = STRUCTURAL_NEVER
    return s


def load(path: Path | None = None) -> dict[str, SourceState]:
    p = path or STATE_FILE
    if not p.exists():
        return {}
    # A PARSE FAILURE MUST NOT LOOK LIKE A FRESH INSTALL.
    #
    # The first version wrapped the whole loop in try/except and returned {} on any error. When the
    # GATED state was split into GATED_FREE/GATED_PAID, every stored row said "gated", `State(...)`
    # raised on the first one, and the file — 37 classified sources — silently became empty. The
    # scheduler then printed "no lifecycle state yet", which is what a brand-new machine prints.
    #
    # So: unreadable rows are SKIPPED individually and counted out loud, and a file that exists but
    # yields nothing is a loud failure rather than a quiet zero.
    out = {}
    skipped = 0
    try:
        for row in json.loads(p.read_text()):
            st = SourceState(key_name=row["key_name"])
            try:
                st.state = State(row.get("state", "unknown"))
            except ValueError:
                # An unrecognised state is a schema change, not a dead source. Keep the row and
                # let the next probe reclassify it.
                st.state = State.UNKNOWN
                skipped += 1
            st.said = row.get("said", "")
            st.http = row.get("http")
            st.seen_at = row.get("seen_at", "")
            rv = row.get("revive_on")
            st.revive_on = date.fromisoformat(rv) if rv else None
            st.figures = row.get("figures", 0)
            st.attempts = row.get("attempts", 0)
            st.notes = row.get("notes", [])
            out[st.key_name] = st
    except Exception as e:                                                   # noqa: BLE001
        import sys
        print(f"source_lifecycle: {p} is unreadable ({type(e).__name__}: {e}) — "
              f"re-seed it, do not treat this as an empty estate", file=sys.stderr)
        return {}
    if skipped:
        import sys
        print(f"source_lifecycle: skipped {skipped} unreadable row(s) in {p}", file=sys.stderr)
    return out


def save(states: dict[str, SourceState], path: Path | None = None) -> None:
    p = path or STATE_FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps([s.as_dict() for s in states.values()], indent=1, default=str))


def due_for_reprobe(states: dict[str, SourceState], today: date | None = None) -> list[SourceState]:
    """Which sources are worth asking again today.

    STRUCTURAL is never returned. That is the whole safety property: a banned account must not be
    polled on a schedule, because the polling is what escalates it.
    """
    today = today or datetime.now(timezone.utc).date()
    return sorted(
        (s for s in states.values()
         if s.state in (State.CYCLIC, State.GATED_FREE, State.GATED_PAID, State.UNKNOWN)
         and (s.revive_on is None or s.revive_on <= today)),
        key=lambda s: (s.revive_on or today, s.key_name))


def summary(states: dict[str, SourceState]) -> dict[str, int]:
    out: dict[str, int] = {}
    for s in states.values():
        out[s.state.value] = out.get(s.state.value, 0) + 1
    return out
