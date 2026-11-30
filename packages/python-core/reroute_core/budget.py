"""Token budget — a hard ceiling on Keepa spend, tracked across restarts.

The harvest self-throttles (it can't spend faster than the 20/min refill), but "slow" is not "bounded":
left alone it will spend up to ~1M tokens over ~35 days. A budget makes the spend a deliberate number.
Set `KEEPA_TOKEN_BUDGET` (total tokens this deployment may ever spend) and the harvest stops cleanly
when it's reached — mid-run, resumable, nothing wasted.

Cumulative spend lives in `runs_meta.tokens_spent_total`, so it survives crashes, reboots, and the
chunked sweep loop. The status API reads the same number, so what you see is what's been spent.

    export KEEPA_TOKEN_BUDGET=200000     # spend at most 200k tokens, ever, then stop
    (unset / 0 = unlimited — the pass still rate-limits, it just won't self-terminate)
"""
from __future__ import annotations

import os

from integrations.keepa import store


class Budget:
    """A cumulative token ceiling backed by runs_meta. Cheap; no Keepa calls."""

    META_KEY = "tokens_spent_total"

    def __init__(self, db, cap: int | None = None):
        self.db = db
        if cap is None:
            cap = int(os.environ.get("KEEPA_TOKEN_BUDGET", "0") or 0)
        self.cap = cap or None            # 0 / unset -> None (unlimited)

    def spent(self) -> int:
        return int(store.get_meta(self.db, self.META_KEY, 0) or 0)

    def record(self, delta: int) -> None:
        """Add newly-spent tokens to the running total. `delta` is tokens since the last record()."""
        if delta and delta > 0:
            store.set_meta(self.db, self.META_KEY, self.spent() + int(delta))

    def remaining(self) -> int | None:
        return None if self.cap is None else max(0, self.cap - self.spent())

    def exhausted(self) -> bool:
        return self.cap is not None and self.spent() >= self.cap

    def snapshot(self) -> dict:
        return {"cap": self.cap, "spent": self.spent(), "remaining": self.remaining(),
                "exhausted": self.exhausted()}
