"""Unit tests for the §6 cores. Run: `make test` (or `python3 -m unittest discover -s core -t .`)."""
from __future__ import annotations

import unittest
from pathlib import Path

from core.buybox import (BUY_BOX_SHARE, Fulfillment, Offer, buy_box_shares, estimate_monthly_volume,
                         find_dominant, inventory_estimate, listing_value, seasonality_label,
                         seller_value)
from core.classification import (ClaimStatus, SellerFacts, classify_listing, classify_seller,
                                 detect_falling_off, detect_inventory_surge, infer_awareness,
                                 is_bundle, rank_leads, score_brand)


def fba(sid, price, stock=None):
    return Offer(sid, price, Fulfillment.FBA, stock=stock)


def fbm(sid, price, stock=None):
    return Offer(sid, price, Fulfillment.FBM, stock=stock)


class TestDominance(unittest.TestCase):
    def test_lowest_fba_alone_in_band_is_dominant(self):
        offers = [fba("A", 2000), fba("B", 2400), fbm("C", 1900)]
        r = buy_box_shares(offers)
        self.assertEqual(r.dominant, ["A"])
        self.assertEqual(r.method, "dominant")
        self.assertAlmostEqual(r.shares["A"], BUY_BOX_SHARE)
        self.assertEqual(r.buy_box_price, 2000)

    def test_cheaper_fbm_does_not_take_the_buy_box(self):
        # An FBM seller undercutting on price is still not dominant — dominance requires FBA.
        r = buy_box_shares([fba("A", 2000), fbm("C", 1500)])
        self.assertEqual(r.dominant, ["A"])
        self.assertGreater(r.shares["A"], r.shares["C"])

    def test_rotation_band_is_two_and_a_half_percent(self):
        # 2000 -> ceiling 2050. 2049 rotates, 2051 does not.
        inside, _ = find_dominant([fba("A", 2000), fba("B", 2049)])
        self.assertEqual({o.seller_id for o in inside}, {"A", "B"})
        outside, _ = find_dominant([fba("A", 2000), fba("B", 2051)])
        self.assertEqual([o.seller_id for o in outside], ["A"])

    def test_rotating_band_splits_the_ninety_percent(self):
        r = buy_box_shares([fba("A", 2000), fba("B", 2040)])
        self.assertEqual(r.method, "rotating")
        self.assertAlmostEqual(r.shares["A"], BUY_BOX_SHARE / 2)
        self.assertAlmostEqual(r.shares["B"], BUY_BOX_SHARE / 2)

    def test_strict_policy_means_a_tie_has_no_dominant(self):
        r = buy_box_shares([fba("A", 2000), fba("B", 2040)], policy="strict")
        self.assertEqual(r.method, "no_dominant")
        self.assertAlmostEqual(r.shares["A"], 1 / 3)      # 1/(n+1), n=2

    def test_no_fba_uses_one_over_n_plus_one(self):
        r = buy_box_shares([fbm("A", 2000), fbm("B", 2100), fbm("C", 2200)])
        self.assertEqual(r.method, "no_dominant")
        for sid in "ABC":
            self.assertAlmostEqual(r.shares[sid], 0.25)   # 1/(3+1)
        self.assertAlmostEqual(sum(r.shares.values()), 0.75)  # the brand's own future seat is the 4th

    def test_amazon_retail_competes_as_fba(self):
        r = buy_box_shares([Offer("AMZ", 2000, Fulfillment.AMAZON), fba("A", 2100)])
        self.assertEqual(r.dominant, ["AMZ"])

    def test_no_offers(self):
        r = buy_box_shares([])
        self.assertEqual(r.method, "no_offers")
        self.assertEqual(r.shares, {})


class TestRemainderDistribution(unittest.TestCase):
    def test_sixty_dollar_offer_on_a_twenty_dollar_listing_gets_nothing(self):
        r = buy_box_shares([fba("A", 2000), fbm("FAR", 6000), fbm("NEAR", 2100)])
        self.assertEqual(r.shares.get("FAR", 0.0), 0.0)
        self.assertGreater(r.shares["NEAR"], 0.0)

    def test_shares_never_exceed_one(self):
        r = buy_box_shares([fba("A", 2000), fbm("B", 2010), fbm("C", 2020), fbm("D", 2030)])
        self.assertLessEqual(sum(r.shares.values()), 1.0 + 1e-9)
        self.assertAlmostEqual(sum(r.shares.values()), 1.0)

    def test_remainder_splits_between_equally_close_offers(self):
        r = buy_box_shares([fba("A", 2000), fbm("B", 2200), fbm("C", 2200)])
        self.assertAlmostEqual(r.shares["B"], r.shares["C"])
        self.assertAlmostEqual(r.shares["B"] + r.shares["C"], 0.10)


class TestVolumeAndMoney(unittest.TestCase):
    def test_volume_source_precedence(self):
        self.assertEqual(estimate_monthly_volume(monthly_sold=300, drops_30=100), (300, "keepa.monthlySold"))
        self.assertEqual(estimate_monthly_volume(drops_30=140), (140, "drops30"))
        self.assertEqual(estimate_monthly_volume(drops_90=300), (100, "drops90/3"))
        self.assertEqual(estimate_monthly_volume(), (0, "unknown"))

    def test_listing_value_applies_fifteen_percent_margin(self):
        v = listing_value(100, 2495)
        self.assertEqual(v["revenue_cents"], 249_500)
        self.assertEqual(v["profit_cents"], 37_425)

    def test_reseller_held_excludes_the_brands_own_seller(self):
        r = buy_box_shares([fba("BRAND", 2000), fba("RESELLER", 2010)])
        v = seller_value(r, 1000, own_seller_ids=["BRAND"])
        self.assertAlmostEqual(v["reseller_held_share"], BUY_BOX_SHARE / 2)
        self.assertEqual(v["reseller_held_units"], 450)

    def test_inventory_cover(self):
        est = inventory_estimate(fba("A", 2000, stock=200), 400, 0.9, velocity_decay=1.0)
        self.assertAlmostEqual(est["sell_through_per_week"], 82.85, places=1)
        self.assertAlmostEqual(est["weeks_of_cover"], 2.4, places=1)

    def test_inventory_unknown_when_stock_missing(self):
        self.assertIsNone(inventory_estimate(fba("A", 2000), 400, 0.9)["weeks_of_cover"])

    def test_seasonality(self):
        self.assertEqual(seasonality_label([100] * 12), "steady")
        self.assertEqual(seasonality_label([10, 10, 10, 10, 10, 400]), "seasonal:peak-m6")
        self.assertEqual(seasonality_label([1, 2, 3]), "insufficient-history")
        self.assertEqual(seasonality_label([0] * 8), "no-sales")


class TestSellerClassification(unittest.TestCase):
    def setUp(self):
        self.result = buy_box_shares([fba("RESELLER", 2000), fba("BRAND", 2500)])

    def test_unauthorized_is_the_default(self):
        c = classify_seller(SellerFacts("RESELLER", offers=[fba("RESELLER", 2000, stock=50)]),
                            self.result, authorized_ids=[], brand_own_ids=["BRAND"])
        self.assertEqual(c["type"], "unauthorized")
        self.assertFalse(c["authorized"])
        self.assertTrue(c["dominant"])
        self.assertEqual(c["fulfillment"], "FBA")
        self.assertEqual(c["inventory"], 50)

    def test_brand_own_and_authorized_and_amazon(self):
        own = classify_seller(SellerFacts("BRAND"), self.result, brand_own_ids=["BRAND"])
        auth = classify_seller(SellerFacts("R2"), self.result, authorized_ids=["R2"])
        amz = classify_seller(SellerFacts("ATVPDKIKX0DER"), self.result)
        self.assertEqual((own["type"], auth["type"], amz["type"]),
                         ("brand_own", "authorized", "amazon_1p"))
        self.assertTrue(all(c["authorized"] for c in (own, auth, amz)))

    def test_claim_status_passes_through(self):
        c = classify_seller(SellerFacts("R", claim_status=ClaimStatus.FILED), self.result)
        self.assertEqual(c["claim_status"], "filed")


class TestSignals(unittest.TestCase):
    def test_inventory_surge(self):
        self.assertTrue(detect_inventory_surge([10, 12, 11, 40])["surge"])
        self.assertFalse(detect_inventory_surge([10, 12, 11, 13])["surge"])
        self.assertFalse(detect_inventory_surge([10, 12])["surge"])
        self.assertTrue(detect_inventory_surge([0, 0, 0, 25])["surge"])

    def test_falling_off_declining_vs_overdue(self):
        declining = detect_falling_off([100, 90, 30, 10], days_since_wind_down_start=90)
        self.assertEqual(declining["status"], "declining")
        self.assertFalse(declining["escalate"])

        overdue = detect_falling_off([100, 100, 105, 110], days_since_wind_down_start=90)
        self.assertEqual(overdue["status"], "overdue_still_selling")
        self.assertTrue(overdue["escalate"])

    def test_not_winding_down(self):
        self.assertEqual(detect_falling_off([100, 90], None)["status"], "not_winding_down")


class TestListingClassification(unittest.TestCase):
    def test_imd_kit_is_a_bundle(self):
        self.assertTrue(is_bundle("IMD Tattoo Aftercare Kit — Pre Care, Post Care Patch, Daily Care"))
        self.assertFalse(is_bundle("IMD Daily Care Balm 2oz"))

    def test_duplicate_detection_prefers_the_higher_volume_listing(self):
        strong = {"asin": "A1", "sku": "IMD-DAILY", "monthly_units": 800, "title": "Daily Care Balm"}
        weak = {"asin": "A2", "sku": "IMD-DAILY", "monthly_units": 40, "title": "Daily Care Balm"}
        c = classify_listing(weak, [strong])
        self.assertEqual(c["type"], "duplicate")
        self.assertEqual(c["duplicate_of"], "A1")
        self.assertFalse(c["keep_anyway"])

    def test_high_volume_duplicate_is_kept(self):
        strong = {"asin": "A1", "sku": "S", "monthly_units": 800, "title": "Balm"}
        weak = {"asin": "A2", "sku": "S", "monthly_units": 400, "title": "Balm"}
        self.assertTrue(classify_listing(weak, [strong])["keep_anyway"])

    def test_bundle_is_never_reclassified_as_duplicate(self):
        strong = {"asin": "A1", "sku": "S", "monthly_units": 800, "title": "Balm"}
        kit = {"asin": "A2", "sku": "S", "monthly_units": 10, "title": "Aftercare Kit"}
        self.assertEqual(classify_listing(kit, [strong])["type"], "bundle")


class TestLeadScoring(unittest.TestCase):
    def test_awareness_inference(self):
        self.assertEqual(infer_awareness(seller_count=2, brand_sells_itself=True,
                                         amazon_1p_present=False, unauthorized_count=0), "high")
        self.assertEqual(infer_awareness(seller_count=9, brand_sells_itself=True,
                                         amazon_1p_present=True, unauthorized_count=6), "average")
        self.assertEqual(infer_awareness(seller_count=9, brand_sells_itself=False,
                                         amazon_1p_present=True, unauthorized_count=6), "some")
        self.assertEqual(infer_awareness(seller_count=9, brand_sells_itself=False,
                                         amazon_1p_present=False, unauthorized_count=6), "low")

    def test_icp_with_low_awareness_is_the_best_deal(self):
        s = score_brand(monthly_revenue_cents=300_000_00, awareness="low")
        self.assertEqual((s["tier"], s["play"], s["priority"]), ("I1", "best_deal", 1))

    def test_high_awareness_gets_the_monitoring_pitch(self):
        self.assertEqual(score_brand(monthly_revenue_cents=300_000_00, awareness="high")["play"],
                         "monitoring_pitch")

    def test_small_and_unaware_is_avoided(self):
        s = score_brand(monthly_revenue_cents=20_000_00, awareness="low")
        self.assertEqual((s["tier"], s["play"]), ("L1", "avoid"))

    def test_enterprise_band(self):
        self.assertEqual(score_brand(monthly_revenue_cents=5_000_000_00, awareness="some")["band"],
                         "enterprise")

    def test_ranking_puts_best_deals_first(self):
        ranked = rank_leads([
            {"brand": "Small", "monthly_revenue_cents": 10_000_00, "seller_count": 5,
             "brand_sells_itself": False, "amazon_1p_present": False, "unauthorized_count": 5},
            {"brand": "Target", "monthly_revenue_cents": 400_000_00, "seller_count": 8,
             "brand_sells_itself": False, "amazon_1p_present": False, "unauthorized_count": 7},
            {"brand": "Tight", "monthly_revenue_cents": 500_000_00, "seller_count": 1,
             "brand_sells_itself": True, "amazon_1p_present": False, "unauthorized_count": 0},
        ])
        self.assertEqual(ranked[0]["brand"], "Target")
        self.assertEqual(ranked[0]["play"], "best_deal")
        self.assertEqual(ranked[-1]["brand"], "Small")


if __name__ == "__main__":
    unittest.main(verbosity=2)


class KeepaBucketLockTest(unittest.TestCase):
    """One writer at a time on the 20 tok/min bucket, enforced by flock.

    The failure this guards is not a crash — it is two consumers each sleeping on an empty bucket
    while a backup timer reports green, which has already cost ~19h of a 35-day job here.
    """

    def setUp(self):
        import tempfile
        from core import keepa_bucket
        self.kb = keepa_bucket
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self._real = keepa_bucket.LOCKFILE
        keepa_bucket.LOCKFILE = Path(self.tmp.name) / "bucket.lock"
        self.addCleanup(lambda: setattr(keepa_bucket, "LOCKFILE", self._real))

    def test_a_second_holder_is_refused_not_queued(self):
        with self.kb.hold("harvest"):
            with self.assertRaises(self.kb.BucketBusy):
                with self.kb.hold("economics_pass"):
                    self.fail("two consumers must never hold the bucket at once")

    def test_the_refusal_names_who_is_holding_it(self):
        """An error that does not say who holds it sends someone hunting through systemctl."""
        with self.kb.hold("reseller_pass (harvest)"):
            with self.assertRaises(self.kb.BucketBusy) as cm:
                with self.kb.hold("name_sellers"):
                    pass
        self.assertIn("reseller_pass (harvest)", str(cm.exception))

    def test_the_lock_is_free_again_after_a_normal_exit(self):
        with self.kb.hold("first"):
            pass
        with self.kb.hold("second"):
            pass

    def test_the_lock_is_free_again_after_an_exception(self):
        """A crashed job must not leave a lock nobody can clear — that is how locking gets
        disabled. flock is released by the kernel when the fd closes, however the block exits."""
        with self.assertRaises(ZeroDivisionError):
            with self.kb.hold("crasher"):
                1 / 0
        with self.kb.hold("after the crash"):
            pass

    def test_waiting_gives_up_with_a_useful_error(self):
        with self.kb.hold("harvest"):
            with self.assertRaises(self.kb.BucketBusy) as cm:
                with self.kb.hold("name_sellers", wait=True, poll_s=0.01, timeout_s=0.05):
                    pass
        self.assertIn("harvest", str(cm.exception))

    def test_the_lockfile_records_the_last_holder_after_release(self):
        with self.kb.hold("name_sellers"):
            pass
        text = self.kb.LOCKFILE.read_text()
        self.assertIn("name_sellers", text)
        self.assertIn("(free)", text)


class ShifterCountryTagTest(unittest.TestCase):
    """An untagged Shifter username exits wherever the pool puts it.

    Measured 2026-08-14 on one credential: `-sid-rr0` landed on Comcast US and `-sid-rr1` on TE-AS
    Egypt. Both connect, both return 200, and Amazon answers a non-US address with a different
    storefront — so the lane records a successful fetch of the wrong site. These tests exist
    because that failure is invisible downstream: there is no wall, no error and no short body.
    """

    def setUp(self):
        from core import exits
        self.exits = exits
        self.base = "http://customer-abcd12:s3cret@p.shifter.io:443"

    def test_country_is_applied_to_the_username(self):
        got = self.exits.tag_shifter(self.base)
        self.assertEqual(got, "http://customer-abcd12-country-us:s3cret@p.shifter.io:443")

    def test_session_id_follows_the_country(self):
        got = self.exits.tag_shifter(self.base, sid="rr3")
        self.assertEqual(got, "http://customer-abcd12-country-us-sid-rr3:s3cret@p.shifter.io:443")

    def test_password_and_host_are_untouched(self):
        """The password may contain ':' and '@'; only the username is rewritten."""
        base = "http://user:p@ss:word@p.shifter.io:443"
        got = self.exits.tag_shifter(base, sid="rr0")
        self.assertTrue(got.endswith(":p@ss:word@p.shifter.io:443"))
        self.assertIn("user-country-us-sid-rr0", got)

    def test_an_already_tagged_credential_is_not_double_tagged(self):
        """Two country suffixes are refused at CONNECT with a 400, so this must be idempotent."""
        pre = "http://customer-abcd12-country-gb:s3cret@p.shifter.io:443"
        got = self.exits.tag_shifter(pre, sid="rr1")
        self.assertEqual(got.count("-country-"), 1)
        self.assertIn("-country-gb-sid-rr1", got)

    def test_empty_proxy_stays_empty(self):
        self.assertEqual(self.exits.tag_shifter(""), "")

    def test_every_from_env_shifter_lane_pins_the_country(self):
        """The regression this guards: four lanes in four countries, all reporting success."""
        import os
        os.environ["SHIFTER_PROXY"] = self.base
        try:
            pool = self.exits.from_env()
        finally:
            del os.environ["SHIFTER_PROXY"]
        res = [e for e in pool if e.kind == "residential"]
        self.assertEqual(len(res), 4)
        for e in res:
            self.assertIn("-country-us", e.proxy)
        self.assertEqual(len({e.proxy for e in res}), 4, "each lane needs its own sticky session")
