"""Tests for the DogStatsD emitter.

Two properties matter and nothing else does. First, instrumentation must never be able to end a
harvest run: every entry point has to survive a missing agent, a closed socket and a hostile
argument. Second, a dropped packet must be COUNTED, because a silently discarded metric and a
genuinely quiet lane look identical on a dashboard, and this estate has repeatedly shipped the
second while believing the first.

The wire format is asserted literally rather than round-tripped through the agent, because a typo
in the protocol produces no error anywhere: the agent discards the line and the metric simply never
appears.
"""
from __future__ import annotations

import importlib
import os
import socket
import unittest
from unittest import mock


def _fresh(enabled=True):
    os.environ["REROUTE_METRICS"] = "1" if enabled else "0"
    from core import metrics
    return importlib.reload(metrics)


class WireFormatCase(unittest.TestCase):
    def setUp(self):
        self.m = _fresh()
        self.sent = []
        self.m._sock = mock.Mock()
        self.m._sock.sendto.side_effect = lambda b, a: self.sent.append(b.decode())

    def tearDown(self):
        os.environ.pop("REROUTE_METRICS", None)

    def test_a_count_is_prefixed_typed_and_tagged(self):
        self.m.count("lane.served", 3, tags=["lane:jina_dp", "fact:units"])
        self.assertEqual(self.sent, ["reroute.lane.served:3|c|#lane:jina_dp,fact:units"])

    def test_an_untagged_metric_has_no_trailing_separator(self):
        """A stray '|#' makes the agent drop the line, and nothing anywhere reports that."""
        self.m.gauge("lane.unwired", 7)
        self.assertEqual(self.sent, ["reroute.lane.unwired:7|g"])
        self.assertFalse(self.sent[0].endswith("#"))

    def test_a_gauge_does_not_lose_precision_to_scientific_notation(self):
        self.m.gauge("lane.good_rate", 0.875)
        self.assertIn("0.875", self.sent[0])

    def test_an_event_declares_the_byte_lengths_datadog_parses(self):
        """The _e{a,b} header is a LENGTH prefix. Get it wrong and the event vanishes silently."""
        self.m.event("jina_dp benched", "3 consecutive refusals", tags=["lane:jina_dp"])
        line = self.sent[0]
        self.assertTrue(line.startswith("_e{15,22}:"), line)
        self.assertIn("|t:warning", line)

    def test_a_newline_in_an_event_cannot_split_the_packet(self):
        """DogStatsD is newline-delimited, so an unescaped newline forges a second metric."""
        self.m.event("title\nsecond", "body\nmore")
        self.assertNotIn("\n", self.sent[0])

    def test_a_service_check_carries_its_message_last(self):
        self.m.service_check("lane.state", 2, message="benched", tags=["lane:keepa"])
        self.assertEqual(self.sent,
                         ["_sc|reroute.lane.state|2|#lane:keepa|m:benched"])

    def test_the_timer_emits_even_when_the_block_raises(self):
        with self.assertRaises(ValueError):
            with self.m.Timer("lane.latency_ms", tags=["lane:x"]):
                raise ValueError("the fetch blew up")
        self.assertTrue(self.sent, "a failed request recorded no latency at all")
        self.assertIn("|h|", self.sent[0])


class SurvivalCase(unittest.TestCase):
    """Every one of these would otherwise be a metric call taking down a lane."""

    def setUp(self):
        self.m = _fresh()

    def tearDown(self):
        os.environ.pop("REROUTE_METRICS", None)

    def test_no_agent_listening_neither_raises_nor_blocks(self):
        """The assertion is the TIMING as much as the absence of an exception.

        UDP to a black hole must return immediately; if it ever blocked, a metric call would stall
        a harvest lane, which is the one thing instrumentation may never do. Written without an
        assertion at first, this test passed whether or not the socket was non-blocking.
        """
        import time as _t
        self.m._sock = None
        os.environ["DD_AGENT_HOST"] = "203.0.113.1"        # TEST-NET-3, routes nowhere
        try:
            t0 = _t.time()
            self.m.count("lane.served", 1)
            elapsed = _t.time() - t0
        finally:
            os.environ.pop("DD_AGENT_HOST", None)
        self.assertLess(elapsed, 0.5, f"a metric call to a dead agent blocked for {elapsed:.2f}s")
        # It either went out (UDP is fire-and-forget) or was counted as dropped. What must never
        # happen is neither: a silent no-op that leaves no trace of the attempt.
        st = self.m.stats()
        self.assertGreaterEqual(st["sent"] + st["dropped"], 1,
                                "the call left no trace at all -- neither sent nor counted")

    def test_a_dead_socket_is_counted_and_rebuilt_rather_than_swallowed(self):
        before = self.m.drained()
        self.m._sock = mock.Mock()
        self.m._sock.sendto.side_effect = OSError("socket closed")
        self.m.count("lane.served", 1)
        self.assertEqual(self.m.drained(), before + 1, "a dropped packet was not counted")
        self.assertIsNone(self.m._sock, "the dead socket was kept and would fail forever")

    def test_every_entry_point_survives_a_hostile_argument(self):
        self.m._sock = mock.Mock()
        for call in (
            lambda: self.m.count("x", None),
            lambda: self.m.gauge("x", float("nan")),
            lambda: self.m.gauge("x", None),
            lambda: self.m.timing("x", "not a number"),
            lambda: self.m.event(None, None),
            lambda: self.m.service_check("x", "not an int"),
        ):
            try:
                call()
            except Exception as e:                          # noqa: BLE001
                self.fail(f"a metric call raised {type(e).__name__}: {e}")

    def test_disabled_means_no_socket_is_ever_opened(self):
        """The laptop runs the same code with no agent. It must not even build a socket."""
        m = _fresh(enabled=False)
        with mock.patch.object(socket, "socket") as sock:
            m.count("lane.served", 1)
            m.gauge("lane.unwired", 1)
            m.event("a", "b")
            sock.assert_not_called()
        self.assertFalse(m.stats()["enabled"])

    def test_stats_reports_where_it_is_sending(self):
        s = self.m.stats()
        for k in ("sent", "dropped", "enabled", "host", "port"):
            self.assertIn(k, s)


if __name__ == "__main__":
    unittest.main()
