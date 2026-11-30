"""Tests for the seat-identity ladder. The point of most of these is the NEGATIVE case:
an assumption must never be able to present itself as a finding."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.identity import (Evidence, Seat, SeatFacts, held_band, resolve, summarise)


class TestLadder(unittest.TestCase):
    def test_no_evidence_is_unknown_not_reseller(self):
        """The whole reason this module exists. An unnamed seller is UNKNOWN, and UNKNOWN is not
        counted as reseller-held revenue — it is counted in the band."""
        r = resolve(SeatFacts(seller_id="A123UNNAMED"))
        self.assertIs(r.seat, Seat.UNKNOWN)
        self.assertIs(r.evidence, Evidence.NONE)
        self.assertFalse(r.counts_as_reseller)
        self.assertFalse(r.is_gold)

    def test_myoffer_beats_everything(self):
        r = resolve(SeatFacts(seller_id="A1", my_offer=True, name_matches_brand=False,
                              on_brand_list=False))
        self.assertIs(r.seat, Seat.BRAND_OWN)
        self.assertIs(r.evidence, Evidence.SPAPI_MYOFFER)
        self.assertTrue(r.is_gold)

    def test_amazon_resale_resolves_to_amazon(self):
        """Both Amazon merchant ids land on one seat. Merged 2026-08-24.

        A2L77EE7U53NWQ trades through a third-party seller account and used to resolve to its
        own seat. To a brand that is internal Amazon plumbing: one counterparty, one number.
        The merchant id is untouched in `offers`, so the split stays one query away.
        """
        self.assertIs(resolve(SeatFacts(seller_id="ATVPDKIKX0DER")).seat, Seat.AMAZON_1P)
        resale = resolve(SeatFacts(seller_id="A2L77EE7U53NWQ"))
        self.assertIs(resale.seat, Seat.AMAZON_1P)
        self.assertIs(resale.evidence, Evidence.AMAZON_ACCOUNT)
        # Unchanged by the merge: Amazon is never an independent reseller to enforce against,
        # and it stays recoverable -- a wholesale contract is one a brand can decline to renew.
        self.assertFalse(resale.counts_as_reseller)
        self.assertTrue(resale.is_recoverable)

    def test_brand_list_outranks_name_match(self):
        r = resolve(SeatFacts(seller_id="A1", on_brand_list=True, name_matches_brand=False))
        self.assertIs(r.seat, Seat.AUTHORIZED_3P)
        self.assertIs(r.evidence, Evidence.BRAND_LIST)

    def test_named_no_match_is_a_finding(self):
        """This is the rung one Keepa token buys: a fetched name that fails the match."""
        r = resolve(SeatFacts(seller_id="A1", seller_name="Discount Depot",
                              name_matches_brand=False))
        self.assertIs(r.seat, Seat.INDEPENDENT_3P)
        self.assertIs(r.evidence, Evidence.NAME_MATCH)
        self.assertTrue(r.counts_as_reseller)
        self.assertFalse(r.is_gold)

    def test_storefront_edge_cannot_promote_past_unknown(self):
        """Firecrawl proves the seller carries the brand. That is presence, not identity."""
        r = resolve(SeatFacts(seller_id="A1", storefront_seen=True))
        self.assertIs(r.seat, Seat.UNKNOWN)
        self.assertIs(r.evidence, Evidence.STOREFRONT_EDGE)
        self.assertFalse(r.counts_as_reseller)

    def test_myoffer_false_needs_the_brand_list_to_resolve(self):
        """MyOffer=False proves the seat is not the brand's. It says nothing about authorisation,
        so on its own it must not resolve to independent."""
        self.assertIs(resolve(SeatFacts(seller_id="A1", my_offer=False)).seat, Seat.UNKNOWN)
        r = resolve(SeatFacts(seller_id="A1", my_offer=False, on_brand_list=False))
        self.assertIs(r.seat, Seat.INDEPENDENT_3P)
        self.assertTrue(r.is_gold)


class TestBand(unittest.TestCase):
    def seats(self):
        return [
            (resolve(SeatFacts(seller_id="A1", name_matches_brand=False)), 100.0),  # independent
            (resolve(SeatFacts(seller_id="A2")), 900.0),                            # unknown
            (resolve(SeatFacts(seller_id="ATVPDKIKX0DER")), 500.0),                 # amazon 1p
        ]

    def test_floor_excludes_unknown_ceiling_includes_it(self):
        floor, ceiling = held_band(self.seats())
        self.assertEqual(floor, 100.0)
        self.assertEqual(ceiling, 1000.0)

    def test_ceiling_reproduces_todays_published_number(self):
        """The ceiling must equal the old behaviour exactly, or adopting this module would move
        every published figure at the same time as introducing the band."""
        seats = self.seats()
        _, ceiling = held_band(seats)
        legacy = sum(rev for r, rev in seats
                     if r.seat in (Seat.INDEPENDENT_3P, Seat.UNKNOWN))
        self.assertEqual(ceiling, legacy)

    def test_summarise_reports_the_gap(self):
        s = summarise(self.seats())
        self.assertEqual(s["unresolved"], 900.0)
        self.assertEqual(s["held_floor"], 100.0)
        self.assertAlmostEqual(s["gold_fraction"], 500.0 / 1500.0)


if __name__ == "__main__":
    unittest.main()
