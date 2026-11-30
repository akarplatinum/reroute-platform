"""DogStatsD emission over UDP. Stdlib only, never raises, never blocks.

WHY THIS EXISTS, AND WHAT IT MUST NOT BECOME.
The Datadog agent has been running on the box for some time with DogStatsD listening on udp/8125 and
a valid API key, and no line of application code has ever sent it anything. Verified 2026-08-26:
50 packets sent, 50 received, delta exactly 50. The pipe was never the problem.

EMIT MOVEMENT, NEVER STATE. This is the rule the whole module exists to enforce, and it comes from
this estate's signature failure: a thing reporting healthy while doing nothing.

    harvest.service reported `active` through 13,713 invalid_client calls
    a naming lane read "running at 22 tok/min" while naming 9 sellers
    a census read "idle" four hours after it had crashed
    a brand sweep swept 26 of 500 pages and exited 0

A gauge called `lane.up` would have reported green through every one of those. So the primary signal
is `moved` -- rows written, brands finished, ASINs valued -- and the monitors alert on ABSENCE OF
MOVEMENT rather than on a status field. A lane may only be called healthy by something it did.

COUNTS ARE FOR RATE, GAUGES ARE FOR TRUTH. UDP is lossy and the agent restarts. A bench that
happened before a monitor existed is invisible in a counter forever, so any state worth alerting on
is ALSO re-stated periodically as a gauge. Same lesson as analysis/health.py: a job with no row is
not healthy, it is unmonitored.

CARDINALITY IS THE ONLY REAL COST. Tag by lane, vendor, outcome, endpoint. Never by asin, brand or
seller id -- a per-ASIN tag would mint millions of custom metric series and is the one way to spend
a large Datadog credit on nothing.

FAILURE IS SWALLOWED BUT COUNTED. An exception here must never take a harvest lane down, so every
send is wrapped. But a silently dropped telemetry write is indistinguishable from a healthy quiet
lane, which is the exact failure shape this module is meant to break -- so drops are counted and
`drained()` reports them.
"""
from __future__ import annotations

import os
import socket
import time
from typing import Sequence

HOST = os.environ.get("DD_AGENT_HOST", "127.0.0.1")
PORT = int(os.environ.get("DD_DOGSTATSD_PORT", "8125"))
# Off by default nowhere: the laptop sets REROUTE_METRICS=0 so the same code runs both places
# without a second import path. Same precedent as SPAPI_BUCKET=0 in core/spapi_bucket.py.
ENABLED = os.environ.get("REROUTE_METRICS", "1").lower() not in ("0", "false", "no", "off")
PREFIX = "reroute."

_sock: socket.socket | None = None
_dropped = 0
_sent = 0


def _emit(line: str) -> None:
    global _sock, _dropped, _sent
    if not ENABLED:
        return
    try:
        if _sock is None:
            _sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            _sock.setblocking(False)
        _sock.sendto(line.encode("utf-8"), (HOST, PORT))
        _sent += 1
    except Exception:                                              # noqa: BLE001
        # Deliberately broad. A metric must never be able to end a harvest run. Counted, not hidden.
        _dropped += 1
        _sock = None                                               # force a rebuild next time


def _safe(fn):
    """A metric call must never raise, and FORMATTING is where it would.

    `_emit` already guards the socket, but every entry point builds its line first, so a bad
    argument -- a None where a count was expected, a string where a duration was -- raised before
    the guard was ever reached. Instrumentation that can end a harvest run is worse than no
    instrumentation, so the guard belongs at the boundary, not around the send.
    """
    import functools

    @functools.wraps(fn)
    def guarded(*a, **kw):
        global _dropped
        try:
            return fn(*a, **kw)
        except Exception:                                          # noqa: BLE001
            _dropped += 1                                          # counted, never hidden
    return guarded


def _fmt(name: str, value: str, kind: str, tags: Sequence[str]) -> str:
    t = ",".join(tags)
    return f"{PREFIX}{name}:{value}|{kind}" + (f"|#{t}" if t else "")


@_safe
def count(name: str, n: int = 1, *, tags: Sequence[str] = ()) -> None:
    """Something happened n times. The primary signal: use it for work DONE, not for status."""
    _emit(_fmt(name, str(int(n)), "c", tags))


@_safe
def gauge(name: str, value: float, *, tags: Sequence[str] = ()) -> None:
    """A level, re-stated. Use for anything a monitor must be able to threshold on after the fact."""
    _emit(_fmt(name, f"{float(value):g}", "g", tags))


@_safe
def timing(name: str, ms: float, *, tags: Sequence[str] = ()) -> None:
    """Milliseconds. Sent as a histogram so p50/p90 come for free."""
    _emit(_fmt(name, f"{float(ms):g}", "h", tags))


@_safe
def event(title: str, text: str, *, alert: str = "warning", tags: Sequence[str] = ()) -> None:
    """A point on the Datadog timeline, so the REASON sits next to the graph.

    Used for bench, halt and exclusive-loss: the three transitions where "why" matters more than
    "how many", and where a number on a chart tells you nothing actionable on its own.
    """
    title, text = title.replace("\n", " "), text.replace("\n", "\\n")
    t = ",".join(tags)
    line = f"_e{{{len(title)},{len(text)}}}:{title}|{text}|t:{alert}" + (f"|#{t}" if t else "")
    _emit(line)


@_safe
def service_check(name: str, status: int, *, message: str = "", tags: Sequence[str] = ()) -> None:
    """0 ok, 1 warn, 2 critical, 3 unknown. Mirrors the states analysis/quality.py already emits."""
    t = ",".join(tags)
    line = f"_sc|{PREFIX}{name}|{int(status)}" + (f"|#{t}" if t else "")
    if message:
        line += f"|m:{message}"
    _emit(line)


class Timer:
    """`with metrics.Timer('lane.latency_ms', tags=[...]):` -- emits on exit, including on error."""

    def __init__(self, name: str, *, tags: Sequence[str] = ()):
        self.name, self.tags, self.t0 = name, tags, 0.0

    def __enter__(self) -> "Timer":
        self.t0 = time.time()
        return self

    def __exit__(self, *exc) -> None:
        timing(self.name, (time.time() - self.t0) * 1000.0, tags=self.tags)


def stats() -> dict:
    """Sent and dropped, so a caller can report its own telemetry health."""
    return {"sent": _sent, "dropped": _dropped, "enabled": ENABLED, "host": HOST, "port": PORT}


def drained() -> int:
    return _dropped


if __name__ == "__main__":
    import json
    count("metrics.selftest", 1, tags=["src:cli"])
    gauge("metrics.selftest_gauge", 1)
    timing("metrics.selftest_ms", 12.5)
    service_check("metrics.selftest", 0, message="cli selftest")
    print(json.dumps(stats(), indent=2))
