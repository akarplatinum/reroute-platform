"""A rate that holds ACROSS processes, for the SP-API grants.

WHY THIS IS NOT `keepa_bucket`. That one is a mutex: Keepa refills one shared token pool, so two
consumers do not split it, they starve each other, and the right answer is to let exactly one run.
SP-API is the opposite. The grant is a *rate* (`searchCatalogItems` 2 req/s, burst 2), several
processes are entitled to use it concurrently, and the only requirement is that their COMBINED rate
stays inside it. Refusing the second caller would idle a lane for no reason.

WHAT WENT WRONG WITHOUT IT. `SpApi._pace` slept against `self._last_call`, an attribute of one
instance in one process. Measured on the box 2026-08-19, two units were live at once:

    brand_discovery.py --all --cap 200 --confirm     (discovery.service)
    discovery_loop.py --confirm --loop 1             (discovery-loop.service)

Each paced itself correctly at CATALOG_INTERVAL = 0.65s, so each believed it was doing 1.54 req/s
inside a 2 req/s grant. Together they did ~3.1 req/s, and Amazon answered

    SpApiError: 429 rate limited on searchCatalogItems

on the brands that page hardest — Thomas Nelson returned 1 ASIN, HarperCollins 2, Simon & Schuster
5, against catalogues of 58,384, 56,920 and 52,532. The lane looked like it was working, because
brands that need one page were unaffected; only the big ones quietly came back nearly empty.

THE LOCK IS HELD ACROSS THE SLEEP, ON PURPOSE. That is the whole mechanism: serialising the wait is
what turns N independent pacers into one global rate. It is emphatically NOT held across the HTTP
call — that would make the lane strictly serial and throw away the concurrency the grant allows.
Worst case a caller blocks for `interval` seconds, which is 0.65s here.

ONE BUCKET PER GRANT, because Amazon meters them separately. `searchCatalogItems` at 2 req/s and
`getItemOffersBatch` at 0.1 req/s are different allowances, and pacing them against one clock would
throttle the fast one to the slow one's rate.

    from core.spapi_bucket import pace
    pace("catalog", 0.65)          # returns once it is this caller's turn

Degrades to a plain in-process sleep if the lock file cannot be opened — a read-only checkout or a
missing data/ directory must slow the lane down, never stop it.
"""
from __future__ import annotations

import fcntl
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Beside the database, for the same reason keepa_bucket gives: a /tmp path invites two checkouts on
# one box to believe they hold different buckets, and survives a tmpfs clean mid-run.
BUCKET_DIR = ROOT / "data"

# Set SPAPI_BUCKET=0 to fall back to per-process pacing. Exists so a one-off script on a laptop,
# where no other consumer can possibly be running, does not pay for a lock it does not need.
ENABLED = os.environ.get("SPAPI_BUCKET", "1") not in ("0", "false", "no")

_LAST: dict[str, float] = {}          # in-process fallback, keyed the same way


def _lockfile(name: str) -> Path:
    return BUCKET_DIR / f".spapi-{name}.rate"


def pace(name: str, interval: float) -> float:
    """Block until this caller may issue a request on the `name` grant. Returns seconds waited.

    The file holds one float: the monotonic-independent wall time of the last issued call. Wall
    time rather than `time.monotonic()` because the whole point is to compare across processes,
    and monotonic clocks are not comparable between them.
    """
    if interval <= 0:
        return 0.0
    if not ENABLED:
        return _pace_local(name, interval)
    path = _lockfile(name)
    try:
        BUCKET_DIR.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    except OSError:
        # No lock available is a reason to be slower on our own, not a reason to stop.
        return _pace_local(name, interval)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            raw = os.pread(fd, 64, 0).decode("ascii", "replace").strip()
            last = float(raw) if raw else 0.0
        except (ValueError, OSError):
            last = 0.0
        now = time.time()
        # A last-call stamp in the future means the clock moved backwards or the file was
        # corrupted. Waiting on it could hang the lane for hours, so treat it as no information.
        if last > now:
            last = 0.0
        waited = 0.0
        wait = interval - (now - last)
        if wait > 0:
            time.sleep(wait)
            waited = wait
        os.pwrite(fd, f"{time.time():.6f}\n".encode("ascii"), 0)
        os.ftruncate(fd, len(f"{time.time():.6f}\n"))
        return waited
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _pace_local(name: str, interval: float) -> float:
    wait = interval - (time.time() - _LAST.get(name, 0.0))
    if wait > 0:
        time.sleep(wait)
        _LAST[name] = time.time()
        return wait
    _LAST[name] = time.time()
    return 0.0
