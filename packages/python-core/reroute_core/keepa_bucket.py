"""One writer at a time on the Keepa token bucket — enforced, not requested.

Keepa refills at 20 tokens/min into a single shared bucket. There are several consumers of it
(`reseller_pass` under the harvest, `economics_pass`, `name_sellers`, storefront pulls), and
running two at once does not split the bucket — it starves both. Each sits in its own
`balance N — need M; sleeping Ns` loop, neither makes progress, and eventually one dies while
`harvest-backup.timer` goes on writing fresh, on-schedule snapshots of a database that stopped
changing. That has already happened here: the harvest died mid-run at 1,820/2,000 as competing
economics runs started, and sat dead ~19h unnoticed.

Until now the rule was a convention plus one script that politely stopped the harvest first. A
convention cannot stop a second consumer, and the person most likely to start one is someone who
has not read the convention.

`flock` is the right primitive because the kernel releases it when the process dies, however it
dies. A crashed job leaves no stale lock to clear, which is the failure mode that makes people
disable locking.

    from core.keepa_bucket import hold

    with hold("name_sellers"):
        ...                       # spend tokens here

By default acquisition is non-blocking and a busy bucket is a hard, loud exit naming the holder —
a job that silently queues behind another for two hours looks exactly like a hung job. Pass
`wait=True` only where blocking is genuinely wanted.
"""
from __future__ import annotations

import fcntl
import os
import socket
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Beside the database it protects, not in /tmp: the lock is meaningless across machines, and a
# /tmp path invites two checkouts on one box to think they hold different buckets. Also survives
# a tmpfs clean mid-run, which would otherwise drop the lock under a live job.
LOCKFILE = ROOT / "data" / ".keepa-bucket.lock"


class BucketBusy(RuntimeError):
    """Another Keepa consumer holds the bucket. Includes who, so the message is actionable."""


def _holder(fh) -> str:
    try:
        fh.seek(0)
        return fh.read(400).strip() or "an unidentified process"
    except OSError:
        return "an unidentified process"


@contextmanager
def hold(job: str, *, wait: bool = False, poll_s: float = 5.0, timeout_s: float | None = None):
    """Hold the Keepa bucket for the duration of the block.

    job     a short name recorded in the lockfile, so a blocked caller can say who is holding it.
    wait    retry until free rather than failing immediately.
    """
    LOCKFILE.parent.mkdir(parents=True, exist_ok=True)
    # "a+" so the file is created if absent and never truncated on open — truncating would erase
    # the current holder's identity while it is still running.
    fh = open(LOCKFILE, "a+", encoding="utf-8")
    deadline = None if timeout_s is None else time.monotonic() + timeout_s
    try:
        while True:
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                who = _holder(fh)
                if not wait:
                    raise BucketBusy(
                        f"the Keepa token bucket is held by {who}.\n"
                        f"  Running {job!r} alongside it starves both — the 20 tok/min bucket is "
                        f"one shared resource.\n"
                        f"  Wait for it to finish, or stop it first "
                        f"(e.g. `systemctl --user stop harvest`)."
                    ) from None
                if deadline is not None and time.monotonic() > deadline:
                    raise BucketBusy(f"waited {timeout_s:.0f}s for the Keepa bucket; still held "
                                     f"by {who}") from None
                time.sleep(poll_s)

        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        fh.seek(0)
        fh.truncate()
        fh.write(f"{job} · pid {os.getpid()} · {socket.gethostname()} · since {stamp}\n")
        fh.flush()
        try:
            yield
        finally:
            # Leave the record of who held it last rather than blanking the file. The lock itself
            # is released by closing the handle; the text is only ever diagnostic.
            fh.seek(0)
            fh.truncate()
            fh.write(f"(free) last held by {job} · pid {os.getpid()} · until "
                     f"{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}\n")
            fh.flush()
    finally:
        fh.close()


def main() -> int:
    """Who holds it right now, for a human at a terminal.

    cd ~/reroute-keepa && python3 -m core.keepa_bucket      # or: make bucket

    The `cd` is not optional. `-m` resolves the package from the current directory, so
    running this from $HOME fails with ModuleNotFoundError rather than reporting the
    lock state — which reads like the lock is broken when it is fine.
    """
    if not LOCKFILE.exists():
        print("Keepa bucket: never held (no lockfile yet)")
        return 0
    with open(LOCKFILE, "r+", encoding="utf-8") as fh:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            print(f"Keepa bucket: FREE — {_holder(fh)}")
            return 0
        except BlockingIOError:
            print(f"Keepa bucket: HELD by {_holder(fh)}")
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
