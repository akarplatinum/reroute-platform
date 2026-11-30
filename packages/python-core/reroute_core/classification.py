"""Seller / listing / brand classification (§6). Pure functions over normalized inputs.

Compliance (§0): seller findings are framed on **authorization** and **material difference** only.
Nothing here asserts counterfeit, and nothing here touches reviews.

Open items the strategy PDF (missing — card G1) must pin down; defaults are explicit constants:
  - the wind-down window used by falling-off detection (default 60 days)
  - the inventory surge multiple that signals supplier leakage (default 2.5x the trailing mean)
  - the exact ICP revenue bands (we use the $75K–$1M/mo band the build prompt states)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from statistics import mean

from core.buybox import BuyBoxResult, Fulfillment, Offer

# --- tunables the strategy doc should confirm -------------------------------
WIND_DOWN_DAYS = 60
SURGE_MULTIPLE = 2.5
ICP_MIN_MONTHLY_CENTS = 75_000_00
ICP_MAX_MONTHLY_CENTS = 1_000_000_00


class SellerType(str, Enum):
    BRAND_OWN = "brand_own"          # the brand's own seller account
    AMAZON_1P = "amazon_1p"          # Amazon retail
    AUTHORIZED = "authorized"        # on the brand's reseller list
    UNAUTHORIZED = "unauthorized"    # not on the list — the recovery target


class ListingType(str, Enum):
    PRIMARY = "primary"
    DUPLICATE = "duplicate"
    BUNDLE = "bundle"


class ClaimStatus(str, Enum):
    NONE = "none"
    DRAFTED = "drafted"
    FILED = "filed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


@dataclass
class SellerFacts:
    seller_id: str
    name: str | None = None
    offers: list[Offer] = field(default_factory=list)
    stock_history: list[int] = field(default_factory=list)   # oldest -> newest, per snapshot
    sales_history: list[int] = field(default_factory=list)   # monthly units, oldest -> newest
    days_since_wind_down_start: int | None = None
    claim_status: ClaimStatus = ClaimStatus.NONE


def classify_seller(facts: SellerFacts, result: BuyBoxResult, *,
                    authorized_ids=(), brand_own_ids=(), amazon_ids=("ATVPDKIKX0DER",)) -> dict:
    """Authorization, dominance, fulfilment, inventory signals, wind-down, claim status."""
    sid = facts.seller_id
    if sid in set(brand_own_ids):
        stype = SellerType.BRAND_OWN
    elif sid in set(amazon_ids):
        stype = SellerType.AMAZON_1P
    elif sid in set(authorized_ids):
        stype = SellerType.AUTHORIZED
    else:
        stype = SellerType.UNAUTHORIZED

    fulfilment = None
    stock = None
    if facts.offers:
        fulfilment = facts.offers[0].fulfillment
        stocks = [o.stock for o in facts.offers if o.stock is not None]
        stock = sum(stocks) if stocks else None

    return {
        "seller_id": sid,
        "name": facts.name,
        "type": stype.value,
        "authorized": stype in (SellerType.BRAND_OWN, SellerType.AUTHORIZED, SellerType.AMAZON_1P),
        "dominant": sid in result.dominant,
        "share": round(result.shares.get(sid, 0.0), 4),
        "fulfillment": fulfilment.value if isinstance(fulfilment, Fulfillment) else None,
        "inventory": stock,
        "inventory_surge": detect_inventory_surge(facts.stock_history),
        "falling_off": detect_falling_off(facts.sales_history, facts.days_since_wind_down_start),
        "claim_status": facts.claim_status.value,
    }


def detect_inventory_surge(stock_history: list[int]) -> dict:
    """A sudden restock well above trailing norm reads as supplier leakage — worth a case, not a
    counterfeit assertion. Needs >= 4 snapshots to have a trailing mean worth comparing against."""
    series = [s for s in stock_history if s is not None]
    if len(series) < 4:
        return {"surge": False, "reason": "insufficient snapshots"}
    trailing, latest = series[:-1], series[-1]
    base = mean(trailing)
    if base <= 0:
        return {"surge": latest > 0, "reason": "restock from zero", "multiple": None}
    multiple = latest / base
    return {"surge": multiple >= SURGE_MULTIPLE, "multiple": round(multiple, 2),
            "reason": f"latest {latest} vs trailing mean {base:.1f}"}


def detect_falling_off(sales_history: list[int], days_since_wind_down_start: int | None) -> dict:
    """A reseller winding down should show declining units past the agreed wind-down date.
    Sticking flat or rising past it is the signal that they are still being supplied."""
    series = [s for s in sales_history if s is not None]
    if days_since_wind_down_start is None:
        return {"status": "not_winding_down"}
    if len(series) < 3:
        return {"status": "insufficient history", "days_since_wind_down_start": days_since_wind_down_start}
    first_half = mean(series[: len(series) // 2])
    second_half = mean(series[len(series) // 2:])
    declining = second_half < first_half * 0.75
    overdue = days_since_wind_down_start > WIND_DOWN_DAYS
    return {
        "status": "declining" if declining else ("overdue_still_selling" if overdue else "flat"),
        "trend": round((second_half - first_half) / first_half, 3) if first_half else None,
        "days_since_wind_down_start": days_since_wind_down_start,
        "escalate": overdue and not declining,
    }


# --------------------------------------------------------------------------- listings

def classify_listing(listing: dict, siblings: list[dict]) -> dict:
    """primary / duplicate / bundle + seller distribution and competitive share.

    `listing` and `siblings` carry: asin, title, sku (optional), monthly_units, rank, seller_count.
    Duplicate rule (§3): same SKU, lower rank/volume -> duplicate_of the stronger listing, with a
    keep_anyway flag when the duplicate still carries real volume.
    """
    ltype = ListingType.BUNDLE if is_bundle(listing.get("title", "")) else ListingType.PRIMARY
    duplicate_of = None
    keep_anyway = False

    if ltype is not ListingType.BUNDLE:
        same_sku = [s for s in siblings
                    if s.get("asin") != listing.get("asin")
                    and listing.get("sku") and s.get("sku") == listing.get("sku")]
        stronger = [s for s in same_sku
                    if (s.get("monthly_units") or 0) > (listing.get("monthly_units") or 0)]
        if stronger:
            best = max(stronger, key=lambda s: s.get("monthly_units") or 0)
            ltype = ListingType.DUPLICATE
            duplicate_of = best.get("asin")
            own = listing.get("monthly_units") or 0
            keep_anyway = own >= 0.25 * (best.get("monthly_units") or 1)

    return {
        "asin": listing.get("asin"),
        "type": ltype.value,
        "duplicate_of": duplicate_of,
        "keep_anyway": keep_anyway,
        "seller_count": listing.get("seller_count"),
        "competitive_share": listing.get("competitive_share"),
    }


BUNDLE_MARKERS = ("kit", "bundle", "set of", "pack of", "3-pack", "2-pack", "combo",
                  "system", "duo", "trio", "value pack", "gift set")


def is_bundle(title: str) -> bool:
    """Title heuristic (image heuristics come later, card 6). Deliberately conservative — a false
    bundle flag would drop a real competing listing out of the category math."""
    t = (title or "").lower()
    return any(m in t for m in BUNDLE_MARKERS)


# --------------------------------------------------------------------------- brand lead scoring

def infer_awareness(*, seller_count: int, brand_sells_itself: bool, amazon_1p_present: bool,
                    unauthorized_count: int) -> str:
    """Awareness inferred from seller patterns (§6):
      1–2 sellers                                   -> high competence
      1P + reseller surplus                         -> average
      sells to Amazon + 3P without selling itself   -> some
      many 3P, no brand presence                    -> low
    """
    if brand_sells_itself and seller_count <= 2:
        return "high"
    if amazon_1p_present and unauthorized_count >= 1 and brand_sells_itself:
        return "average"
    if amazon_1p_present and not brand_sells_itself:
        return "some"
    if unauthorized_count >= 3 and not brand_sells_itself:
        return "low"
    return "some"


def score_brand(*, monthly_revenue_cents: int, awareness: str) -> dict:
    """Tier L1–L3 / I1–I3 (ICP, $75K–$1M/mo) / E1–E3, plus the play that follows.

    ICP x low/some awareness = best deals. High capacity (high awareness) -> monitoring pitch.
    Sub-$75K with low awareness -> avoid.
    """
    if monthly_revenue_cents < ICP_MIN_MONTHLY_CENTS:
        band, letter = "below_icp", "L"
    elif monthly_revenue_cents <= ICP_MAX_MONTHLY_CENTS:
        band, letter = "icp", "I"
    else:
        band, letter = "enterprise", "E"

    rank = {"low": 1, "some": 2, "average": 3, "high": 3}.get(awareness, 2)
    tier = f"{letter}{rank}"

    if band == "icp" and awareness in ("low", "some"):
        play, priority = "best_deal", 1
    elif awareness == "high":
        play, priority = "monitoring_pitch", 3
    elif band == "below_icp" and awareness == "low":
        play, priority = "avoid", 5
    elif band == "enterprise":
        play, priority = "enterprise_motion", 2
    else:
        play, priority = "nurture", 4

    return {"tier": tier, "band": band, "awareness": awareness, "play": play, "priority": priority,
            "monthly_revenue_cents": monthly_revenue_cents}


def rank_leads(brands: list[dict]) -> list[dict]:
    """brands: [{brand, monthly_revenue_cents, seller_count, brand_sells_itself,
                 amazon_1p_present, unauthorized_count}] -> ranked lead list."""
    out = []
    for b in brands:
        awareness = infer_awareness(
            seller_count=b.get("seller_count", 0),
            brand_sells_itself=b.get("brand_sells_itself", False),
            amazon_1p_present=b.get("amazon_1p_present", False),
            unauthorized_count=b.get("unauthorized_count", 0),
        )
        score = score_brand(monthly_revenue_cents=b.get("monthly_revenue_cents", 0), awareness=awareness)
        out.append({**b, **score})
    out.sort(key=lambda r: (r["priority"], -r["monthly_revenue_cents"]))
    return out
