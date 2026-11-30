"""Tests for lane routing.

The failover surface had zero tests while the analysis layer had 377, which is backwards: a bug in
a parser produces a wrong number that a reconciliation catches, and a bug here produces silence.
Every case below is a way automatic handoff could hide a failure instead of surviving one.
"""
from __future__ import annotations

import importlib
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock


class Base(unittest.TestCase):
    """Shared fixture only. Subclasses inherit setUp, NOT each other's tests."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["REROUTE_GOVERNOR_DB"] = str(Path(self.tmp.name) / "governor.db")
        os.environ["REROUTE_METRICS"] = "off"          # never emit from a test run
        from core import governor, metrics, supervisor
        importlib.reload(metrics)          # ENABLED is read at import, so the switch needs this
        importlib.reload(governor)
        self.s = importlib.reload(supervisor)
        # The governor paces the box's address at 3-4 SECONDS between requests, which is correct in
        # production and would make this file take minutes. Its own behaviour is covered by
        # core/test_governor.py; here we only care that the supervisor consults it, which
        # test_admission_asks_the_governor_before_leaving_our_address asserts directly.
        self._gov = mock.patch.object(self.s.governor, "wait", return_value=True)
        self.gov_wait = self._gov.start()
        self.addCleanup(self._gov.stop)

    def tearDown(self):
        os.environ.pop("REROUTE_GOVERNOR_DB", None)
        os.environ.pop("REROUTE_METRICS", None)
        self.tmp.cleanup()

    def _feed(self, lane, fact, verdict, n=1, ms=500):
        for _ in range(n):
            self.s.Ticket(lane, fact, 0, "test").report(verdict, ms=ms)

    def _halt_all_but(self, fact, *keep):
        """Derived from the registry, never a hardcoded list.

        Written out by hand, every one of these tests breaks the day a lane is added -- which is
        the failure mode, not the lane. Two of them did exactly that.
        """
        for L in self.s.LANES.values():
            if L.lane in keep or fact not in L.facts:
                continue
            self.s.halt(L.lane, fact, "test", "isolate the lane under test")


class RoutingCase(Base):
    # ── capability is enforcement, not documentation ─────────────────────────────────────────
    def test_a_lane_that_measured_zero_can_never_be_picked(self):
        """/dp/ strips units 0/5. docs said so; now the router cannot do it.

        Every other lane for units is halted, so dp_direct is the ONLY thing left and the router
        still refuses. That is the difference between a preference and enforcement.
        """
        self._halt_all_but("units", "dp_direct")
        d = self.s.pick("units", allow_cost=3, allow_degraded=True)
        self.assertIsNone(d.lane, "dp_direct was selected for a fact it measured 0/5 on")
        self.assertIn("dp_direct", [L.lane for L in self.s.LANES.values()])

    def test_every_declared_fidelity_is_a_proportion_or_explicitly_unmeasured(self):
        for L in self.s.LANES.values():
            for fact, fid in L.facts.items():
                if fid is self.s.UNMEASURED:
                    self.assertTrue(L.note, f"{L.lane}.{fact} is UNMEASURED and says nothing "
                                            f"about why; an unproven lane must carry its reason")
                    continue
                self.assertGreaterEqual(fid, 0.0)
                self.assertLessEqual(fid, 1.0, f"{L.lane}.{fact} fidelity above 1.0")

    # ── refusing is a first-class outcome ────────────────────────────────────────────────────
    def test_benching_the_only_lane_refuses_rather_than_substituting(self):
        """history_90d is genuinely exclusive to Keepa. The answer is None, never a lookalike."""
        self.s.halt("keepa", "history_90d", "test", "simulate loss")
        d = self.s.pick("history_90d", allow_cost=3)
        self.assertIsNone(d.lane)
        self.assertTrue(d.exclusive, "losing an exclusive fact must be flagged as exclusive")
        self.assertEqual(d.code, "all_benched")

    def test_an_unknown_fact_refuses_with_a_reason_not_a_guess(self):
        d = self.s.pick("phone_number", allow_cost=3)
        self.assertIsNone(d.lane)
        self.assertEqual(d.code, "no_lane")

    def test_cost_gate_names_what_it_priced_out(self):
        """A refusal the caller cannot explain is indistinguishable from 'no data exists'."""
        d = self.s.pick("history_90d", allow_cost=0)
        self.assertIsNone(d.lane)
        self.assertEqual(d.code, "cost_gate")
        self.assertIn("keepa", d.gated)

    def test_free_lanes_outrank_paid_ones_even_when_the_paid_one_is_perfect(self):
        """Keepa is 1.0 on units and free lanes are 0.88. Spending a token there is the waste."""
        d = self.s.pick("units", allow_cost=3)
        self.assertNotEqual(d.lane, "keepa")
        self.assertEqual(self.s.LANES[d.lane].cost, 0)

    # ── the safety rails ─────────────────────────────────────────────────────────────────────
    def test_degradation_is_measured_against_the_best_lane_that_exists(self):
        """A bench must not be able to redefine full fidelity downward.

        brand_search reads units at 0.38. With everything better benched it is still 0.38 of the
        best lane that EXISTS, so it stays below the floor and is refused, rather than being
        promoted to '100% of what is up'.
        """
        self._halt_all_but("units", "brand_search")
        d = self.s.pick("units", allow_cost=3)
        self.assertIsNone(d.lane)
        self.assertEqual(d.code, "degraded_only")
        d2 = self.s.pick("units", allow_cost=3, allow_degraded=True)
        self.assertEqual(d2.lane, "brand_search")
        self.assertAlmostEqual(d2.degraded, 0.38, places=2)

    def test_a_fallback_reading_is_identifiable_afterwards(self):
        def fn(lane, key):
            return ("badge", 1234, 100) if lane == "asin_search" else ("wall", None, 100)
        self.s.halt("jina_dp", "units", "test", "force the handoff")
        out = self.s.attempt("units", "B01TESTASIN", fn, allow_cost=0)
        self.assertEqual(out.served_by, "asin_search")
        self.assertEqual(out.value, 1234)
        self.assertTrue(out.degraded is None or out.degraded < 1.0)

    def test_halt_requires_a_person_and_a_reason(self):
        """Two organisations here are already suspended. A nameless revive produces the third."""
        with self.assertRaises(ValueError):
            self.s.halt("keepa", "units", "", "because")
        with self.assertRaises(ValueError):
            self.s.revive("keepa", "units", "sean", "")

    def test_revive_lands_in_probation_never_straight_back_to_primary(self):
        self.s.halt("jina_dp", "units", "test", "x")
        self.s.revive("jina_dp", "units", "test", "x")
        self._feed("asin_search", "units", "badge", n=self.s.MIN_EVIDENCE + 2)
        d = self.s.pick("units", allow_cost=0)
        self.assertEqual(d.lane, "asin_search",
                         "a just-revived lane outranked a proven one")

    def test_no_automation_path_can_lift_a_halt(self):
        """report() must never move a halted lane. Only revive() can, and it needs a name."""
        self.s.halt("jina_dp", "units", "test", "structural")
        for _ in range(self.s.PROBE_N * 3):
            state = self.s.Ticket("jina_dp", "units", 0, "t").report("badge", ms=10)
        self.assertEqual(state, "halted")


class UnmeasuredCase(Base):
    """UNMEASURED is a third state, and collapsing it into 0.0 or into a guess loses information.

    unwrangle is the live example: 8 attempts, none of them on an ASIN known to publish a figure,
    so there is no denominator. Declaring a number would be inventing one; declaring 0.0 would say
    it was measured and found useless, which is false and would delete a working lane.
    """

    def test_an_unmeasured_lane_is_selectable(self):
        self._halt_all_but("units", "unwrangle")
        d = self.s.pick("units", allow_cost=3)
        self.assertEqual(d.lane, "unwrangle")
        self.assertTrue(d.unmeasured, "an unproven reading was not flagged as unproven")

    def test_an_unmeasured_lane_never_outranks_a_measured_one(self):
        """Even with a perfect recent record. Good luck is not a fidelity measurement."""
        self._feed("unwrangle", "units", "badge", n=self.s.WINDOW, ms=10)
        self._feed("crawlbase", "units", "badge", n=self.s.MIN_EVIDENCE, ms=4000)
        d = self.s.pick("units", allow_cost=2, tried=("jina_dp", "asin_search", "brand_search"))
        self.assertNotEqual(d.lane, "unwrangle",
                            "a lane with no measured capability became the primary on form alone")

    def test_an_unmeasured_lane_does_not_move_the_fidelity_bar(self):
        """It must not raise the denominator (making good lanes look degraded) or lower it."""
        with_it = self.s.pick("units", allow_cost=3)
        LANES = self.s.LANES
        self.assertIsNone(LANES["unwrangle"].facts["units"])
        self.assertEqual(with_it.lane, "jina_dp")
        self.assertAlmostEqual(with_it.degraded, 0.875, places=3)

    def test_measured_zero_and_unmeasured_are_not_the_same_thing(self):
        self.assertEqual(self.s.LANES["dp_direct"].facts["units"], 0.0)
        self.assertIs(self.s.LANES["unwrangle"].facts["units"], self.s.UNMEASURED)
        # dp_direct stays unselectable even when every other lane is gone; unwrangle does not.
        self._halt_all_but("units", "dp_direct")
        self.assertIsNone(self.s.pick("units", allow_cost=3, allow_degraded=True).lane)


class VerdictCase(unittest.TestCase):
    """The three-bucket split is the whole abstraction. If it is wrong, everything else is."""

    def setUp(self):
        from core import supervisor
        self.s = supervisor

    def test_the_three_buckets_do_not_overlap(self):
        self.assertFalse(self.s.ANSWER & self.s.OURS)
        self.assertFalse(self.s.ANSWER & self.s.THEIRS)
        self.assertFalse(self.s.OURS & self.s.THEIRS)

    def test_incomplete_is_our_problem_not_a_rate_signal(self):
        """A skeleton page is our fetch failing. Calling it a refusal backs a healthy lane off.

        This is the same distinction that made `incomplete` a separate exit code in core/exits.py,
        restated where it now drives backoff.
        """
        self.assertEqual(self.s.klass("incomplete"), "ours")
        self.assertNotEqual(self.s.klass("incomplete"), "theirs")

    def test_live_no_badge_is_an_answer_not_a_failure(self):
        """80% of listings publish no badge. Treating that as a miss re-reads them forever."""
        self.assertEqual(self.s.klass("live_no_badge"), "answer")
        self.assertNotIn("live_no_badge", self.s.RETRY_ON)

    def test_an_unknown_verdict_is_blamed_on_us(self):
        """Blaming the target for a verdict we do not recognise would back off a working lane."""
        self.assertEqual(self.s.klass("some_new_thing"), "ours")


class HealthCase(Base):
    def test_refusals_bench_the_lane_and_the_bench_survives_the_process(self):
        for _ in range(self.s.STRIKES_TO_BENCH):
            state = self.s.Ticket("jina_dp", "units", 0, "t").report("wall", ms=100)
        self.assertEqual(state, "benched")
        import importlib
        from core import supervisor
        fresh = importlib.reload(supervisor)      # a new process reads the same opinion
        d = fresh.pick("units", allow_cost=0)
        self.assertNotEqual(d.lane, "jina_dp")

    def test_backoff_doubles_with_consecutive_refusals(self):
        t = self.s.Ticket("jina_dp", "units", 0, "t")
        for _ in range(self.s.STRIKES_TO_BENCH):
            t.report("wall", ms=100)
        s1 = self.s.snapshot()
        first = [h for h in s1["health"] if h["lane"] == "jina_dp"][0]["benched_for_s"]
        t.report("wall", ms=100)
        s2 = self.s.snapshot()
        second = [h for h in s2["health"] if h["lane"] == "jina_dp"][0]["benched_for_s"]
        self.assertGreater(second, first * 1.5, "backoff did not grow with repeated refusals")

    def test_our_own_failures_bench_far_more_slowly_than_theirs(self):
        for _ in range(self.s.STRIKES_TO_BENCH + 2):
            state = self.s.Ticket("jina_dp", "units", 0, "t").report("empty", ms=100)
        self.assertEqual(state, "live", "a handful of local errors benched a healthy lane")

    def test_an_interleaved_local_error_does_not_clear_a_refusal_streak(self):
        """Only an ANSWER clears it. Our own error says nothing about their willingness, so
        letting it reset the count would let a lane that refuses every other request never
        bench."""
        t = self.s.Ticket("crawlbase", "units", 0, "t")
        for v in ("wall", "empty", "wall", "empty", "wall"):
            state = t.report(v, ms=100)
        self.assertEqual(state, "benched")

    def test_one_good_result_clears_the_strike_count(self):
        t = self.s.Ticket("jina_dp", "units", 0, "t")
        t.report("wall", ms=100)
        t.report("wall", ms=100)
        t.report("badge", ms=100)
        t.report("wall", ms=100)
        self.assertEqual(self.s._health_for("jina_dp", "units")["strikes"], 1)

    def test_a_bench_expires_into_probation_not_into_primary(self):
        """Uses a VENDOR lane on purpose: it has no address, so the governor is not involved.

        Written against jina_dp, three walls also made the governor back the box's /dp/ endpoint
        off, pick() then skipped the lane as blocked, and the bench-expiry path under test never
        ran. The test would have failed for a reason that had nothing to do with what it asserts.
        """
        lane = "crawlbase"
        self.assertIsNone(self.s.LANES[lane].address, "this test needs an unaddressed lane")
        t = self.s.Ticket(lane, "units", 0, "t")
        for _ in range(self.s.STRIKES_TO_BENCH):
            t.report("wall", ms=100)
        db = self.s._db()
        db.execute("UPDATE lane_health SET until=? WHERE lane=? AND fact='units'",
                   (time.time() - 1, lane))
        db.commit(); db.close()
        self.s.pick("units", allow_cost=2)                    # the expiry happens inside pick()
        self.assertEqual(self.s._health_for(lane, "units")["state"], "probation")

    def test_probation_ends_only_after_a_run_of_clean_results(self):
        self.s.revive("jina_dp", "units", "test", "x")
        for _ in range(self.s.PROBE_N - 1):
            self.s.Ticket("jina_dp", "units", 0, "t").report("badge", ms=100)
        self.assertEqual(self.s._health_for("jina_dp", "units")["state"], "probation")
        self.s.Ticket("jina_dp", "units", 0, "t").report("badge", ms=100)
        self.assertEqual(self.s._health_for("jina_dp", "units")["state"], "live")

    def test_a_score_is_not_computed_from_a_single_sample(self):
        """One lucky result must not promote a lane above one with a measured record."""
        self.assertEqual(self.s.score({"win": "a", "ms_avg": 10}), 0.0)
        self.assertGreater(self.s.score({"win": "a" * self.s.MIN_EVIDENCE, "ms_avg": 1000}), 0.0)

    def test_a_fast_error_cannot_outrank_a_slow_answer(self):
        """Latency is floored, so 'failed in 3ms' does not read as blazing throughput."""
        fast_fail = self.s.score({"win": "o" * 20, "ms_avg": 3})
        slow_good = self.s.score({"win": "a" * 20, "ms_avg": 4000})
        self.assertGreater(slow_good, fast_fail)


class GovernorVisibilityCase(Base):
    """A lane the governor is refusing must not read as healthy.

    One `wall` on the box's /dp/ endpoint backs the ADDRESS off for 30 minutes. This module only
    counts three strikes before benching, so it went on reporting `live` for a lane that could not
    leave the box at all -- a healthy-looking lane that nothing routes to, with no way from here to
    learn why. That is the same shape as a unit reporting `active` through rejected calls.
    """

    def setUp(self):
        super().setUp()
        self._gov.stop()                      # this case needs the REAL governor
        self.addCleanup(self._gov.start)
        for ep in (self.s.governor.EP_PRODUCT, self.s.governor.EP_SEARCH,
                   self.s.governor.EP_STOREFRONT):
            self.s.governor.PACE[ep] = 0.0

    def _back_off(self, endpoint):
        for _ in range(4):
            self.s.governor.signal("box", endpoint, "wall")

    def test_a_governor_backoff_is_reported_as_blocked_not_as_live(self):
        self._back_off(self.s.governor.EP_PRODUCT)
        h = [x for x in self.s.snapshot()["health"]
             if x["lane"] == "jina_dp" and x["fact"] == "units"]
        self.assertTrue(h, "jina_dp has no health row at all")
        self.assertEqual(h[0]["state"], "blocked")
        self.assertIn("backing off", h[0]["governor"])

    def test_a_blocked_lane_is_not_selected(self):
        """Picking it would burn one of max_lanes on a request admit() is certain to refuse."""
        self._back_off(self.s.governor.EP_PRODUCT)
        d = self.s.pick("units", allow_cost=0)
        self.assertNotEqual(d.lane, "jina_dp")
        self.assertIn("jina_dp", d.blocked)

    def test_losing_every_lane_to_the_governor_says_so(self):
        for ep in (self.s.governor.EP_PRODUCT, self.s.governor.EP_SEARCH):
            self._back_off(ep)
        d = self.s.pick("units", allow_cost=0)
        self.assertIsNone(d.lane)
        self.assertTrue(d.blocked, "the refusal did not name the lanes the governor is holding")
        self.assertIn("backing off", d.reason)


class SlotCase(Base):
    def test_concurrency_is_capped_across_processes_not_within_one(self):
        """brand_search returned HTTP 503 on everything at 4-way concurrency.

        Failover is exactly how you would otherwise cause that while routing around it, so the
        ceiling has to live in the database, not in a per-process semaphore.
        """
        held = []
        with self.s.admit("brand_search", "units") as a:
            self.assertIsNotNone(a)
            held.append(a)
            with self.s.admit("brand_search", "units") as b:
                self.assertIsNone(b, "brand_search handed out a second concurrent slot")
        with self.s.admit("brand_search", "units") as c:
            self.assertIsNotNone(c, "the slot was not released when the block exited")

    def test_admission_asks_the_governor_before_leaving_our_address(self):
        """Opting a lane in must wire it into the governor as a side effect.

        The governor sits in 1 of the 4 lanes named in its own origin incident because every lane
        had to remember to call it. One call site doing both is the whole migration strategy.
        """
        with self.s.admit("jina_dp", "units"):
            pass
        self.gov_wait.assert_called_with("box", self.s.governor.EP_PRODUCT)

    def test_a_vendor_proxied_lane_does_not_consume_our_address_budget(self):
        """Firecrawl exits its own pool, so charging it to our address would throttle us for free."""
        self.gov_wait.reset_mock()
        with self.s.admit("replit_fc", "brand_asins"):
            pass
        self.gov_wait.assert_not_called()

    def test_a_governor_refusal_is_a_refused_slot_not_an_exception(self):
        self.gov_wait.return_value = False
        with self.s.admit("jina_dp", "units") as t:
            self.assertIsNone(t)
        self.gov_wait.return_value = True
        with self.s.admit("jina_dp", "units") as t:
            self.assertIsNotNone(t, "the slot was not released after a governor refusal")

    def test_a_slot_is_released_even_when_the_caller_raises(self):
        with self.assertRaises(RuntimeError):
            with self.s.admit("brand_search", "units"):
                raise RuntimeError("the fetch blew up")
        with self.s.admit("brand_search", "units") as t:
            self.assertIsNotNone(t, "a crashed caller leaked its slot forever")

    def test_a_dead_holder_does_not_hold_a_slot_forever(self):
        """keepa_bucket had no expiry and blocked every other consumer for 22 minutes."""
        db = self.s._db()
        db.execute("INSERT INTO lane_slot(lane, slot, holder, fact, taken_at, expires_at) "
                   "VALUES ('brand_search', 0, 'ghost', 'units', ?, ?)",
                   (time.time() - 9999, time.time() - 1))
        db.commit(); db.close()
        with self.s.admit("brand_search", "units") as t:
            self.assertIsNotNone(t, "an expired slot was never reclaimed")

    def test_slots_are_handed_out_once_under_real_concurrency(self):
        got, lock = [], threading.Lock()

        def grab():
            with self.s.admit("jina_sp", "seller_name") as t:
                with lock:
                    got.append(t.slot if t else None)
                time.sleep(0.05)

        threads = [threading.Thread(target=grab) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        taken = [g for g in got if g is not None]
        self.assertLessEqual(len(taken), self.s.LANES["jina_sp"].max_conc)
        self.assertEqual(len(taken), len(set(taken)), "two callers were given the same slot")


class ChainCase(Base):
    def test_the_chain_stops_at_the_first_real_answer(self):
        calls = []

        def fn(lane, key):
            calls.append(lane)
            return ("badge", 42, 50)

        out = self.s.attempt("units", "B01TESTASIN", fn, allow_cost=0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(out.value, 42)

    def test_an_exception_in_the_caller_is_our_failure_not_the_end_of_the_run(self):
        seen = []

        def fn(lane, key):
            seen.append(lane)
            if len(seen) == 1:
                raise ConnectionResetError("socket died")
            return ("badge", 7, 50)

        out = self.s.attempt("units", "B01TESTASIN", fn, allow_cost=0)
        self.assertEqual(out.value, 7)
        self.assertEqual(len(seen), 2, "the chain gave up after one exception")

    def test_the_chain_never_calls_the_same_lane_twice(self):
        seen = []

        def fn(lane, key):
            seen.append(lane)
            return ("wall", None, 50)

        self.s.attempt("units", "B01TESTASIN", fn, allow_cost=0)
        self.assertEqual(len(seen), len(set(seen)))

    def test_exhausting_the_chain_reports_a_reason_rather_than_an_empty_result(self):
        """An unreadable listing and a broken estate must not look the same to the caller."""
        out = self.s.attempt("units", "B01TESTASIN", lambda l, k: ("wall", None, 10), allow_cost=0)
        self.assertIsNone(out.served_by)
        self.assertIn(out.refused, ("exhausted", "all_benched", "degraded_only"))
        self.assertTrue(out.tried)

    def test_a_listing_with_no_badge_is_an_answer_and_ends_the_chain(self):
        seen = []

        def fn(lane, key):
            seen.append(lane)
            return ("live_no_badge", None, 50)

        out = self.s.attempt("units", "B01TESTASIN", fn, allow_cost=0)
        self.assertEqual(len(seen), 1, "a listing that simply has no badge was re-read elsewhere")
        self.assertEqual(out.verdict, "live_no_badge")


class HandoffIsVisibleCase(Base):
    """Kill a lane deliberately and confirm the handoff is visible in ALL THREE places.

    A handoff that appears in none of them did not happen. Routing around a dead lane without
    saying so is how a broken lane stays broken, and it is the specific way automatic failover
    makes an estate worse rather than better.
    """

    def setUp(self):
        super().setUp()
        self.sent = []
        from core import metrics
        metrics.ENABLED = True
        metrics._sock = mock.Mock()
        metrics._sock.sendto.side_effect = lambda b, a: self.sent.append(b.decode())
        self.addCleanup(setattr, metrics, "ENABLED", False)

    def test_work_moves_and_every_surface_says_why(self):
        def fn(lane, key):
            return ("wall", None, 120) if lane == "jina_dp" else ("badge", 4200, 300)

        served = [self.s.attempt("units", f"B0TEST{i:04d}", fn, run="kill", allow_cost=0)
                  for i in range(6)]

        # 1. the work moved
        self.assertTrue(all(o.served_by and o.served_by != "jina_dp" for o in served),
                        f"work did not move: {[o.served_by for o in served]}")
        # 2. the persisted state says the lane is unusable, by whichever mechanism caught it
        h = [x for x in self.s.snapshot()["health"]
             if x["lane"] == "jina_dp" and x["fact"] == "units"][0]
        self.assertIn(h["state"], ("benched", "blocked"),
                      "a lane that walled six times still reads as healthy")
        # 3. routing agrees
        self.assertNotEqual(self.s.pick("units", allow_cost=0).lane, "jina_dp")
        # 4. the handoff was emitted, with both ends named
        self.s.emit()
        handoff = [m for m in self.sent if "lane.handoff" in m]
        self.assertTrue(handoff, "work moved and no handoff metric was emitted")
        self.assertIn("from:jina_dp", handoff[0])
        # 5. one gauge answers "can this lane do work", covering bench AND governor block --
        #    benched_sec alone reads 0 for a lane the governor stopped, so a monitor on it
        #    would have stayed silent through exactly this incident.
        un = [m for m in self.sent
              if m.startswith("reroute.lane.unavailable:1") and "lane:jina_dp" in m]
        self.assertTrue(un, "lane.unavailable never went to 1")
        # 6. and the reason travels with it, not just the number
        sc = [m for m in self.sent if m.startswith("_sc|reroute.lane.state") and "jina_dp" in m]
        self.assertTrue(any("|m:" in m and m.split("|m:")[1].strip() for m in sc),
                        "the service check carried no reason")


class SnapshotCase(Base):
    def test_the_snapshot_separates_in_run_pacing_from_no_pacing(self):
        """Two different faults that a single "not wired" count reported as one.

        A lane paced only within a run leaves from our address with a bench that dies with the
        process; a lane paced by nothing at all is worse. They need different fixes, and lumping
        them together produced a drift item that could never be cleared, which is the kind people
        learn to skip.
        """
        s = self.s.snapshot()
        self.assertEqual(sorted(s["in_run"]),
                         sorted(L.lane for L in self.s.LANES.values()
                                if L.paced_by == "in_run" and L.address == "box"))
        self.assertEqual(sorted(s["unpaced"]),
                         sorted(L.lane for L in self.s.LANES.values() if not L.paced_by))
        self.assertFalse(set(s["in_run"]) & set(s["unpaced"]), "a lane is in both buckets")

    def test_every_lane_declares_how_it_is_paced(self):
        """An empty value means NOTHING paces it, which must be a deliberate statement.

        A lane leaving our own address with no pacing is how the address got throttled at 24,000
        search requests in a day, so this is the one field that may not be left to default by
        accident.
        """
        known = {"supervisor", "governor", "own_bucket", "external", "in_run", ""}
        for L in self.s.LANES.values():
            self.assertIn(L.paced_by, known, f"{L.lane} declares an unknown pacer")
            if not L.paced_by:
                self.assertTrue(L.note, f"{L.lane} is paced by NOTHING and does not say why")

    def test_coverage_uses_the_same_decision_the_callers_use(self):
        self.s.halt("keepa", "history_90d", "test", "simulate")
        s = self.s.snapshot()
        self.assertIn("history_90d", s["facts_uncovered"])
        self.assertTrue(any(c["fact"] == "history_90d" and c["exclusive"] for c in s["coverage"]))

    def test_render_never_raises_on_a_fresh_database(self):
        self.assertIn("LANE SUPERVISOR", self.s.render(self.s.snapshot()))

    def test_state_changes_are_recorded_as_events(self):
        self.s.halt("jina_dp", "units", "sean", "for the record")
        s = self.s.snapshot()
        halts = [e for e in s["events"] if e["kind"] == "halt"]
        self.assertTrue(halts)
        self.assertEqual(halts[0]["other"], "sean")
        self.assertIn("for the record", halts[0]["reason"])


if __name__ == "__main__":
    unittest.main()
