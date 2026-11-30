"""Who is sitting on this listing, and how do we know — the seat-identity ladder.

`integrations/keepa/reconcile.py` answers one question with one bit: is this seller the brand, or
is it "everyone else". That bit is doing two jobs at once and losing both. It conflates

    "we checked, and this is an independent reseller"          (a finding)
    "we never fetched this seller's name, so we assumed"       (an assumption)

into the same value, `third_party`. Today 33,718 of 33,853 third-party sellers — $836M/month of the
$877M classed reseller-held — are the second kind. **95.4% of the reseller-held valuation is the
assumption, not the finding**, and nothing downstream can tell.

This module separates the two, permanently:

    SEAT       what the account is                 amazon_1p · amazon_resale · brand_own ·
                                                   authorized_3p · independent_3p · UNKNOWN
    EVIDENCE   how we know, as a ranked ladder     spapi_myoffer · brand_list · amazon_account ·
                                                   name_match · storefront_edge · none

The rule that matters and that `reconcile.py` gets wrong: **no evidence resolves to UNKNOWN, never
to independent_3p.** An assumption must not be able to impersonate a measurement. `reconcile.py`'s
docstring defends the old default on the grounds that it "over-states the recovery opportunity
rather than hiding it", and internally that is the right instinct — but the fix for wanting a
conservative number is to *report the ceiling*, not to destroy the distinction. `held_band()` gives
both ends, so nothing has to choose.

The ladder is ordered by what can actually go wrong with each rung:

  spapi_myoffer   GOLD. Amazon's own `MyOffer` boolean on `getListingOffers`. It is not an
                  inference; it is the marketplace telling you which seat is yours. Available only
                  for a brand that has granted SP-API access, and only by SKU.
  brand_list      GOLD. The brand's own authorised-seller list (`data/authorized/<brand>.txt`).
                  A brand asserting who it approved cannot be wrong about it by definition.
  amazon_account  GOLD. ATVPDKIKX0DER is Amazon Retail; A2L77EE7U53NWQ is Amazon Resale, which
                  Keepa reports as third_party because it literally is a 3P account. Leaving it in
                  overstates the independent layer 1.7x, which is why the Explorer reclassifies it.
  name_match      SILVER. `reconcile.match()` on the seller's storefront name. Wrong in both
                  directions: a reseller can call itself "BrandName Direct", and a brand can sell
                  under a name that shares nothing with the brand. Good enough to shortlist, never
                  good enough to send to a client unreviewed.
  storefront_edge BRONZE. A Firecrawl storefront scan proved this seller carries this brand. That
                  is a *positive observation* and stays true regardless of block rate — but it says
                  the seller EXISTS on the brand, not what the seller IS. It can never on its own
                  promote a seat above UNKNOWN; it only rules out "not present".
  none            No evidence. UNKNOWN. One Keepa token per seller buys the name that moves this
                  to at least SILVER — `make model-sellers` ranks them by revenue at stake.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

# Amazon's own accounts. `is_amazon` in the store covers the first; the second is the one that
# keeps being mistaken for the largest reseller in the market.
# CURATED BY ID, NEVER BY NAME. A name test looks obvious and is wrong: this store contains a
# third-party seller literally called "amazonseller229", and one called plain "Amazon" that nothing
# corroborates. Both would be swept up by LIKE %amazon% and handed Amazon's seat. Every id below is
# listed with the display name that evidences it, so the next person can audit the call rather than
# trust it.
#
# WHY THIS LIST GREW (2026-08-23). It held two ids while the store held twenty-two Amazon-operated
# accounts. The largest, A2R2RITDJNW1Q6, carried 363,282 offers and $1.91B/mo and was filed as
# third_party -- so the reseller-held figure this product is sold on counted Amazon's own customer
# service account as the single biggest reseller in the market.
#
# This does NOT shrink the recoverable total: every Amazon seat is already inside the recovery
# floor, because Amazon is a target too. It moves revenue between buckets and corrects the
# independent-reseller slice, which is the number that was overstated.
AMAZON_RETAIL_IDS = frozenset({
    "ATVPDKIKX0DER",   # Amazon.com
    "A2R2RITDJNW1Q6",  # Welcome to Amazon Customer Service
    "A3ODHND3J0WMC8",  # Amazon.com Services LLC
    "A2XZ7JICGUQ1CX",  # Amazon Export Sales LLC
    "A2DKF1L73WUF4Q",  # Amazon Germany
    "AP3VA1GJZM3EQ",   # Amazon Global Store UK
    "A3GZEOQINOCL0Y",  # Amazon Japan
    "A3SLTBYT1P4ASM",  # Amazon Appstore
    "A3S7QBCXJ4O1G0",  # Amazon Pantry
    "A38E9YYF5S7Z72",  # AmazonFresh
    "A2ULS7V0XSZVIH",  # AmazonFresh
    "A3D4IRK80XTQHY",  # AmazonFresh
    "A1ODGIY5WH84MY",  # AmazonFresh
    "A3QL7WIP9PY83D",  # AmazonFresh
    "A3AQGBEJ7K4ZZ8",  # Shopbop (an Amazon company)
    "A1G5V6RMJ146ZF",  # Soap.com (Quidsi Retail, an Amazon company)
})
# DELIBERATELY NOT ADDED, and why:
#   A2Q1LRYTXHYQ2K  "Amazon"           21 offers, nothing corroborates the name
#   A3I9UG1KS7912Z  "amazonseller229"   1 offer, a third-party handle containing the word
AMAZON_RESALE_IDS = frozenset({"A2L77EE7U53NWQ"})   # Amazon Resale


class Seat(str, Enum):
    AMAZON_1P = "amazon_1p"
    AMAZON_RESALE = "amazon_resale"
    BRAND_OWN = "brand_own"
    AUTHORIZED_3P = "authorized_3p"
    INDEPENDENT_3P = "independent_3p"     # the recovery target — and only ever a FINDING
    UNKNOWN = "unknown"                   # the honest default; never counted as a finding


class Evidence(str, Enum):
    SPAPI_MYOFFER = "spapi_myoffer"
    BRAND_LIST = "brand_list"
    AMAZON_ACCOUNT = "amazon_account"
    NAME_MATCH = "name_match"
    STOREFRONT_EDGE = "storefront_edge"
    NONE = "none"


# Rung -> (rank, is_gold). Rank is only ever compared, never published as a score.
LADDER: dict[Evidence, tuple[int, bool]] = {
    Evidence.SPAPI_MYOFFER: (5, True),
    Evidence.BRAND_LIST: (4, True),
    Evidence.AMAZON_ACCOUNT: (4, True),
    Evidence.NAME_MATCH: (2, False),
    Evidence.STOREFRONT_EDGE: (1, False),
    Evidence.NONE: (0, False),
}

# Seats that count as reseller-held revenue. UNKNOWN is deliberately absent: it belongs in the
# band, not in the point estimate.
RESELLER_SEATS = frozenset({Seat.INDEPENDENT_3P})

# Seats a brand can take back. This is a WIDER set than RESELLER_SEATS and the two must not be
# conflated — they were, and the Discovery profile panel consequently stamped "not recoverable" on
# Amazon. Amazon Resale trades through a third-party seller account; Amazon 1P is a wholesale
# contract a brand can stop renewing. Both are targets, they just need the supply lever rather than
# MAP enforcement. Only the brand's own seat is not a target, and UNKNOWN is absent for the same
# reason as above: it belongs in the ceiling, not the point estimate.
RECOVERABLE_SEATS = frozenset({Seat.AMAZON_1P, Seat.AMAZON_RESALE, Seat.AUTHORIZED_3P,
                               Seat.INDEPENDENT_3P})


@dataclass(frozen=True)
class SeatFacts:
    """Everything known about one (listing, seller) pair, from every source. All optional —
    the resolver's job is to cope with the usual case, which is that almost nothing is known."""
    seller_id: str
    seller_name: str | None = None
    brand: str | None = None
    my_offer: bool | None = None          # SP-API MyOffer; None = not a connected brand
    on_brand_list: bool | None = None     # brand's authorised list; None = no list loaded
    name_matches_brand: bool | None = None  # reconcile.match() verdict; None = no name to test
    storefront_seen: bool = False         # a Firecrawl scan proved this seller carries this brand


@dataclass(frozen=True)
class Resolution:
    seat: Seat
    evidence: Evidence
    why: str

    @property
    def is_gold(self) -> bool:
        return LADDER[self.evidence][1]

    @property
    def counts_as_reseller(self) -> bool:
        """Is this an independent reseller seat — the MAP-enforcement playbook."""
        return self.seat in RESELLER_SEATS

    @property
    def is_recoverable(self) -> bool:
        """Can a brand take this revenue back? Wider than counts_as_reseller: Amazon included."""
        return self.seat in RECOVERABLE_SEATS


def resolve(f: SeatFacts) -> Resolution:
    """Highest rung of the ladder that has something to say. Order is the whole algorithm."""
    if f.my_offer is True:
        return Resolution(Seat.BRAND_OWN, Evidence.SPAPI_MYOFFER, "Amazon MyOffer flag")
    if f.seller_id in AMAZON_RETAIL_IDS:
        return Resolution(Seat.AMAZON_1P, Evidence.AMAZON_ACCOUNT, "Amazon Retail seller id")
    # Amazon Resale IS Amazon. Merged 2026-08-24 (Sean): A2L77EE7U53NWQ trades through a
    # third-party seller account, which is why it used to resolve to its own seat, but to a brand
    # it is one counterparty and one number. The merchant id is untouched in `offers`, so the
    # split is always one query away; nothing downstream reports it separately any more.
    # Seat.AMAZON_RESALE is kept as an enum member so older code and stored rows still import.
    if f.seller_id in AMAZON_RESALE_IDS:
        return Resolution(Seat.AMAZON_1P, Evidence.AMAZON_ACCOUNT,
                          "Amazon Resale — Amazon selling returned stock through a third-party "
                          "seller account. Not an independent reseller, but recoverable")
    if f.on_brand_list is True:
        return Resolution(Seat.AUTHORIZED_3P, Evidence.BRAND_LIST, "on the brand's authorised list")

    # MyOffer=False is gold too, but only about ONE thing: this seat is not the brand's. It does
    # not say whether the seller is authorised, so it cannot resolve past the brand's own list.
    if f.my_offer is False and f.on_brand_list is False:
        return Resolution(Seat.INDEPENDENT_3P, Evidence.SPAPI_MYOFFER,
                          "not the brand's offer and not on the brand's list")

    if f.name_matches_brand is True:
        return Resolution(Seat.BRAND_OWN, Evidence.NAME_MATCH,
                          "storefront name matches the brand (silver — audit before publishing)")
    if f.name_matches_brand is False:
        # A name we fetched and tested is a real finding. This is the rung one Keepa token buys.
        return Resolution(Seat.INDEPENDENT_3P, Evidence.NAME_MATCH,
                          "named seller, no match to the brand")

    # Storefront evidence proves presence, not identity. It cannot promote past UNKNOWN on its own.
    if f.storefront_seen:
        return Resolution(Seat.UNKNOWN, Evidence.STOREFRONT_EDGE,
                          "seen carrying the brand, but never named — identity unresolved")

    return Resolution(Seat.UNKNOWN, Evidence.NONE,
                      "no name fetched; 1 Keepa token resolves this")


def held_band(seats: list[tuple[Resolution, float]]) -> tuple[float, float]:
    """(floor, ceiling) of reseller-held revenue over a set of resolved seats.

    `seats` is [(resolution, revenue)]. The floor counts only seats we have actually established
    are independent resellers. The ceiling additionally counts every UNKNOWN — which is precisely
    what the store publishes today, so the ceiling reproduces the current number exactly and the
    floor is the new information.

    A brand whose floor and ceiling differ by an order of magnitude does not have a measured
    number. It has an unaudited one, and the gap is a shopping list, not an error bar.
    """
    floor = sum(rev for r, rev in seats if r.counts_as_reseller)
    ceiling = floor + sum(rev for r, rev in seats if r.seat is Seat.UNKNOWN)
    return floor, ceiling


def summarise(seats: list[tuple[Resolution, float]]) -> dict:
    """Revenue by seat and by evidence rung — the shape of what a number rests on."""
    by_seat: dict[str, float] = {}
    by_evidence: dict[str, float] = {}
    gold = 0.0
    for r, rev in seats:
        by_seat[r.seat.value] = by_seat.get(r.seat.value, 0.0) + rev
        by_evidence[r.evidence.value] = by_evidence.get(r.evidence.value, 0.0) + rev
        if r.is_gold:
            gold += rev
    total = sum(rev for _, rev in seats)
    floor, ceiling = held_band(seats)
    return {"total": total, "by_seat": by_seat, "by_evidence": by_evidence,
            "gold_revenue": gold, "gold_fraction": (gold / total) if total else None,
            "held_floor": floor, "held_ceiling": ceiling,
            "unresolved": ceiling - floor}
