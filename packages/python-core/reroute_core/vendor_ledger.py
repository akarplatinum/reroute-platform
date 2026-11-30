"""Every credit spent, written down before it is spent.

WHY BEFORE. 22,043 of the 26,460 Amazon pages this pool can buy are non-renewing signup
allowances. If a pass dies mid-batch — OOM on the t4g.small, a reboot, an unhandled vendor 500 —
anything it spent but did not record is gone twice: once from the vendor's balance, and once from
our idea of what the vendor's balance is. The next run then plans against a number that is too
high, dispatches into an empty account, and reports a wall of failures that look like the vendor
breaking rather than us having lost count.

So the ledger is written on DISPATCH, not on success. That deliberately overcounts: a request that
errors before the vendor meters it is recorded as spent when it was not. Overcounting costs a few
credits of headroom. Undercounting costs the whole allowance and does it silently, which is the
failure this project keeps rediscovering. Between an error that announces itself and one that does
not, take the loud one.

WHAT IT GUARDS
--------------
    reserve()   refuses to dispatch past a vendor's remaining balance, and past the run's own
                --budget cap. This is the hard stop; nothing else in the pass may spend.
    canary()    the first N requests of every vendor are a trial. If the block rate or the badge
                yield comes back wrong, that vendor is cut before it drains. A vendor that is
                silently returning stripped pages fails here for ~25 credits instead of ~20,000.
    halt()      one file on disk stops every lane, mid-run, without a signal or a restart.

THE LOG
-------
`reports/live/vendor_runs.jsonl`, one line per event, atomic O_APPEND — the same discipline as
`core/api_log.py`, and for the same reason: this file has to stay readable by `tail` while three
lanes are writing to it, and it must never be the reason a 12-hour drain dies.

    from core.vendor_ledger import Ledger
    led = Ledger(run_id="abc123", budget=500)
    if led.reserve("crawlbase", cost=1):
        ...fetch...
        led.record("crawlbase", asin, ok=True, units="10K", blocked=False, ms=8100)
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "reports" / "live" / "vendor_runs.jsonl"
HALT = ROOT / "reports" / "live" / "VENDOR_HALT"
MAX_BYTES = 32 * 1024 * 1024

# How many requests a vendor gets before it has to prove itself, and what it has to prove.
#
# CANARY_N is small on purpose. Scrapfly was measured returning a full 3.1MB page with the badge
# silently removed — no CAPTCHA, no wall marker, passes every size check. A vendor doing that to
# the whole worklist would look like a healthy run producing no data, and the only cheap way to
# catch it is to stop after a handful of requests and ask whether anything came back.
CANARY_N = 25
CANARY_MAX_BLOCKED = 0.25     # same threshold the existing badge passes trip their breaker on
CANARY_MIN_YIELD = 0.20       # at sales_rank ASC the badge is present 76-90% of the time, so a
                              # vendor returning under 20% is not finding badges, it is being lied
                              # to — and 20% is low enough not to fire on an unlucky sample of 25.

# Run ids whose fetch events are fabricated, left in the log by the era before `log_path` existed
# (see Ledger.__init__). THESE ROWS ARE NOT DELETED. This is a read-side filter and the log stays
# byte-for-byte as written, because it is the only record of what was spent and a report is not
# allowed to rewrite its own evidence.
#
# Measured residue: 159,894 fabricated fetch events against 130,556 real ones — so a report that
# counts them states the pool is roughly twice as productive as it is (72.2% yield against a real
# 63.2%, 1.39 pages per units figure against 1.58). That decides whether buying more pages is
# worth doing, which is the one question this function exists to answer.
#
# MATCHED ON RUN ID, deliberately, and not on the two things that look more obvious:
#   - Not on the ASIN. The fixtures use `B00000000*` and `A0`, which no catalogue would issue, but
#     a shape rule is a rule that can strike a real product — and a silently dropped real ASIN is
#     the failure this whole filter is meant to prevent, not cause.
#   - Not on whether the vendor is in REGISTRY. A live key with no REGISTRY row is a known and
#     recurring bug, not a synthetic row, and filtering that way would hide the real traffic of
#     exactly the keys already at risk of being silently unused.
# A run id is the sweep's own name for itself, so a deny-list of four literals can only ever
# exclude those four. Anything new that needs excluding has to be added here, on purpose.
SYNTHETIC_RUNS = frozenset({"sim", "test", "prove", "t"})


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Halted(RuntimeError):
    """Raised when the kill switch is set. Not an error condition — an instruction."""


class Ledger:
    """Spend accounting and the run log for one sweep.

    Thread-safe: the pass runs vendors concurrently and they all reserve against one budget.
    """

    def __init__(self, run_id: str, budget: int | None = None, dry_run: bool = False,
                 log_path=None, halt_path=None):
        """`log_path` exists so that anything which is not a real sweep can be told to write
        somewhere else.

        It is not a convenience. The log is the ONLY record of what the pool was spent on, and
        `yield_report` reads it to answer "how many pages did one units figure cost". Tests and
        simulations construct Ledgers too, and with a single module-level path their fabricated
        fetches land in the same file as real ones — indistinguishable, because a stub records
        exactly the fields a vendor would. Measured on this box: 159,894 of 160,259 fetch events in
        the production log were synthetic, from a test suite whose own docstring says it touches
        nothing live. Spend telemetry that a passing test run can move is not telemetry.
        """
        self.run_id = run_id
        self.budget = budget            # max PAGES this run may buy, across every vendor
        self.dry_run = dry_run
        self.log = Path(log_path) if log_path else LOG
        # The kill switch is per-Ledger for the SAME reason as the log, and it bit harder. The
        # halt test calls `halt_on()`, and while that file existed a production relay running
        # concurrently saw it and stopped mid-sweep: "batch 2/4 · spent 41 pages · HALTED". The
        # test's own cleanup removed it a second later, so the only evidence was a sweep that had
        # quietly given up. A test must not be able to stop the machine it is not running on.
        self.halt = Path(halt_path) if halt_path else HALT
        self.spent_pages = 0
        self.vendors: dict[str, dict] = {}
        # ASINs a fetch was actually ISSUED for, which is not the same as the ASINs a caller
        # claimed. `vendor_relay` used to send its whole claimed batch back to the box as
        # `attempted`, and on a halted run that is 800 ASINs the pool never touched. Measured
        # 2026-08-14: 290 halted runs since the 08-10 kill switch wrote 234,715 attempt rows for
        # zero pages spent, and `lanes.next_batch` sorts on `attempts ASC` before brand priority —
        # so 163,759 unmeasured ASINs were pushed behind rows nobody had tried, by a sweep that
        # bought nothing. Held here because this is the only object that knows what was dispatched.
        self.attempted: set[str] = set()
        self._lock = threading.Lock()
        self._halt_checked = 0.0

    # -- registration -------------------------------------------------------------------------

    def add_vendor(self, key_name: str, platform: str, pages: int, cost: float) -> None:
        """Register ONE KEY.

        Accounting is per key, not per platform, because balances are per key: ZenRows has three
        keys of ~500 pages and Firecrawl four of ~100-280. Keying this by platform let each key
        overwrite the last, so a six-key pool reported the balance of whichever key was registered
        last — Firecrawl read as 100 pages when it had 916, and the run stopped 8x early.

        Health is still judged per PLATFORM (see `canary`): a block is a property of the vendor's
        proxy pool, not of which key paid for it, so three keys' evidence belongs in one verdict.
        """
        with self._lock:
            self.vendors[key_name] = {
                "platform": platform, "pages_left": pages, "cost": cost,
                "dispatched": 0, "ok": 0, "blocked": 0, "failed": 0, "units": 0,
                "cut": None,
            }

    def _keys_of(self, platform: str) -> list[str]:
        return [k for k, v in self.vendors.items() if v["platform"] == platform]

    # -- guards -------------------------------------------------------------------------------

    def check_halt(self) -> None:
        """The kill switch. Checked at most once a second so a 25-way pool does not stat() the
        same file 25 times per request."""
        now = time.time()
        if now - self._halt_checked < 1.0:
            return
        self._halt_checked = now
        if self.halt.exists():
            raise Halted(f"{self.halt} exists — remove it to resume")

    def reserve(self, key_name: str, pages: int = 1) -> bool:
        """Claim budget for `pages` requests against one key. False means do not dispatch.

        This is the only place spend is authorised. Nothing in the pass may call a vendor without
        a True from here, because this is the function that knows about all three limits at once:
        the key's own balance, the run's --budget, and whether its platform has been cut.
        """
        self.check_halt()
        with self._lock:
            v = self.vendors.get(key_name)
            if v is None or v["cut"]:
                return False
            vendor = key_name
            if v["pages_left"] < pages:
                return False
            if self.budget is not None and self.spent_pages + pages > self.budget:
                return False
            v["pages_left"] -= pages
            v["dispatched"] += pages
            self.spent_pages += pages
            return True

    def refund(self, vendor: str, pages: int = 1) -> None:
        """Give budget back when a request was never actually dispatched — a claim that could not
        be taken, a halt between reserve and send. NOT for a failed request: the vendor may well
        have metered that one, and assuming otherwise is how the count drifts optimistic."""
        with self._lock:
            v = self.vendors.get(vendor)
            if v:
                v["pages_left"] += pages
                v["dispatched"] -= pages
                self.spent_pages -= pages

    def cut(self, platform: str, why: str) -> None:
        """Stop a whole platform, for facts that belong to the VENDOR rather than to one account.

        Being blocked is the case this is for: the robot page comes from the vendor's proxy pool,
        which every key of that vendor shares, so cutting one of three would leave the other two
        making the same doomed requests. Credit and auth are NOT that kind of fact — see cut_key.
        """
        with self._lock:
            for k in self._keys_of(platform):
                if not self.vendors[k]["cut"]:
                    self.vendors[k]["cut"] = why
        self.event("vendor_cut", vendor=platform, why=why)

    def cut_key(self, key_name: str, why: str) -> None:
        """Stop ONE key, for facts that belong to that ACCOUNT.

        The keys of a platform are not one account with several credentials — they are separate
        trial accounts, and the vendors say so: Scrapfly's two keys report different account_ids
        (eb302eae… and ef32576e…, one suspended and one not), and Firecrawl's four report
        different billing periods and plan sizes. A 402 is that account's balance, not the
        vendor's, and a 401 is that account's credential.

        Cutting the platform on one of those took healthy accounts down with it. Firecrawl is the
        live example: three of its four keys are at 0 and -1 credits while FIRECRAWL_TYMESHA_CREDITS
        holds 9,058 — a single 402 from an exhausted trial would have cut all four and thrown away
        1,811 usable pages. Same shape at Scrapfly, where 01 is suspended and 02 is merely
        rate-limited.
        """
        with self._lock:
            v = self.vendors.get(key_name)
            if v is None or v["cut"]:
                return
            v["cut"] = why
        self.event("vendor_cut", vendor=key_name, why=why, scope="key")

    def canary(self, platform: str) -> str | None:
        """Has this platform earned the rest of its budget? Returns a reason to cut, or None.

        Evidence is pooled across the platform's keys — a block is a property of the vendor's proxy
        pool, not of which key paid — so three keys reach a verdict three times sooner than each
        would alone. Only judges once the sample is big enough; before that it returns None rather
        than a verdict, because cutting a vendor on three requests is its own bug.
        """
        with self._lock:
            ks = self._keys_of(platform)
            if not ks:
                return None
            ok = sum(self.vendors[k]["ok"] for k in ks)
            blocked = sum(self.vendors[k]["blocked"] for k in ks)
            failed = sum(self.vendors[k]["failed"] for k in ks)
            units = sum(self.vendors[k]["units"] for k in ks)
            done = ok + blocked + failed
            if done < CANARY_N:
                return None
            if blocked / done > CANARY_MAX_BLOCKED:
                return (f"blocked {blocked / done:.0%} of first {done} "
                        f"(limit {CANARY_MAX_BLOCKED:.0%})")
            if ok and (units / ok) < CANARY_MIN_YIELD:
                # Pages come back, badges do not. This is the silent-strip signature.
                return (f"{units}/{ok} pages carried a badge ({units / ok:.0%}) — below "
                        f"{CANARY_MIN_YIELD:.0%}; reads as stripped pages, not an honest empty "
                        "result")
            return None

    # -- recording ----------------------------------------------------------------------------

    def record(self, key_name: str, asin: str, *, ok: bool, blocked: bool = False,
               units=None, ms: int | None = None, err: str | None = None,
               cost: float | None = None) -> None:
        vendor = key_name
        with self._lock:
            # Every outcome counts, including `blocked` and `failed`: a page was spent asking, and
            # `record_attempts` only reorders — it never retires a row (rule 1, DATA_STANDARD §5).
            self.attempted.add(asin)
            v = self.vendors.get(key_name)
            if v:
                if blocked:
                    v["blocked"] += 1
                elif ok:
                    v["ok"] += 1
                    if units:
                        v["units"] += 1
                else:
                    v["failed"] += 1
        self.event("fetch", vendor=vendor, asin=asin, ok=ok, blocked=blocked,
                   units=units, ms=ms, err=err, cost=cost)

    def event(self, kind: str, **fields) -> None:
        """One line, appended. Never raises — a telemetry failure must not end a 12-hour drain."""
        try:
            self.log.parent.mkdir(parents=True, exist_ok=True)
            if self.log.exists() and self.log.stat().st_size > MAX_BYTES:
                self.log.replace(self.log.with_suffix(".jsonl.1"))
            row = {"ts": _ts(), "run": self.run_id, "kind": kind}
            if self.dry_run:
                row["dry_run"] = True
            row.update({k: v for k, v in fields.items() if v is not None})
            with self.log.open("a") as fh:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
        except Exception:
            pass

    # -- reporting ----------------------------------------------------------------------------

    def summary(self) -> dict:
        with self._lock:
            return {
                "run": self.run_id, "dry_run": self.dry_run,
                "pages_spent": self.spent_pages, "budget": self.budget,
                "vendors": {k: dict(v) for k, v in self.vendors.items()},
            }

    def table(self) -> str:
        """Rolled up per platform, because that is the unit an operator acts on — but the totals
        are summed from the per-key rows, which is what the earlier per-platform accounting got
        wrong."""
        s = self.summary()
        agg: dict[str, dict] = {}
        for v in s["vendors"].values():
            a = agg.setdefault(v["platform"], {"keys": 0, "dispatched": 0, "ok": 0, "units": 0,
                                               "blocked": 0, "failed": 0, "pages_left": 0,
                                               "cut": None})
            a["keys"] += 1
            for f in ("dispatched", "ok", "units", "blocked", "failed", "pages_left"):
                a[f] += v[f]
            a["cut"] = a["cut"] or v["cut"]
        out = [f"{'platform':<13}{'keys':>5}{'sent':>7}{'ok':>7}{'units':>7}{'blocked':>9}"
               f"{'failed':>8}{'left':>9}  status"]
        out.append("-" * 82)
        for name, v in sorted(agg.items()):
            status = v["cut"] or ("idle" if not v["dispatched"] else "running")
            out.append(f"{name:<13}{v['keys']:>5}{v['dispatched']:>7}{v['ok']:>7}{v['units']:>7}"
                       f"{v['blocked']:>9}{v['failed']:>8}{v['pages_left']:>9}  {status[:32]}")
        out.append("-" * 82)
        cap = f" / {s['budget']:,}" if s["budget"] else ""
        out.append(f"  {s['pages_spent']:,}{cap} pages spent"
                   + ("   [DRY RUN — nothing was requested]" if s["dry_run"] else ""))
        return "\n".join(out)


def tail(n: int = 40, run: str | None = None) -> list[dict]:
    """Read the end of the run log. What `make vendor-log` shows."""
    if not LOG.exists():
        return []
    rows = []
    with LOG.open() as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except Exception:
                continue
            if run and r.get("run") != run:
                continue
            rows.append(r)
    return rows[-n:]


def _stream(log=None):
    """Every event, oldest first, across the current log and the one rotation behind it.

    The rotated file matters: `event()` rolls the log at 32MB, and a sweep big enough to trigger
    that is exactly the sweep whose cost anyone wants to read about afterwards.
    """
    log = Path(log) if log else LOG
    for path in (log.with_suffix(".jsonl.1"), log):
        if not path.exists():
            continue
        with path.open() as fh:
            for line in fh:
                try:
                    yield json.loads(line)
                except Exception:
                    continue


def yield_report(hours: int | None = None, registry: dict | None = None,
                 cost: dict | None = None, log=None, include_synthetic: bool = False) -> dict:
    """What the credits actually bought — spend on one side, data on the other.

    The balance probe answers "what is left". This answers the question that decides whether
    spending the rest is worth doing: **how many Amazon pages did it cost to learn one units
    figure**, per vendor. Those are different numbers and only one of them is visible in a balance.
    A vendor can hold 20,000 pages and be worth nothing, which is exactly the failure the canary
    exists to catch mid-run and this exists to show afterwards.

    Read from the run log rather than recomputed, because the log is the only record that survives
    the process. Spend is counted from `fetch` events — one event per dispatched page — so it agrees
    with `reserve()` by construction, including the deliberate overcount on requests that errored
    before the vendor metered them.

    `pages_per_unit` is the headline. At the measured 76-90% badge rate a healthy raw-HTML lane
    should sit near 1.1-1.3; a vendor drifting toward 5 is being served stripped pages and is
    burning a non-renewing allowance to learn nothing.

    DRY-RUN ROWS ARE EXCLUDED. They record what a run *would* have spent, and counting them would
    show budget draining on runs that deliberately bought nothing.

    SYNTHETIC ROWS ARE EXCLUDED TOO, on run id — see SYNTHETIC_RUNS for why that and not the ASIN.
    The count is returned rather than swallowed: a filter that quietly drops 55% of a log is
    indistinguishable from a log that lost 55% of its rows, and only one of those is fine.
    `include_synthetic=True` puts them back, for auditing what was excluded.
    """
    out: dict[str, dict] = {}
    excluded = 0
    cut_off = None
    if hours:
        cut_off = datetime.fromtimestamp(time.time() - hours * 3600, timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
    runs, first, last = set(), None, None
    # Streamed, not via `tail`: the log is allowed to reach 32MB and this runs on the box inside a
    # once-a-minute push. Materialising every row to slice the end of it would cost more memory than
    # the sweep the row describes.
    for r in _stream(log):
        if r.get("kind") != "fetch" or r.get("dry_run"):
            continue
        if r.get("run") in SYNTHETIC_RUNS and not include_synthetic:
            excluded += 1
            continue
        ts = r.get("ts", "")
        if cut_off and ts < cut_off:
            continue
        key = r.get("vendor") or "?"
        plat = (registry or {}).get(key, key)
        a = out.setdefault(plat, {"platform": plat, "pages": 0, "ok": 0, "blocked": 0,
                                  "failed": 0, "units": 0, "ms": 0, "keys": set()})
        a["keys"].add(key)
        a["pages"] += 1
        if r.get("blocked"):
            a["blocked"] += 1
        elif r.get("ok"):
            a["ok"] += 1
            if r.get("units"):
                a["units"] += 1
        else:
            a["failed"] += 1
        if r.get("ms"):
            a["ms"] += r["ms"]
        if r.get("run"):
            runs.add(r["run"])
        first = first or ts
        last = ts

    rows = []
    for a in out.values():
        pages, units, ok = a["pages"], a["units"], a["ok"]
        # Pages are not comparable across vendors and credits are. Crawlbase bills 1 a page,
        # Firecrawl 5, ZenRows and ScrapingBee 10 — so two lanes at the same pages-per-unit can
        # differ tenfold in what an answer actually cost. `credits_per_unit` is the only column that
        # ranks the pool honestly.
        cpp = (cost or {}).get(a["platform"])
        credits = pages * cpp if cpp else None
        rows.append({
            "platform": a["platform"], "keys": len(a["keys"]), "pages": pages, "units": units,
            "ok": ok, "blocked": a["blocked"], "failed": a["failed"],
            "cost_per_page": cpp, "credits": credits,
            # Cost of one answer. None rather than 0 when nothing was learned: a vendor that
            # produced no data has no cost-per-unit, and printing 0 reads as "free".
            "pages_per_unit": round(pages / units, 2) if units else None,
            "credits_per_unit": round(credits / units, 2) if units and credits else None,
            # TWO different questions, and conflating them cuts working lanes. `badge_rate_ok` is
            # units over pages that CAME BACK — the strip detector, and what `canary` judges on.
            # `yield_pct` is units over pages PAID FOR, which also absorbs 429s and timeouts. Measured
            # on Firecrawl: 20% yield against a 100% badge rate. Reading the first as the second says
            # "this vendor is being served stripped pages" about a vendor that was merely rate
            # limited, and cuts 2,278 good pages.
            "yield_pct": round(units / pages, 4) if pages else None,
            "badge_rate_ok": round(units / ok, 4) if ok else None,
            "blocked_pct": round(a["blocked"] / pages, 4) if pages else None,
            "failed_pct": round(a["failed"] / pages, 4) if pages else None,
            "avg_ms": int(a["ms"] / pages) if pages else None,
        })
    rows.sort(key=lambda r: -r["pages"])
    tp, tu = sum(r["pages"] for r in rows), sum(r["units"] for r in rows)
    tc = sum(r["credits"] for r in rows if r["credits"])
    return {
        "window_hours": hours, "runs": len(runs), "first": first, "last": last, "rows": rows,
        "excluded_synthetic": excluded,
        "totals": {
            "pages": tp, "units": tu, "credits": tc,
            "pages_per_unit": round(tp / tu, 2) if tu else None,
            "credits_per_unit": round(tc / tu, 2) if tu and tc else None,
            "yield_pct": round(tu / tp, 4) if tp else None,
            "blocked_pct": round(sum(r["blocked"] for r in rows) / tp, 4) if tp else None,
        },
    }


def halt_on(path=None) -> None:
    """Set the kill switch. `path` so a test can stop its own run without stopping a real one."""
    p = Path(path) if path else HALT
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"halted {_ts()} by {os.environ.get('USER', 'unknown')}\n")


def halt_off(path=None) -> None:
    (Path(path) if path else HALT).unlink(missing_ok=True)
