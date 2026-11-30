"""Tests for the shared rate governor.

Every case here is a bug this module actually had. The two headline ones were found on 2026-08-26
by reading the schema rather than by anything failing loudly, which is the point: both of them made
the governor QUIETER than it should have been, and a rate limiter that silently stops limiting looks
exactly like one that is working.
"""
from __future__ import annotations

import os
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path


class GovernorCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["REROUTE_GOVERNOR_DB"] = str(Path(self.tmp.name) / "governor.db")
        import importlib
        from core import governor
        self.g = importlib.reload(governor)

    def tearDown(self):
        os.environ.pop("REROUTE_GOVERNOR_DB", None)
        self.tmp.cleanup()

    # ------------------------------------------------------------------ budget

    def test_clean_address_is_allowed(self):
        ok, why = self.g.check("box", self.g.EP_SEARCH)
        self.assertTrue(ok, why)

    def test_daily_cap_refuses(self):
        db = self.g._db()
        self.g._row(db, "box", self.g.EP_SEARCH)
        day = time.strftime("%Y-%m-%d")
        db.execute("UPDATE budget SET spent=? WHERE address='box' AND endpoint=? AND day=?",
                   (self.g.DAILY[self.g.EP_SEARCH], self.g.EP_SEARCH, day))
        db.commit(); db.close()
        ok, why = self.g.check("box", self.g.EP_SEARCH)
        self.assertFalse(ok)
        self.assertIn("daily budget", why)

    # ------------------------------------------------------------------ backoff

    def test_wall_backs_off(self):
        self.g.signal("box", self.g.EP_SEARCH, "wall")
        ok, why = self.g.check("box", self.g.EP_SEARCH)
        self.assertFalse(ok)
        self.assertIn("backing off", why)

    def test_ok_clears_the_streak(self):
        self.g.signal("box", self.g.EP_SEARCH, "wall")
        self.g.signal("box", self.g.EP_SEARCH, "ok")
        self.assertTrue(self.g.check("box", self.g.EP_SEARCH)[0])

    def test_incomplete_is_not_a_rate_signal(self):
        """A skeleton page is OUR fetch failing, not Amazon refusing.

        Treating it as a strike would back a healthy lane off for no reason, which is why the
        module docstring calls this out explicitly.
        """
        for _ in range(5):
            self.g.signal("box", self.g.EP_SEARCH, "incomplete")
        self.assertTrue(self.g.check("box", self.g.EP_SEARCH)[0])

    def test_backoff_survives_the_day_rollover(self):
        """THE BUG. `budget` is keyed (address, endpoint, day), so at midnight _row()'s
        INSERT OR IGNORE created a fresh row at strikes=0, until=0 and a 24h backoff evaporated
        after ten minutes. strikes/until now live in a day-free table.

        Simulated by inserting TOMORROW's budget row, which is exactly what _row() does at 00:00.
        """
        self.g.signal("box", self.g.EP_SEARCH, "wall")
        self.g.signal("box", self.g.EP_SEARCH, "wall")
        self.assertFalse(self.g.check("box", self.g.EP_SEARCH)[0], "should be backed off")

        db = self.g._db()
        tomorrow = time.strftime("%Y-%m-%d", time.localtime(time.time() + 86_400))
        db.execute("INSERT OR IGNORE INTO budget(address, endpoint, day) VALUES ('box',?,?)",
                   (self.g.EP_SEARCH, tomorrow))
        db.commit(); db.close()

        ok, why = self.g.check("box", self.g.EP_SEARCH)
        self.assertFalse(ok, "a new day must not hand a throttled address its allowance back")
        self.assertIn("backing off", why)

    # ------------------------------------------------------------------ pacing

    def test_wait_reserves_distinct_slots_under_concurrency(self):
        """THE OTHER BUG. wait() used to sleep OUTSIDE any transaction after reading `last_at`, so
        two processes both passed check(), both slept the same gap, and both fired at once.

        Now the slot is reserved inside one BEGIN IMMEDIATE before sleeping, so N callers get
        T, T+PACE, T+2*PACE.

        ASSERTED ON THE RESERVATION, NOT ON WALL-CLOCK. An earlier version claimed to do this in
        its docstring and then measured `time.time()` after each wait() returned, which is when the
        thread next got scheduled -- so a thread descheduled between returning and appending moved
        min(fired) forward, compressed the observed spread and failed the test. It failed once in a
        full-suite run and passed five times alone, which is the worst kind of test: the failure
        looks like the code and the fix looks like re-running it.

        `next_at` is derived purely from the reservations. Each caller takes mine = max(now,
        next_at) and writes mine + PACE, so after N admissions next_at is at least t0 + N*PACE no
        matter how the threads are scheduled -- a late caller only pushes it further out. That is a
        statement about the pacing, and it cannot be perturbed by the scheduler.
        """
        pace = 0.05                                       # keep the test fast
        self.g.PACE[self.g.EP_STOREFRONT] = pace
        admitted: list[bool] = []
        lock = threading.Lock()
        t0 = time.time()

        def go():
            ok = self.g.wait("box", self.g.EP_STOREFRONT)
            with lock:
                admitted.append(ok)

        threads = [threading.Thread(target=go) for _ in range(4)]
        for t in threads: t.start()
        for t in threads: t.join(timeout=30)

        # ASSERT THE INVARIANT, NOT THE WEATHER. This used to require all four to be admitted, and
        # failed intermittently under a full-suite run: wait() returns False on a SQLite lock
        # timeout, which is deliberate -- "refuse rather than stall" is this module's own rule --
        # so under contention a caller is correctly refused and the test called that a bug. What
        # the code actually guarantees is that every caller who IS admitted holds a slot nobody
        # else holds. A flaky test is worse than a weaker true one: it gets re-run until green,
        # and then it is not a test.
        n_ok = sum(1 for a in admitted if a)
        self.assertEqual(len(admitted), 4, "a thread did not finish inside its join timeout")
        self.assertGreaterEqual(n_ok, 2, "fewer than two callers got through; nothing was tested")
        db = self.g._db()
        spent = db.execute("SELECT spent FROM budget WHERE address='box' AND endpoint=?",
                           (self.g.EP_STOREFRONT,)).fetchone()[0]
        next_at = db.execute("SELECT next_at FROM lane_backoff WHERE address='box' AND endpoint=?",
                             (self.g.EP_STOREFRONT,)).fetchone()[0]
        db.close()
        self.assertEqual(spent, n_ok,
                         "the budget must record exactly one request per ADMITTED caller: a "
                         "refused caller that still spent, or an admitted one that did not, is "
                         "the accounting this transaction exists to keep straight")
        self.assertGreaterEqual(
            next_at, t0 + n_ok * pace,
            "%d admissions must have reserved %d distinct slots; a shared slot is the double-fire "
            "this transaction exists to prevent" % (n_ok, n_ok))

    def test_wait_refuses_when_backed_off(self):
        self.g.signal("box", self.g.EP_PRODUCT, "503")
        self.assertFalse(self.g.wait("box", self.g.EP_PRODUCT))

    def test_wait_does_not_spend_when_it_refuses(self):
        """A refusal that still charged the budget would drain the allowance while doing no work."""
        self.g.signal("box", self.g.EP_PRODUCT, "503")
        self.g.wait("box", self.g.EP_PRODUCT)
        db = self.g._db()
        row = db.execute("SELECT spent FROM budget WHERE address='box' AND endpoint=?",
                         (self.g.EP_PRODUCT,)).fetchone()
        db.close()
        self.assertEqual((row or [0])[0], 0)


if __name__ == "__main__":
    unittest.main()
