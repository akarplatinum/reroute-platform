"""interception(): the 1/(N+1) waterfalls every surface imports. Run: `make test`.

Fixtures reproduce the Hibiclens listings worked in ~/reroute-kb/SPEC-demos-and-core.md 1.2-1.3.
Per-seller revenue splits are invented (the spec gives only the totals); the totals are the spec's.
"""
from __future__ import annotations

import unittest

from core.buybox import interception, margin_band

BAND = {"low": 0.20, "mid": 0.225, "high": 0.25}   # the test pins its own band; live band is below


def offer(sid, price, fulfillment="FBA", *, rev=0, seat="independent_3p", stock=None, dominant=0):
    return {"seller_id": sid, "price_cents": price, "fulfillment": fulfillment, "stock": stock,
            "is_dominant": dominant, "revenue_cents": rev, "seat": seat}


def additive(tc, r):
    """Both waterfalls: the labels sum to the closing bar, in sales AND in every margin column."""
    for col in ("sales_cents", "margin_low_cents", "margin_mid_cents", "margin_high_cents"):
        a = r["waterfall_a"]
        tc.assertEqual(a[0][col] + sum(s[col] for s in a[1:-1]), a[-1][col], f"A {col}")
    for col in ("sales_cents", "margin_low_cents", "margin_mid_cents", "margin_high_cents",
                "weighted_sales_cents", "weighted_margin_low_cents", "weighted_margin_high_cents"):
        b = r["waterfall_b"]
        tc.assertEqual(sum(s[col] for s in b[:-1]), b[-1][col], f"B {col}")


def hibiclens_skin_cleanser():
    """B07D48R2TN: $9.73 buy box, 30,000/mo, 22 offers, 8 FBA inside 2.5% of the $9.50 holder."""
    offers = [offer(f"C{i}", 950, rev=3_000_000, dominant=int(i == 0)) for i in range(8)]
    offers += [offer(f"S{i}", 900, "FBM", rev=370_000) for i in range(7)]         # fast enough? no
    offers += [offer(f"P{i}", 1100, rev=370_000) for i in range(6)]               # out of band
    offers += [offer("P6", 1100, rev=379_000)]
    return offers                                    # sellers total $291,890; listing $291,900


class TestHibiclens(unittest.TestCase):
    def test_skin_cleanser_matches_the_spec_table(self):
        r = interception(hibiclens_skin_cleanser(), monthly_units=30_000, buy_box_cents=973,
                         margin_band=BAND)
        self.assertEqual(r["n_competitive"], 8)
        self.assertFalse(r["amazon_in_n"])
        self.assertEqual((r["anchor_cents"], r["anchor_source"]), (950, "is_dominant"))
        a = {s["kind"]: s["sales_cents"] for s in r["waterfall_a"]}
        self.assertEqual(a["listing"], 29_190_000)
        self.assertEqual(a["other_sellers"], -29_189_000)
        self.assertEqual(a["unassigned"], -1_000)                                  # the spec's $10
        self.assertEqual(a["brand_today"], 0)
        # Spec 1.3 table, whole dollars. Steps: now, then 8 removals.
        sales = [32_433, 4_054, 5_212, 6_950, 9_730, 14_595, 24_325, 48_650, 145_950]
        margin = [7_298, 912, 1_173, 1_564, 2_189, 3_284, 5_473, 10_946, 32_839]
        steps = r["waterfall_b"][1:-1]
        self.assertEqual(len(steps), 9)
        for s, want_s, want_m in zip(steps, sales, margin):
            self.assertAlmostEqual(s["sales_cents"] / 100, want_s, delta=1)
            self.assertAlmostEqual(s["margin_mid_cents"] / 100, want_m, delta=1)
        self.assertAlmostEqual(r["waterfall_b"][-1]["margin_mid_cents"] / 100, 65_678, delta=1)
        self.assertEqual(r["sales_now_cents"], steps[0]["sales_cents"])
        self.assertFalse(any(s["upper_bound"] for s in steps))
        additive(self, r)

    def test_anchor_is_the_holder_not_buy_box_cents(self):
        # B077PPMZT7: buy_box_cents is the lowest FBM price $29.10; the FBA holder is at $32.00.
        # Anchoring on $29.10 finds N = 0 and promises the whole listing. The holder gives N = 1.
        offers = [offer("QSP", 3200, dominant=1, rev=100), offer("F", 2910, "FBM", rev=100)]
        r = interception(offers, monthly_units=1000, buy_box_cents=2910, margin_band=BAND)
        self.assertEqual((r["n_competitive"], r["anchor_cents"]), (1, 3200))
        self.assertEqual(r["waterfall_b"][1]["label"], "Start selling it now: 1 of 2")


class TestAmazon(unittest.TestCase):
    def test_amazon_in_n_is_an_upper_bound_and_goes_last(self):
        # B00EV1D79A 32 oz: four FBA offers at $26.20 including Amazon.com, 10,000/mo. N = 4.
        offers = [offer("ATVPDKIKX0DER", 2620, "AMAZON", seat="amazon_1p", rev=6_550_000, dominant=1),
                  offer("R1", 2620, rev=6_550_000), offer("R2", 2620, rev=6_550_000, seat="agency_3p"),
                  offer("R3", 2620, rev=6_550_000)]
        r = interception(offers, monthly_units=10_000, buy_box_cents=2620, margin_band=BAND)
        self.assertEqual(r["n_competitive"], 4)
        self.assertTrue(r["amazon_in_n"])
        now = r["waterfall_b"][1]
        self.assertTrue(now["upper_bound"])
        self.assertEqual(now["sales_cents"], 5_240_000)                  # up to $52,400
        self.assertEqual(now["margin_mid_cents"], 1_179_000)             # up to $11,790
        removed = [s for s in r["waterfall_b"] if s["kind"] == "removed"]
        self.assertEqual([s["who"] for s in removed], ["independent", "independent", "agency", "amazon"])
        # Every step taken while Amazon still competes is an upper bound; the last, which removes
        # Amazon and lands on the whole listing, is not.
        self.assertEqual([s["upper_bound"] for s in removed], [True, True, True, False])
        self.assertTrue(any("Amazon usually gets picked first" in n for n in r["notes"]))
        self.assertEqual(r["waterfall_a"][1]["sales_cents"], -6_550_000)
        additive(self, r)

    def test_customer_service_id_is_amazon(self):
        # Resolved 2026-09-24: A2R2RITDJNW1Q6 is Amazon's own retail offer as SP-API reports it.
        offers = [offer("A2R2RITDJNW1Q6", 1000, "FBA", seat="independent_3p", rev=500, dominant=1),
                  offer("R1", 1000, rev=500)]
        r = interception(offers, monthly_units=100, buy_box_cents=1000, margin_band=BAND)
        self.assertTrue(r["amazon_in_n"])
        self.assertTrue(r["waterfall_b"][1]["upper_bound"])
        kinds = {s["kind"]: s["sales_cents"] for s in r["waterfall_a"]}
        self.assertEqual((kinds["maybe_amazon"], kinds["amazon"]), (0, -500))

    def test_amazon_within_band_anchors_the_band(self):
        # A reseller holds at $10.00, Amazon sits at $10.20 (inside 2.5%): Amazon is picked first, so
        # the band runs from Amazon's price and the resellers at $10.00 (2% under) are still in it.
        offers = [offer("R1", 1000, dominant=1), offer("ATVPDKIKX0DER", 1020, "AMAZON", seat="amazon_1p"),
                  offer("R2", 1000)]
        r = interception(offers, monthly_units=100, buy_box_cents=1000, margin_band=BAND)
        self.assertEqual((r["anchor_cents"], r["anchor_source"], r["n_competitive"]),
                         (1020, "amazon_within_band", 3))


class TestHibiclensSpApi(unittest.TestCase):
    """The real SP-API read of 2026-09-23 (getItemOffers, fixtures/hibiclens_spapi_2026-09-23.json),
    through the same normaliser the offers pass uses. Units are the page's "bought in past month"."""

    @classmethod
    def setUpClass(cls):
        import json
        from pathlib import Path
        from integrations.spapi.client import normalise_offer
        raw = json.loads((Path(__file__).parent / "fixtures" / "hibiclens_spapi_2026-09-23.json").read_text())
        cls.read = {a: ([normalise_offer(o) for o in v["offers"]], v["buy_box_cents"]) for a, v in raw.items()}

    def run_on(self, asin, units):
        offers, bb = self.read[asin]
        return interception(offers, monthly_units=units, buy_box_cents=bb, margin_band=BAND, allocate=True)

    def test_skin_cleanser_n8(self):
        # Holder A3TGQJ at $8.60; 8 FBA offers inside $8.385-$8.815 (one is backordered and still
        # counted: unknown availability understates the brand, the safe direction). 6 FBM out.
        r = self.run_on("B07D48R2TN", 10_000)
        self.assertEqual((r["anchor_cents"], r["n_competitive"], r["amazon_in_n"]), (860, 8, False))
        self.assertEqual(r["listing_revenue_cents"], 8_600_000)
        self.assertEqual(r["sales_now_cents"], round(8_600_000 / 9))
        self.assertEqual(len(r["waterfall_b"]), 1 + 1 + 8 + 1)
        a = {s["kind"]: s["sales_cents"] for s in r["waterfall_a"]}
        self.assertEqual((a["other_sellers"], a["unassigned"], a["brand_today"]), (-8_600_000, 0, 0))
        additive(self, r)

    def test_amazon_holds_n1(self):
        # Amazon (as A2R2RITDJNW1Q6) holds at $28.97; AJWK7 at $27.52 is 5% under and backordered,
        # A2V74L at $30.42 is 5% over. N = 1, Amazon, so the figure is "up to" and Amazon goes last.
        r = self.run_on("B00EV1D79A", 10_000)
        self.assertEqual((r["anchor_cents"], r["n_competitive"], r["amazon_in_n"]), (2897, 1, True))
        self.assertTrue(r["waterfall_b"][1]["upper_bound"])
        self.assertEqual(r["waterfall_b"][-2]["who"], "amazon")
        a = {s["kind"]: s["sales_cents"] for s in r["waterfall_a"]}
        self.assertEqual((a["amazon"], a["other_sellers"]), (-28_970_000, 0))   # Amazon picked first
        additive(self, r)

    def test_fbm_holder_alone_takes_the_sales_in_waterfall_a(self):
        # B077PPMZT7 shape: the holder ships itself, nobody fast in the band. N = 0 (no figure to
        # promise), but Waterfall A names the holder instead of "not matched".
        offers = [{"seller_id": "QSP", "price_cents": 2949, "fulfillment": "FBM", "is_buy_box": True},
                  {"seller_id": "X", "price_cents": 3500, "fulfillment": "FBA"}]
        r = interception(offers, monthly_units=2000, buy_box_cents=2949, margin_band=BAND, allocate=True)
        a = {s["kind"]: s for s in r["waterfall_a"]}
        self.assertEqual(r["n_competitive"], 0)
        self.assertEqual((a["other_sellers"]["sales_cents"], a["unassigned"]["sales_cents"]), (-5_898_000, 0))
        self.assertEqual(a["other_sellers"]["sellers"][0]["seller_id"], "QSP")

    def test_seller_listed_twice_counts_once(self):
        offers, bb = self.read["B07D48R2TN"]
        twice = [o for o in offers if o["seller_id"] == "A2V74LV9L3ASTD"]
        r = interception(offers + [{**twice[0], "fulfillment": "FBM", "price_cents": 999}],
                         monthly_units=10_000, buy_box_cents=bb, margin_band=BAND, allocate=True)
        self.assertEqual(r["n_competitive"], 8)


class TestShapes(unittest.TestCase):
    def test_no_competitors(self):
        # Only a slow seller and an out-of-band one: N = 0, flagged, never presented as a 1/1 win.
        offers = [offer("F", 1000, "FBM", rev=40_000, dominant=1), offer("P", 2000, rev=10_000)]
        r = interception(offers, monthly_units=100, buy_box_cents=1000, margin_band=BAND)
        self.assertEqual(r["n_competitive"], 0)
        self.assertTrue(r["waterfall_b"][1]["no_competitors"])
        self.assertEqual(r["sales_now_cents"], 100_000)
        self.assertIn("nobody is selling this fast right now", r["notes"])
        additive(self, r)

    def test_brand_already_selling(self):
        # The brand holds 60% today. 1/(N+1) = 50% is below that, so "now" adds nothing and the
        # one reseller's removal carries the rest. The brand is never counted in N.
        offers = [offer("BRAND", 1000, seat="brand_own", rev=60_000, dominant=1),
                  offer("R1", 1000, rev=40_000)]
        r = interception(offers, monthly_units=100, buy_box_cents=1000, margin_band=BAND)
        self.assertEqual(r["n_competitive"], 1)
        b = {s["kind"]: s for s in r["waterfall_b"]}
        self.assertEqual(b["today"]["sales_cents"], 60_000)
        self.assertEqual(b["now"]["sales_cents"], 0)
        self.assertEqual(b["removed"]["sales_cents"], 40_000)
        self.assertEqual(r["waterfall_a"][-1]["sales_cents"], 60_000)
        additive(self, r)

    def test_unknown_stock_counts_and_is_flagged(self):
        offers = [offer("A", 1000, dominant=1, stock=None), offer("B", 1000, stock=0),
                  offer("C", 1010, stock="50+")]                   # a worker's string, coerced
        r = interception(offers, monthly_units=10, buy_box_cents=1000, margin_band=BAND)
        self.assertEqual(r["competitive"], ["A", "C"])
        self.assertEqual(r["stock_unknown"], ["A"])

    def test_strings_are_coerced_at_the_boundary(self):
        offers = [offer("A", "1000", dominant="1", rev="500"), offer("B", "1020", "fba", rev="500")]
        r = interception(offers, monthly_units="10", buy_box_cents="1000", margin_band=BAND)
        self.assertEqual(r["n_competitive"], 2)
        additive(self, r)


class TestWeighted(unittest.TestCase):
    """Sean 2026-09-22: FBA first, lowest price second. Even 1/(N+1) is the floor; weighted is above."""

    def test_equal_prices_weighted_equals_even(self):
        r = interception(hibiclens_skin_cleanser(), monthly_units=30_000, buy_box_cents=973,
                         margin_band=BAND)
        self.assertEqual(r["weighted_sales_now_cents"], r["sales_now_cents"])
        self.assertEqual(r["margin_lead"], "low")                         # lead with 20%

    def test_brand_at_band_bottom_beats_the_even_split(self):
        # Brand at $10.00 (band bottom); one rival at $10.00 weighs 1, one at the top ($10.25) 0.5.
        offers = [offer("A", 1000, dominant=1), offer("B", 1025)]
        r = interception(offers, monthly_units=100, buy_box_cents=1000, margin_band=BAND)
        self.assertEqual(r["sales_now_cents"], round(100_000 / 3))        # even floor
        self.assertEqual(r["weighted_sales_now_cents"], round(100_000 / 2.5))
        self.assertGreater(r["weighted_sales_now_cents"], r["sales_now_cents"])
        additive(self, r)

    def test_amazon_keeps_it_unless_undercut(self):
        offers = [offer("ATVPDKIKX0DER", 2620, "AMAZON", seat="amazon_1p", dominant=1),
                  offer("R1", 2620), offer("R2", 2620)]
        at_band = interception(offers, monthly_units=10_000, buy_box_cents=2620, margin_band=BAND)
        self.assertEqual(at_band["weighted_sales_now_cents"], 0)          # near zero at Amazon's price
        w = [s["weighted_sales_cents"] for s in at_band["waterfall_b"] if s["kind"] == "removed"]
        self.assertEqual(w, [0, 0, 26_200_000])                           # all of it lands when Amazon goes
        self.assertTrue(any("under it" in n for n in at_band["notes"]))
        additive(self, at_band)
        # 10% under Amazon ($23.58): the brand competes, and the step is still an upper bound.
        under = interception(offers, monthly_units=10_000, buy_box_cents=2620, margin_band=BAND,
                             brand_price_cents=2358)
        self.assertGreater(under["weighted_sales_now_cents"], 0)
        self.assertTrue(under["waterfall_b"][1]["upper_bound"])
        additive(self, under)


class TestFulfilmentOutranksPrice(unittest.TestCase):
    """Sean, 2026-09-22: fulfilment/Prime is the gate, price is only the second thing."""

    def _n(self, fbm_prime):
        o = [offer("H", 1000, dominant=1, rev=1_000_000), offer("A", 1010, rev=1_000_000),
             {**offer("M", 990, "FBM", rev=500_000), "prime": fbm_prime}]
        return interception(o, monthly_units=1000, buy_box_cents=1000, margin_band=BAND)

    def test_cheaper_fbm_without_prime_does_not_compete(self):
        r = self._n(None)
        self.assertEqual(r["n_competitive"], 2)
        additive(self, r)

    def test_fbm_with_prime_competes(self):
        r = self._n(True)
        self.assertEqual(r["n_competitive"], 3)
        additive(self, r)


class TestAbsent(unittest.TestCase):
    def test_unread_is_not_empty(self):
        unread = interception(None, monthly_units=100, buy_box_cents=1000, margin_band=BAND)
        empty = interception([], monthly_units=100, buy_box_cents=1000, margin_band=BAND)
        self.assertFalse(unread["read"])
        self.assertIsNone(unread["waterfall_a"])
        self.assertIsNone(unread["n_competitive"])
        self.assertTrue(empty["read"])
        self.assertEqual(empty["n_competitive"], 0)

    def test_missing_units_give_unknowns_not_zeros(self):
        offers = [offer("A", 1000, dominant=1, rev=500)]
        r = interception(offers, monthly_units=None, buy_box_cents=1000, margin_band=BAND)
        self.assertEqual(r["n_competitive"], 1)                    # N does not need units
        self.assertIsNone(r["listing_revenue_cents"])
        self.assertIsNone(r["waterfall_a"][0]["sales_cents"])
        self.assertIsNone(r["waterfall_a"][-1]["sales_cents"])
        self.assertIsNone(r["waterfall_b"])
        self.assertIsNone(r["sales_now_cents"])

    def test_missing_seller_revenue_is_unknown(self):
        offers = [offer("A", 1000, dominant=1, rev=None), offer("B", 1000, rev=500)]
        r = interception(offers, monthly_units=100, buy_box_cents=1000, margin_band=BAND)
        a = {s["kind"]: s["sales_cents"] for s in r["waterfall_a"]}
        self.assertIsNone(a["other_sellers"])
        self.assertIsNone(a["unassigned"])

    def test_no_band_means_unknown_margin_not_twenty_percent(self):
        r = interception(hibiclens_skin_cleanser(), monthly_units=30_000, buy_box_cents=973,
                         margin_band=None)
        self.assertIsNone(r["waterfall_b"][1]["margin_mid_cents"])
        self.assertIsNotNone(r["waterfall_b"][1]["sales_cents"])

    def test_live_band_is_the_decision(self):
        # Raises (fails this test) when ~/reroute-os/definitions.py cannot be read.
        self.assertEqual(margin_band(), BAND)


if __name__ == "__main__":
    unittest.main()
