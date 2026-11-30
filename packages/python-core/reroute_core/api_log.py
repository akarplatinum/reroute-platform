"""Every call to Amazon and Keepa, recorded where it can be watched.

The question this answers is "is it being filled out" — not how many rows exist, but whether the
machine is turning right now, what it is asking for, and what is coming back. Row counts cannot
answer that: a pass that makes a request every ten seconds and gets an empty answer every time
looks, from the row count, exactly like a pass that is not running.

WHY A FILE AND NOT A TABLE
--------------------------
`data/reroute.db` already has two writers contending on one WAL lock, and the first night they ran
together an open transaction held for five minutes killed the offers pass outright. A telemetry
writer firing on EVERY API call would be the third and busiest of them, blocking the passes it
exists to observe. An append to a line-delimited file takes no lock, cannot deadlock, and is
readable by tail while it is being written.

Appends are single `write()` calls of one line. POSIX guarantees writes under PIPE_BUF (4096) to a
file opened O_APPEND are atomic, so concurrent passes interleave lines rather than corrupting them,
and every record here is far under that.

    from core.api_log import record
    record("spapi", "getItemOffersBatch", status=200, ms=412, items=18)
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "reports" / "live" / "api_calls.jsonl"

# One line is ~130 bytes. At the harvest's combined rate — an offers batch every 10s and a Keepa
# batch every few minutes — a day is roughly 1.2 MB, so a 16 MB cap holds about a fortnight and
# the rotation is somewhere between rare and never. The cap exists so an unattended box cannot
# fill its disk with telemetry, which would take out the harvest it is watching.
MAX_BYTES = 16 * 1024 * 1024

# Set REROUTE_API_LOG=0 to silence it. Recording must never be the reason a pass fails, so this is
# belt as well as the braces of the try/except below.
ENABLED = os.environ.get("REROUTE_API_LOG", "1") != "0"


def record(api: str, operation: str, *, status: int | None = None, ms: int | None = None,
           items: int | None = None, tokens: int | None = None, error: str | None = None,
           **extra) -> None:
    """Append one call. Never raises.

    A telemetry failure that breaks a 30-hour harvest would be an absurd trade, so every error
    path here is swallowed — including the disk being full, which is exactly when someone would
    most want the harvest to keep going.
    """
    if not ENABLED:
        return
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        if LOG.exists() and LOG.stat().st_size > MAX_BYTES:
            LOG.replace(LOG.with_suffix(".jsonl.1"))
        row = {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "api": api, "op": operation}
        if status is not None:
            row["status"] = status
        if ms is not None:
            row["ms"] = ms
        if items is not None:
            row["items"] = items
        if tokens is not None:
            row["tokens"] = tokens
        if error:
            row["error"] = str(error)[:200]
        row.update(extra)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
    except Exception:
        pass


class timer:
    """Context manager that records duration and outcome.

        with timer("spapi", "searchCatalogItems") as t:
            r = call()
            t.items = len(r["asins"])

    An exception inside the block is recorded as a failure and re-raised — the caller's error
    handling is not this module's business, but a failed call is exactly what the graph must show.
    """

    def __init__(self, api: str, operation: str, **extra):
        self.api, self.operation, self.extra = api, operation, extra
        self.items: int | None = None
        self.status: int | None = None
        self.tokens: int | None = None

    def __enter__(self):
        self._t0 = time.time()
        return self

    def __exit__(self, exc_type, exc, tb):
        ms = int((time.time() - self._t0) * 1000)
        record(self.api, self.operation, status=self.status, ms=ms, items=self.items,
               tokens=self.tokens, error=None if exc is None else f"{exc_type.__name__}: {exc}",
               **self.extra)
        return False


def read_recent(minutes: int = 60, path: Path | None = None) -> list[dict]:
    """The last `minutes` of calls, oldest first.

    Reads the tail rather than the file: this is called every couple of minutes by the publisher,
    and parsing a fortnight of history each time to show one hour would be the sort of quiet waste
    that only shows up as a slow box.
    """
    p = path or LOG
    if not p.exists():
        return []
    try:
        size = p.stat().st_size
        window = min(size, 2 * 1024 * 1024)
        with p.open("rb") as f:
            f.seek(size - window)
            chunk = f.read().decode("utf-8", "replace")
        if window < size:
            chunk = chunk.split("\n", 1)[-1]        # drop the partial first line
        cutoff = time.time() - minutes * 60
        out = []
        for line in chunk.splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                stamp = datetime.strptime(row["ts"], "%Y-%m-%dT%H:%M:%SZ").replace(
                    tzinfo=timezone.utc).timestamp()
            except Exception:
                continue
            if stamp >= cutoff:
                out.append(row)
        return out
    except Exception:
        return []
