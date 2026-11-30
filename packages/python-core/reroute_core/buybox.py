"""Buy-box math (§6) — implemented once, unit-tested, used by cards 3–6.

Rules, verbatim from the build prompt:
  - Dominant seller = FBA AND lowest price among FBA sellers; +/-2.5% rotation band as basis.
  - Dominant exists -> buy box = 90% of forecast volume; remaining 10% distributed rationally by
    price proximity (a $60 offer on a $20 listing ~ 0).
  - No dominant -> share = volume * 1/(n_competitive_sellers + 1).
  - Volume from Keepa rank/sales history (drops method); revenue = volume * buy-box price;
    profit = 15%; inventory from offer stock + velocity decay; per-SKU seasonality label.

All money is handled in **cents** (Keepa's native unit) to avoid float drift; `price` on an Offer is
cents. Shares are fractions of forecast monthly volume and always sum to <= 1.0.

Two things the strategy PDF (docs/reroute-strategy.pdf, missing — card G1) must confirm; the
defaults below are documented, conservative, and easy to swap:
  1. When several FBA offers sit inside the 2.5% band they *rotate*. We treat the band group as the
     dominant set and split the 90% evenly across it. The alternative reading is "a tie means no
     dominant seller" -> `dominant_policy="strict"` implements that.
  2. The rank -> volume curve per category. Until it lands we use Keepa's sales-rank *drops* as a
     direct unit proxy (the drops method), which is what the prior pull used.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from statistics import mean, pstdev

ROTATION_BAND = 0.025        # +/-2.5%
BUY_BOX_SHARE = 0.90         # dominant seller takes 90% of forecast volume
REMAINDER_SHARE = 0.10
PROFIT_MARGIN = 0.15         # §6: profit = 15%
PRICE_TOLERANCE = 1.0        # an offer priced 100% above the buy box wins ~0 of the remainder


class Fulfillment(str, Enum):
    FBA = "FBA"
    FBM = "FBM"
    AMAZON = "AMAZON"        # Amazon retail (1P)


@dataclass
class Offer:
    seller_id: str
    price: int                       # cents, landed (item + shipping)
    fulfillment: Fulfillment = Fulfillment.FBM
    stock: int | None = None
    is_authorized: bool | None = None
    seller_name: str | None = None

    @property
    def is_fba(self) -> bool:
        # Amazon retail fulfils itself and competes on the same footing as FBA for the buy box.
        return self.fulfillment in (Fulfillment.FBA, Fulfillment.AMAZON)


@dataclass
class BuyBoxResult:
    dominant: list[str]                    # seller_ids holding the buy box (>1 = rotating band)
    shares: dict[str, float]               # seller_id -> fraction of forecast volume
    buy_box_price: int | None              # cents
    method: str                            # "dominant" | "rotating" | "no_dominant"
    band_low: int | None = None
    band_high: int | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def reseller_held_share(self) -> float:
        """Share held by anyone other than the brand's own seller — set by the caller via
        `share_excluding()`; kept here for readability at call sites."""
        return sum(self.shares.values())

    def share_excluding(self, own_seller_ids) -> float:
        own = set(own_seller_ids)
        return sum(s for sid, s in self.shares.items() if sid not in own)


def find_dominant(offers: list[Offer], *, policy: str = "band") -> tuple[list[Offer], int | None]:
    """Return (dominant offers, band lower bound in cents).

    policy="band"   — every FBA offer within +/-2.5% of the lowest FBA price rotates the buy box.
    policy="strict" — a single lowest FBA offer only; any contender inside the band means no dominant.
    """
    fba = [o for o in offers if o.is_fba and o.price > 0]
    if not fba:
        return [], None
    low = min(o.price for o in fba)
    ceiling = round(low * (1 + ROTATION_BAND))
    band = [o for o in fba if o.price <= ceiling]
    if policy == "strict" and len(band) > 1:
        return [], low
    return band, low


def _proximity_weights(offers: list[Offer], buy_box_price: int) -> dict[str, float]:
    """Rational distribution of the non-buy-box remainder by price proximity.

    weight = max(0, 1 - (price/buy_box - 1) / PRICE_TOLERANCE)
    A $60 offer on a $20 buy box -> ratio 3.0 -> weight 0. An offer at the buy-box price -> 1.0.
    """
    raw: dict[str, float] = {}
    for o in offers:
        if o.price <= 0:
            continue
        over = o.price / buy_box_price - 1.0
        raw[o.seller_id] = max(0.0, 1.0 - over / PRICE_TOLERANCE)
    total = sum(raw.values())
    if total <= 0:
        return {}
    return {sid: w / total for sid, w in raw.items()}


def buy_box_shares(offers: list[Offer], *, policy: str = "band") -> BuyBoxResult:
    """Split forecast volume across sellers per §6. Shares are fractions, summing to <= 1.0."""
    offers = [o for o in offers if o.price and o.price > 0]
    if not offers:
        return BuyBoxResult([], {}, None, "no_offers", notes=["no live offers"])

    dominant, low = find_dominant(offers, policy=policy)

    if not dominant:
        # No dominant seller: every competitive seller splits volume as 1/(n+1). The +1 is the
        # brand's own future seat — the share ReRoute recovers by simply showing up.
        n = len(offers)
        share = 1.0 / (n + 1)
        return BuyBoxResult(
            dominant=[], shares={o.seller_id: share for o in offers},
            buy_box_price=min(o.price for o in offers), method="no_dominant",
            notes=[f"{n} competitive sellers, none FBA-dominant; each takes 1/(n+1) = {share:.4f}"],
        )

    buy_box_price = min(o.price for o in dominant)
    dominant_ids = [o.seller_id for o in dominant]
    shares: dict[str, float] = {}

    # 90% to the buy box (split evenly when several offers rotate inside the band).
    per_dominant = BUY_BOX_SHARE / len(dominant)
    for sid in dominant_ids:
        shares[sid] = shares.get(sid, 0.0) + per_dominant

    # 10% to everyone else, weighted by how close their price is to the buy box.
    others = [o for o in offers if o.seller_id not in set(dominant_ids)]
    for sid, w in _proximity_weights(others, buy_box_price).items():
        shares[sid] = shares.get(sid, 0.0) + REMAINDER_SHARE * w

    method = "dominant" if len(dominant) == 1 else "rotating"
    notes = []
    if method == "rotating":
        notes.append(f"{len(dominant)} FBA offers inside the {ROTATION_BAND:.1%} band — buy box rotates")
    return BuyBoxResult(dominant_ids, shares, buy_box_price, method,
                        band_low=low, band_high=round(low * (1 + ROTATION_BAND)) if low else None,
                        notes=notes)


# --------------------------------------------------------------------------- volume & money

def estimate_monthly_volume(*, drops_30: int | None = None, drops_90: int | None = None,
                            monthly_sold: int | None = None) -> tuple[int, str]:
    """Forecast monthly units. Returns (units, source).

    Keepa's `monthlySold` is the most direct signal when present. Otherwise the drops method:
    each sales-rank drop is one (or more) units sold — we count 1 unit per drop, which is the
    conservative floor the prior pull used. drops_90 is averaged to a month when 30d is absent.
    """
    if monthly_sold:
        return int(monthly_sold), "keepa.monthlySold"
    if drops_30 is not None and drops_30 >= 0:
        return int(drops_30), "drops30"
    if drops_90 is not None and drops_90 >= 0:
        return int(round(drops_90 / 3)), "drops90/3"
    return 0, "unknown"


def listing_value(volume: int, buy_box_price_cents: int | None) -> dict:
    """Revenue = volume * buy-box price; profit = 15% (§6)."""
    price = buy_box_price_cents or 0
    revenue = volume * price
    return {
        "units": volume,
        "buy_box_price_cents": price,
        "revenue_cents": revenue,
        "profit_cents": round(revenue * PROFIT_MARGIN),
        "margin": PROFIT_MARGIN,
    }


def seller_value(result: BuyBoxResult, volume: int, *, own_seller_ids=()) -> dict:
    """Per-seller units/revenue for a listing, plus the reseller-held slice ReRoute recovers."""
    price = result.buy_box_price or 0
    per_seller = {sid: {"units": round(volume * share),
                        "revenue_cents": round(volume * share) * price,
                        "share": share}
                  for sid, share in result.shares.items()}
    reseller_share = result.share_excluding(own_seller_ids)
    return {
        "per_seller": per_seller,
        "reseller_held_share": reseller_share,
        "reseller_held_units": round(volume * reseller_share),
        "reseller_held_revenue_cents": round(volume * reseller_share) * price,
    }


def inventory_estimate(offer: Offer, monthly_units: int, share: float,
                       *, velocity_decay: float = 0.9) -> dict:
    """Weeks of cover from the offer's stock and that seller's slice of velocity.

    velocity_decay models a seller's sell-through slowing as they lose the buy box; applied to the
    seller's share of monthly units.
    """
    if offer.stock is None:
        return {"stock": None, "weeks_of_cover": None, "sell_through_per_week": None}
    weekly = (monthly_units * share * velocity_decay) / 4.345
    return {
        "stock": offer.stock,
        "sell_through_per_week": round(weekly, 2),
        "weeks_of_cover": round(offer.stock / weekly, 1) if weekly > 0 else None,
    }


def seasonality_label(monthly_units: list[int], *, threshold: float = 0.35) -> str:
    """Per-SKU seasonality from 12 monthly unit figures (oldest -> newest).

    'seasonal' when the spread around the mean exceeds `threshold`, named by peak month index;
    'steady' otherwise; 'insufficient-history' below 6 months.
    """
    series = [u for u in monthly_units if u is not None]
    if len(series) < 6:
        return "insufficient-history"
    avg = mean(series)
    if avg <= 0:
        return "no-sales"
    cv = pstdev(series) / avg
    if cv < threshold:
        return "steady"
    peak = series.index(max(series))
    return f"seasonal:peak-m{peak + 1}"


# --------------------------------------------------------------------------- interception (1/(N+1))
#
# The one definition every surface imports: brand demo, the Room, the core product dashboard.
# Spec: ~/reroute-kb/SPEC-demos-and-core.md sections 0, 1.2 and 1.3. Do not re-derive it in JS.
#
# Why this is not buy_box_shares() above: that function's no_dominant branch counts EVERY offer in
# n, competitive or not, and treats Amazon as an equal FBA seat. On Hibiclens that understates the
# "sell it now" figure 2.3x ($97.9k/mo against $224.6k/mo). Here N counts only offers that actually
# rotate the buy box, and Amazon among them turns the figure into an upper bound.

# Amazon as a counterparty. Resale is Amazon (merged 2026-08-24, DATA_STANDARD 3.1).
# A2R2RITDJNW1Q6 ("Welcome to Amazon Customer Service") IS Amazon, resolved 2026-09-24: SP-API
# reports Amazon's own retail offer under it on 3,233 of 3,374 listings where ATVPDKIKX0DER looked
# gone, and seller_parent files it as an Amazon subsidiary. The other ~110 Amazon-owned accounts
# (Woot, Zappos ...) are in seller_parent, not here: callers pass seat='amazon_1p' for them, so Amazon
# counts as ONE parent (analysis/brand_channel_state.AMAZON is the resolved set).
AMAZON_IDS = frozenset({"ATVPDKIKX0DER", "A2L77EE7U53NWQ", "A2R2RITDJNW1Q6"})
AMAZON_SEATS = frozenset({"amazon_1p", "amazon_resale"})
# "Might be Amazon" is kept as a kind for a future unresolved id; nothing is in it today.
MAYBE_AMAZON_IDS: frozenset = frozenset()
FAST_FULFILLMENT = frozenset({"FBA", "AMAZON"})
# FULFILMENT OUTRANKS PRICE (Sean, 2026-09-22): it is a gate, price only reweights inside it. An FBM
# offer carrying prime=True (Seller Fulfilled Prime) passes the gate; without the flag FBM stays out.
# Sean's answers, 2026-09-22 (~/reroute-kb/THESIS.md "SEAN'S ANSWERS"). The buy box goes FBA/Prime
# first, lowest price second, so an even 1/(N+1) is the FLOOR for a brand that ships FBA and prices at
# the bottom of the band. How much more it takes is NOT measured yet: an offer at the top of the
# band is assumed to rotate in at this fraction of the weight of one at the bottom, linearly between.
# ponytail: linear price weight is an assumption; replace with observed rotation (offer_snapshot, W17).
PRICE_WEIGHT_AT_BAND_TOP = 0.5
# Amazon holds most of the buy box and keeps it unless a third party undercuts it by ~10-15%. Below
# the low end the brand's weighted share is modelled as zero while Amazon still sells the listing.
AMAZON_UNDERCUT = (0.10, 0.15)
# Demos lead with the 20% rate; 22.5% and 25% are the sensitivity range (Sean, 2026-09-22).
MARGIN_LEAD = "low"
# Removal order along the ramp: independents first, agencies next, Amazon last (spec 1.3 / 4.1).
_RAMP_ORDER = {"independent": 0, "unknown": 0, "agency": 1, "maybe_amazon": 2, "amazon": 3}


def margin_band() -> dict | None:
    """The 20 / 22.5 / 25% margin-gap band, read from ~/reroute-os/definitions.py, never retyped.

    analysis/margin_gap.py (named in the spec) lives only on the box and is not in this checkout, so
    definitions.py is the reachable source of record.
    Raises when it cannot be read, deliberately: a demo built without its margin should stop, not
    publish. A caller that wants to go on without it catches and passes margin_band=None, and every
    margin figure then comes back None, which renders as unknown, never as a 20% someone assumed.
    """
    import importlib.util
    import os
    path = os.path.join(os.environ.get("REROUTE_OS_DIR") or os.path.expanduser("~/reroute-os"),
                        "definitions.py")
    spec = importlib.util.spec_from_file_location("_reroute_os_definitions", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {k: float(mod.decision(f"margin_gap_rate_{k}")) for k in ("low", "mid", "high")}


def _fast(r) -> bool:
    return r["fulfillment"] in FAST_FULFILLMENT or r.get("prime") is True


def _int_or_none(v) -> int | None:
    """Coerce at the boundary. Workers post '50+' as a string; '' and garbage are absent, not 0."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(v)
    digits = "".join(ch for ch in str(v).split(".")[0] if ch.isdigit())
    return int(digits) if digits else None


def _truthy(v) -> bool:
    return str(v).strip().lower() in ("1", "true", "t", "yes")


def _who(o: dict) -> str:
    sid, seat = o.get("seller_id"), (o.get("seat") or "unknown")
    if sid in MAYBE_AMAZON_IDS:
        return "maybe_amazon"
    if sid in AMAZON_IDS or seat in AMAZON_SEATS:
        return "amazon"
    if seat == "brand_own":
        return "brand"
    return {"agency_3p": "agency", "independent_3p": "independent"}.get(seat, "unknown")


def interception(offers: list[dict] | None, *, monthly_units, buy_box_cents,
                 margin_band: dict | None, band: float = ROTATION_BAND,
                 brand_price_cents=None, weight_at_band_top: float = PRICE_WEIGHT_AT_BAND_TOP,
                 amazon_undercut: tuple = AMAZON_UNDERCUT, allocate: bool = False) -> dict:
    """Waterfall A (where the listing's sales go today) and Waterfall B (what the brand takes back).

    offers: one dict per seller on the listing, with the `offers` table's names: seller_id,
      price_cents, fulfillment ('FBA'/'FBM'/'AMAZON'), stock, is_dominant, revenue_cents, plus
      `seat` from x_seller_profile (never owner_class) and an optional seller name. None means the
      listing was NOT READ; [] means it was read and nobody sells it. Those never render the same.
    monthly_units, buy_box_cents: listing sales = units x buy_box_cents (DATA_STANDARD 2.1).
    margin_band: {'low','mid','high'} fractions, normally margin_band(). None -> margins are None.
    band: the competitive price band either side of the anchor. 2.5%, confirmed by Sean 2026-09-22.
      The anchor is the featured-offer holder (Prime/fast first, then landed price), or Amazon's
      price when Amazon sits within the band of that holder (Amazon gets picked first).
    brand_price_cents: what the brand would list at; default is the bottom of the band.
    allocate: the offers carry no per-seller sales (an SP-API read never does). Give the listing's
      sales to the offers in the rotation: all of it to Amazon when Amazon is in it (Amazon gets
      picked first), otherwise an even split, and to the holder when nobody fast is in the band.
      Modelled, not measured; the caller must say so.
      The SP-API names is_buy_box / is_prime / shipping_cents are read as well as is_dominant / prime.

    Waterfall B carries two columns. sales_cents is the EVEN split, 1/(N+1): the floor on a listing
    without Amazon, and an upper bound ("up to") on one with Amazon. weighted_sales_cents applies
    the buy-box order (FBA first, lowest price second) with PRICE_WEIGHT_AT_BAND_TOP, and the Amazon
    rule: while Amazon competes, the brand takes ~0 unless it prices AMAZON_UNDERCUT[0] under Amazon.
    Lead with margin_low_cents (20%, MARGIN_LEAD); mid and high are the range.

    Money is CENTS throughout. Every step carries sales_cents and margin_{low,mid,high}_cents, and
    both columns are additive: each step is a difference of rounded running totals, so the labels
    sum to the closing bar exactly. Unknown inputs give None, never 0.
    """
    rates = margin_band or {}
    notes: list[str] = []
    units, bb = _int_or_none(monthly_units), _int_or_none(buy_box_cents)
    revenue = units * bb if units is not None and bb is not None else None
    if revenue is None:
        notes.append("listing sales unknown: no units or no buy-box price")

    def cols(prefix, before, after):
        """sales and margin, both after - before on rounded running totals, so the labels add up."""
        known = before is not None and after is not None
        out = {f"{prefix}sales_cents": after - before if known else None, f"{prefix}running_cents": after}
        for k in ("low", "mid", "high"):
            r = rates.get(k)
            out[f"{prefix}margin_{k}_cents"] = round(after * r) - round(before * r) if known and r is not None else None
        return out

    def step(kind, label, before, after, weighted=None, **extra):
        """One bar. weighted=(before, after) adds the buy-box-weighted column (Waterfall B only)."""
        return {"kind": kind, "label": label, **cols("", before, after),
                **(cols("weighted_", *weighted) if weighted else {}), **extra}

    if offers is None:
        return {"read": False, "n_competitive": None, "amazon_in_n": None, "anchor_cents": None,
                "anchor_source": None, "band": band, "listing_revenue_cents": revenue,
                "sales_now_cents": None, "weighted_sales_now_cents": None,
                "margin_lead": MARGIN_LEAD, "competitive": [], "stock_unknown": [],
                "margin_band": margin_band, "waterfall_a": None, "waterfall_b": None,
                "notes": notes + ["offers not read: who sells this is unknown, not nobody"]}

    rows = []
    for o in offers:
        rows.append({**o, "who": _who(o),
                     "price_cents": _int_or_none(o.get("price_cents")),
                     "stock": _int_or_none(o.get("stock")),
                     "revenue_cents": _int_or_none(o.get("revenue_cents")),
                     "fulfillment": str(o.get("fulfillment") or "").upper().replace("FULFILLMENT.", ""),
                     "shipping_cents": _int_or_none(o.get("shipping_cents")),
                     "is_dominant": _truthy(o.get("is_dominant")) or _truthy(o.get("is_buy_box")),
                     "prime": _truthy(o.get("prime")) or _truthy(o.get("is_prime"))})

    # Anchor: the buy-box holder's price, NOT listings.buy_box_cents. On Hibiclens B077PPMZT7
    # buy_box_cents was the lowest FBM price ($29.10) below the FBA holder ($32.00); anchoring there
    # found N = 0 and told the brand it would win the whole listing.
    # SP-API flags a featured offer PER SEGMENT (a Prime one and a non-Prime one), so the holder is
    # the Prime/fast one first, then the lowest LANDED price (analysis/spapi_offers_pass._bb_key).
    # Then Amazon first: Amazon priced within the band of that holder is who shoppers get
    # (Sean 2026-09-22), so the band is measured from Amazon's price.
    def bb_key(r):
        return (not r["prime"], not _fast(r), r["price_cents"] + (r["shipping_cents"] or 0))

    held = [r for r in rows if r["is_dominant"] and r["price_cents"]]
    holder = min(held, key=bb_key) if held else None
    amazon_near = [r for r in rows if r["who"] == "amazon" and _fast(r) and r["price_cents"]
                   and holder and r["price_cents"] <= holder["price_cents"] * (1 + band)]
    fast = [r["price_cents"] for r in rows if _fast(r) and r["price_cents"]]
    anchor, anchor_source = ((min(r["price_cents"] for r in amazon_near), "amazon_within_band")
                             if amazon_near and holder["who"] != "amazon" else
                             (holder["price_cents"], "is_dominant") if holder else
                             (min(fast), "lowest_fba") if fast else
                             (bb, "buy_box_cents") if bb else (None, None))

    # One row per seller: SP-API returns a seller's FBA and FBM offers separately (the offers table
    # already holds one). Keep the one that can rotate: fast first, then cheapest.
    best: dict = {}
    for r in rows:
        k, prev = r.get("seller_id"), best.get(r.get("seller_id"))
        if prev is None or (not _fast(r), r["price_cents"] or 1 << 30) < (not _fast(prev), prev["price_cents"] or 1 << 30):
            best[k] = r
    rows = list(best.values())

    competitive, stock_unknown, rotating_brand = [], [], []
    if anchor is not None:
        # BOTH sides of the anchor. A fast offer priced well under the holder that is not the holder
        # is not being picked (B00EV1D79A 2026-09-23: FBA at $27.52, backordered, under Amazon's
        # $28.97). Counting it put N at 2 where the page shows Amazon alone in the rotation.
        ceiling, floor = anchor * (1 + band), anchor * (1 - band)
        for r in rows:
            if r["who"] == "brand" and _fast(r) and r["price_cents"] and floor <= r["price_cents"] <= ceiling:
                rotating_brand.append(r)
            if r["who"] == "brand" or not _fast(r):
                continue
            if r["price_cents"] is None:
                notes.append(f"{r.get('seller_id')}: no price, cannot be tested against the band")
                continue
            if not floor <= r["price_cents"] <= ceiling or (r["stock"] is not None and r["stock"] <= 0):
                continue
            competitive.append(r)
            if r["stock"] is None:
                # Unknown stock counts as in stock (spec 1.2.3): N may be too high, which
                # understates the brand's share. The safe direction, but surfaced, not hidden.
                stock_unknown.append(r.get("seller_id"))
    n = len(competitive) if anchor is not None else None
    amazon_in_n = None if n is None else any(r["who"] in ("amazon", "maybe_amazon") for r in competitive)

    if allocate and revenue is not None and all(r["revenue_cents"] is None for r in rows):
        # Nobody fast in the band: the holder still takes the sales (an FBM holder on B077PPMZT7,
        # 2,000 a month), so Waterfall A names it rather than filing its sales as unmatched.
        pool = ([r for r in competitive if r["who"] == "amazon"] or competitive + rotating_brand
                or [r for r in rows if holder and r.get("seller_id") == holder.get("seller_id")])
        for r in rows:
            r["revenue_cents"] = 0
        for i, r in enumerate(pool):                     # whole cents, remainder to the first: sums exactly
            r["revenue_cents"] = revenue // len(pool) + (revenue % len(pool) if i == 0 else 0)

    # ---- Waterfall A: listing sales, minus Amazon, minus the unnamed maybe-Amazon, minus other
    # sellers, minus unassigned, = the brand today. offers.revenue_cents is already seller-allocated.
    def total(who):
        vals = [r["revenue_cents"] for r in rows if r["who"] in who]
        return None if any(v is None for v in vals) else sum(vals)

    amazon, maybe, brand_today = total({"amazon"}), total({"maybe_amazon"}), total({"brand"})
    others = total({"independent", "agency", "unknown"})
    parts = (revenue, amazon, maybe, others, brand_today)
    unassigned = None if None in parts else revenue - amazon - maybe - others - brand_today
    if unassigned is not None and unassigned < 0:
        notes.append("seller sales add up to more than the listing's sales; the two reads disagree")

    def down(kind, label, before, amount, **extra):
        return step(kind, label, before, None if before is None or amount is None else before - amount,
                    **extra)

    sellers = sorted(({"seller_id": r.get("seller_id"), "name": r.get("seller_name") or r.get("name"),
                       "revenue_cents": r["revenue_cents"], "who": r["who"]}
                      for r in rows if r["who"] in ("independent", "agency", "unknown")),
                     key=lambda s: -(s["revenue_cents"] or 0))
    wa = [step("listing", "Sales on this product", 0, revenue)]
    wa.append(down("amazon", "Amazon", wa[-1]["running_cents"], amazon))
    wa.append(down("maybe_amazon", "A seller we cannot name (shows as Amazon Customer Service)",
                   wa[-1]["running_cents"], maybe))
    wa.append(down("other_sellers", "Other sellers", wa[-1]["running_cents"], others, sellers=sellers))
    wa.append(down("unassigned", "Not assigned to any seller in our read", wa[-1]["running_cents"],
                   unassigned))
    wa.append(step("brand_today", "You sell today", 0, wa[-1]["running_cents"]))
    if brand_today is not None and wa[-1]["running_cents"] is not None:
        assert wa[-1]["running_cents"] == brand_today, "Waterfall A labels do not add up"

    # ---- Waterfall B: brand today, + 1/(N+1) now, + one step per competitive reseller removed
    # (independents, agencies, Amazon last), = the whole listing. Target running totals are
    # revenue/(k+1) as N falls; the brand never goes backwards if it already sells more than that.
    wb, sales_now, weighted_now = None, None, None
    if brand_today is not None and revenue is not None and brand_today > revenue:
        notes.append("brand sells more than the listing's sales in our read; no ramp drawn")
    elif n is not None and revenue is not None and brand_today is not None:
        # Weighted share: the brand at the bottom of the band weighs 1; each competitor weighs 1 at
        # the brand's price, falling linearly to weight_at_band_top at the top of the band.
        brand_price = _int_or_none(brand_price_cents) or min([anchor] + [r["price_cents"] for r in competitive])
        span = anchor * band

        def weight(r):
            return 1.0 if span <= 0 else max(0.0, 1 - (1 - weight_at_band_top) * (r["price_cents"] - brand_price) / span)

        amazon_prices = [r["price_cents"] for r in competitive if r["who"] in ("amazon", "maybe_amazon")]
        beats_amazon = bool(amazon_prices) and brand_price <= min(amazon_prices) * (1 - amazon_undercut[0])
        if amazon_prices and not beats_amazon:
            notes.append(f"Amazon keeps the sale unless you price about {amazon_undercut[0]:.0%}-"
                         f"{amazon_undercut[1]:.0%} under it; at your price the weighted share is ~0 "
                         "until Amazon leaves")

        def weighted_target(remaining):
            if any(r["who"] in ("amazon", "maybe_amazon") for r in remaining) and not beats_amazon:
                return 0
            return round(revenue / (1 + sum(weight(r) for r in remaining)))

        ramp = sorted(competitive, key=lambda r: (_RAMP_ORDER[r["who"]], -(r["revenue_cents"] or 0)))
        wb = [step("today", "You today", 0, brand_today, weighted=(0, brand_today))]
        amazon_left = sum(r["who"] in ("amazon", "maybe_amazon") for r in ramp)
        run = wrun = brand_today
        target, wtarget = max(run, round(revenue / (n + 1))), max(wrun, weighted_target(ramp))
        wb.append(step("now", f"Start selling it now: 1 of {n + 1}", run, target,
                       weighted=(wrun, wtarget), upper_bound=amazon_left > 0, no_competitors=n == 0))
        sales_now, weighted_now = target - brand_today, wtarget - brand_today
        run, wrun = target, wtarget
        for i, r in enumerate(ramp):
            amazon_left -= r["who"] in ("amazon", "maybe_amazon")
            left = n - i - 1
            target = max(run, round(revenue / (left + 1)))
            wtarget = max(wrun, weighted_target(ramp[i + 1:]))
            wb.append(step("removed", f"Seller removed: 1 of {left + 1}" if left else "Last seller removed: all of it",
                           run, target, weighted=(wrun, wtarget), seller_id=r.get("seller_id"),
                           who=r["who"], upper_bound=amazon_left > 0))
            run, wrun = target, wtarget
        wb.append(step("full", "The whole listing is yours", 0, revenue, weighted=(0, revenue)))
        for col in ("sales_cents", "weighted_sales_cents"):
            assert brand_today + sum(s[col] for s in wb[1:-1]) == revenue, f"Waterfall B {col} does not add up"
    if amazon_in_n:
        notes.append("Amazon is also selling this product and Amazon usually gets picked first, "
                     "so your share here will be lower than an even split.")
    if n == 0:
        notes.append("nobody is selling this fast right now")

    return {"read": True, "n_competitive": n, "amazon_in_n": amazon_in_n, "anchor_cents": anchor,
            "anchor_source": anchor_source, "band": band, "listing_revenue_cents": revenue,
            "holder_id": holder.get("seller_id") if holder else None,
            "sales_now_cents": sales_now, "weighted_sales_now_cents": weighted_now,
            "margin_lead": MARGIN_LEAD, "competitive": [r.get("seller_id") for r in competitive],
            "stock_unknown": stock_unknown, "margin_band": margin_band,
            "waterfall_a": wa, "waterfall_b": wb, "notes": notes}
