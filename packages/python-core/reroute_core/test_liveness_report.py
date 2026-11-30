"""Tests for the harvest liveness the box publishes to the Cloudflare dashboard.

The signal these guard: on 2026-08-04 the offers stage died on a locked write and sat dead while
systemd reported the unit active and every dashboard kept serving its last good number. Queue
counters cannot catch that — a dead harvest leaves them exactly where they were, which reads
identically to a slow one. Only the AGE of the last write can, and only if a finished stage is
told apart from a dead one.

The module lives in deploy/aws/ because that is where the publisher lives; it is loaded by path
rather than moved, so the thing under test is the thing that actually runs on the box.
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

_spec = importlib.util.spec_from_file_location(
    "publish_status", REPO / "deploy" / "aws" / "publish_status.py")
ps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ps)

NOW = datetime(2026, 8, 4, 12, 0, 0, tzinfo=timezone.utc)


class StageStateTest(unittest.TestCase):
    """running / done / stalled. The distinction between the last two is the whole design."""

    def test_a_stage_that_is_writing_is_running(self):
        self.assertEqual(ps.stage_state(2.0, 500, 15), "running")

    def test_a_silent_stage_with_work_left_is_stalled(self):
        self.assertEqual(ps.stage_state(45.0, 500, 15), "stalled")

    def test_a_finished_stage_is_done_not_stalled(self):
        """A stage that has drained its queue stops writing, which from outside looks exactly like
        death. Calling that dead is how a monitor trains you to ignore it."""
        self.assertEqual(ps.stage_state(600.0, 0, 15), "done")

    def test_remaining_work_is_checked_before_age(self):
        """Even a stage silent for days is `done` if there is nothing left for it to do."""
        self.assertEqual(ps.stage_state(99_999.0, 0, 15), "done")

    def test_an_unknown_age_is_not_reported_as_healthy(self):
        """No timestamp at all must never read as running — that is the silent-failure shape."""
        self.assertEqual(ps.stage_state(None, 500, 15), "unknown")
        self.assertNotEqual(ps.stage_state(None, 500, 15), "running")

    def test_the_economics_threshold_tolerates_a_full_token_sleep(self):
        """afford() sleeps up to 600s waiting for Keepa refill. A threshold under that would fire
        on every single token wait, which is most of what a healthy economics pass does."""
        self.assertGreaterEqual(ps.STALL_MIN["economics"] * 60, 600)
        ten_minutes_idle = 10.0
        self.assertEqual(
            ps.stage_state(ten_minutes_idle, 500, ps.STALL_MIN["economics"]), "running")

    def test_the_offers_threshold_is_tighter_because_it_writes_constantly(self):
        """20 ASINs on a 10s pacer — a healthy offers pass is never quiet for long."""
        self.assertLess(ps.STALL_MIN["spapi"], ps.STALL_MIN["economics"])
        self.assertEqual(ps.stage_state(20.0, 500, ps.STALL_MIN["spapi"]), "stalled")


class AgeParsingTest(unittest.TestCase):
    """The two writers store time in two different shapes, and a parse failure here would report
    a healthy stage as `unknown` forever."""

    def test_it_reads_the_offers_space_separated_form(self):
        stamp = (NOW - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
        self.assertAlmostEqual(ps._age_min(stamp, NOW), 5.0, places=1)

    def test_it_reads_the_keepa_cache_iso_form(self):
        stamp = (NOW - timedelta(minutes=90)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertAlmostEqual(ps._age_min(stamp, NOW), 90.0, places=1)

    def test_a_missing_or_unparseable_stamp_is_none_not_zero(self):
        """Zero would mean 'just written' — the most dangerous possible default here."""
        self.assertIsNone(ps._age_min(None, NOW))
        self.assertIsNone(ps._age_min("", NOW))
        self.assertIsNone(ps._age_min("not a date", NOW))

    def test_a_clock_skewed_future_stamp_does_not_go_negative(self):
        future = (NOW + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertEqual(ps._age_min(future, NOW), 0.0)


class DashboardContractTest(unittest.TestCase):
    """The page has to be able to shout. These pin the fields it reads."""

    def test_the_page_reads_the_document_age_not_only_the_reported_state(self):
        """A box that dies entirely cannot report its own death — no POST arrives at all. So the
        banner must key off the ingest document's server-stamped age as well as `liveness`."""
        page = (Path.home() / "reroute-intel" / "public" / "harvest.html")
        if not page.exists():
            self.skipTest("reroute-intel checkout not present")
        body = page.read_text(encoding="utf-8")
        self.assertIn("liveness", body)
        self.assertIn("DEAD_MIN", body)
        self.assertIn("stalled", body)


if __name__ == "__main__":
    unittest.main()
