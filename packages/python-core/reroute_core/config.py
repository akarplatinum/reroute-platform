"""Runtime configuration — every tunable comes from the environment, nothing is hardcoded.

The harvest previously had its batch size, token floor and refill assumption baked into three
different modules, so changing the Keepa plan meant editing code. These are the knobs; defaults
match the plan in use today (20 tokens/min, 100-ASIN product batches).

    KEEPA_API_KEY            required — read by integrations.keepa.client (never logged)
    KEEPA_RATE_PER_MIN       token refill rate for pacing maths            (default 20)
    KEEPA_BATCH_SIZE         ASINs per product request, max 100            (default 100)
    KEEPA_TOKEN_FLOOR        never spend below this balance                (default 40)
    KEEPA_FRESHNESS_HOURS    an ASIN pulled within this window is served
                             from keepa_cache and costs no tokens          (default 168 = 7d)
    KEEPA_STATS_DAYS         stats= window for the economics pass          (default 90)
    KEEPA_TOKEN_BUDGET       cumulative hard ceiling, 0 = unlimited        (default 0)
    KEEPA_ALLOW_OFFERS       set to 1 to permit the 6-token offers path.
                             Absent/0, any attempt to request offers raises. (default 0)
    REFERRAL_FEE_RATE        Amazon referral fee as a fraction of revenue,
                             used for the margin estimate                    (default 0.15)
    WHOLESALE_RATE           wholesale/COGS share taken OUT OF the margin,
                             typically 0.15-0.20                             (default 0.175)
"""
from __future__ import annotations

import os


def _int(name: str, default: int) -> int:
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        raise ValueError(f"{name} must be an integer, got {raw!r}")


def rate_per_min() -> int:
    return max(1, _int("KEEPA_RATE_PER_MIN", 20))


def batch_size() -> int:
    """Keepa caps a product request at 100 ASINs; anything larger is a client-side error."""
    return max(1, min(100, _int("KEEPA_BATCH_SIZE", 100)))


def token_floor() -> int:
    return max(0, _int("KEEPA_TOKEN_FLOOR", 40))


def busy_timeout_ms() -> int:
    """How long a writer waits for the database instead of failing.

    SQLite's default is 5 seconds, and `store.connect()` used to leave it there. On the harvest box
    that is not enough: `harvest-backup.timer` and `explorer-refresh.timer` fire on their own
    schedules, independently of the harvest, and either can hold the file across a commit. On
    2026-07-29 the seller-naming job lost a paid batch to `database is locked` ten seconds after a
    backup started. `explorer/refresh.py` had already set 120s locally for exactly this reason;
    this makes it the default for every connection instead of one module's private fix.

    Waiting is nearly always right here — the alternative is losing work that cost Keepa tokens.
    """
    return max(0, _int("SQLITE_BUSY_TIMEOUT_MS", 120_000))


def freshness_hours() -> int:
    return max(0, _int("KEEPA_FRESHNESS_HOURS", 168))


def stats_days() -> int:
    return max(1, _int("KEEPA_STATS_DAYS", 90))


def offers_allowed() -> bool:
    """The 6-token path is opt-in. Default off so no crawl path can quietly re-enable it."""
    return (os.environ.get("KEEPA_ALLOW_OFFERS") or "").strip() in {"1", "true", "yes", "on"}


def referral_fee_rate() -> float:
    """Amazon's referral fee as a fraction of revenue.

    15% is the standard rate across most categories and is the convention already baked into
    `all_summary.csv` — its `referral_fee_est` column is exactly `monthly_revenue * 0.15` on
    every row checked. Categories differ (books 15%, electronics 8%, jewellery 20%), so this is
    a rate knob, not a constant: override per run when a brand's category is known.
    """
    raw = (os.environ.get("REFERRAL_FEE_RATE") or "").strip()
    if not raw:
        return 0.15
    try:
        v = float(raw)
    except ValueError:
        raise ValueError(f"REFERRAL_FEE_RATE must be a number, got {raw!r}")
    if not 0 < v < 1:
        raise ValueError(f"REFERRAL_FEE_RATE must be between 0 and 1, got {v}")
    return v


def wholesale_rate() -> float:
    """Wholesale/COGS share taken out of the margin, NOT out of revenue.

        est_margin_net = est_margin * (1 - wholesale_rate)

    Typically 0.15-0.20; 0.175 is the midpoint. This is deliberately applied to the margin
    rather than to revenue — a 17.5%-of-revenue cost would exceed the 15% referral margin
    entirely and drive every brand negative.
    """
    raw = (os.environ.get("WHOLESALE_RATE") or "").strip()
    if not raw:
        return 0.175
    try:
        v = float(raw)
    except ValueError:
        raise ValueError(f"WHOLESALE_RATE must be a number, got {raw!r}")
    if not 0 <= v < 1:
        raise ValueError(f"WHOLESALE_RATE must be between 0 and 1, got {v}")
    return v


def summary() -> dict:
    """For the run summary line — no secrets, only the knobs."""
    return {
        "rate_per_min": rate_per_min(),
        "batch_size": batch_size(),
        "token_floor": token_floor(),
        "freshness_hours": freshness_hours(),
        "stats_days": stats_days(),
        "offers_allowed": offers_allowed(),
        "referral_fee_rate": referral_fee_rate(),
        "wholesale_rate": wholesale_rate(),
    }
