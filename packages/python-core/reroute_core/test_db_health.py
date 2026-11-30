"""Tests for the database health checks and for the backup procedure that keeps them true.

Two halves, and they guard different failure modes:

  * The CHECKER tests build a database with one deliberate defect each and assert the check catches
    exactly it. A health check that cannot fail is decoration, so every check here is proven
    against a violating fixture as well as a clean one.

  * The PROCEDURE tests read deploy/ and assert the backup scripts still take a consistent snapshot
    (`.backup` / `VACUUM INTO`) and prove it readable (`integrity_check`) before anything leaves the
    machine. They are grep-shaped on purpose: the thing being guarded is a shell script that runs
    on a timer with no one watching, and the regression that matters — someone replacing the
    snapshot with `cp data/reroute.db` because it is faster — is visible in the source and nowhere
    else until a restore fails months later.

Run: `make test` (core), or `python3 -m unittest core.test_db_health`.
"""
from __future__ import annotations

import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from core import db_health as dh
from core.identity import AMAZON_RESALE_IDS, AMAZON_RETAIL_IDS

DEPLOY = REPO / "deploy" / "aws"


def build_db(path: Path) -> sqlite3.Connection:
    """A minimal but valid database: the tables the checks read, and one sound row in each."""
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE listings (asin TEXT PRIMARY KEY, title TEXT, brand TEXT);
        CREATE TABLE offers (
          asin TEXT, seller_id TEXT, price_cents INTEGER, revenue_cents INTEGER,
          is_dominant INTEGER DEFAULT 0, owner_class TEXT, source TEXT DEFAULT 'keepa',
          PRIMARY KEY (asin, seller_id));
        CREATE TABLE sellers (seller_id TEXT PRIMARY KEY, name TEXT);
        CREATE TABLE harvest_queue (asin TEXT PRIMARY KEY, rev_rank INTEGER, status TEXT);
        CREATE TABLE keepa_cache (asin TEXT PRIMARY KEY, pulled_at TEXT);
    """)
    db.execute("INSERT INTO listings VALUES ('B0AAA','A balm','Brand')")
    db.execute("INSERT INTO offers VALUES ('B0AAA','S1',1999,40000,1,'third_party','keepa')")
    db.execute("INSERT INTO sellers VALUES ('S1','Some Reseller')")
    db.execute("INSERT INTO harvest_queue VALUES ('B0AAA',1,'pending')")
    db.commit()
    return db


class CheckerTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.NamedTemporaryFile(suffix=".db", delete=False).name)
        self.db = build_db(self.path)

    def status(self, check) -> str:
        return check(self.db).status

    # -- the clean case -------------------------------------------------------------------------
    def test_a_sound_database_passes_every_check(self):
        findings = dh.run_checks(self.db)
        bad = [f for f in findings if f.status == dh.FAIL]
        self.assertEqual(bad, [], f"clean database should not FAIL: {bad}")

    def test_integrity_check_passes_on_a_real_database(self):
        self.assertEqual(self.status(dh.check_integrity), dh.OK)

    # -- structural -----------------------------------------------------------------------------
    def test_a_missing_table_is_caught(self):
        self.db.execute("DROP TABLE sellers")
        f = dh.check_required_tables(self.db)
        self.assertEqual(f.status, dh.FAIL)
        self.assertIn("sellers", f.detail)

    def test_the_harvest_database_is_recognised(self):
        self.assertEqual(dh.shape(self.db), "harvest")

    def test_a_snapshot_without_keepa_cache_is_healthy_not_broken(self):
        """explorer/refresh.py strips keepa_cache on purpose — it is 79% of the file and a stale
        entry is re-pulled at full price anyway. Failing a correct snapshot trains you to ignore
        the checker, which is worse than not having one."""
        self.db.execute("DROP TABLE keepa_cache")
        self.db.commit()
        self.assertEqual(dh.shape(self.db), "snapshot")
        self.assertEqual(self.status(dh.check_required_tables), dh.OK)
        self.assertFalse(any(f.status == dh.FAIL for f in dh.run_checks(self.db)))

    def test_a_different_product_is_left_alone(self):
        """mission-control/mc.db is a task board. SQLite integrity applies to it; nothing about
        offers or buy boxes does."""
        other = Path(tempfile.NamedTemporaryFile(suffix=".db", delete=False).name)
        db = sqlite3.connect(other)
        db.executescript("CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT);")
        db.commit()
        try:
            self.assertEqual(dh.shape(db), "other")
            findings = dh.run_checks(db)
            self.assertFalse(any(f.status == dh.FAIL for f in findings))
            self.assertTrue(any(f.name == "integrity_check" and f.status == dh.OK
                                for f in findings), "integrity must still be checked")
            self.assertFalse(any(f.name == "one_buy_box_per_asin" for f in findings))
        finally:
            db.close()

    def test_an_empty_restore_is_caught(self):
        """The dangerous restore: opens cleanly, passes integrity_check, holds nothing."""
        self.db.execute("DELETE FROM offers")
        self.db.commit()
        self.assertEqual(self.status(dh.check_integrity), dh.OK)      # SQLite is happy
        self.assertEqual(self.status(dh.check_not_empty), dh.FAIL)    # we are not

    def test_a_truncated_file_fails_integrity(self):
        """Half a database — what a `cp` of a live file or a cut-short download leaves behind."""
        self.db.executemany("INSERT INTO listings VALUES (?,?,?)",
                            [(f"B0{i:04d}", "t", "b") for i in range(2000)])
        self.db.commit()
        self.db.close()
        raw = self.path.read_bytes()
        self.path.write_bytes(raw[:len(raw) // 2])
        db = sqlite3.connect(self.path)
        try:
            # Either the audit reports damage or the file will not even parse. Both are a caught
            # corruption; what must never happen is a silent OK.
            try:
                self.assertEqual(dh.check_integrity(db).status, dh.FAIL)
            except sqlite3.DatabaseError:
                pass
        finally:
            db.close()

    # -- invariants -----------------------------------------------------------------------------
    def test_an_unknown_owner_class_is_caught(self):
        self.db.execute("INSERT INTO offers VALUES ('B0AAA','S9',1,1,0,'reseller','keepa')")
        self.db.commit()
        f = dh.check_vocabularies(self.db)
        self.assertEqual(f.status, dh.FAIL)
        self.assertIn("owner_class", f.detail)

    def test_amazon_resale_is_a_legitimate_owner_class(self):
        """An Explorer snapshot carries `amazon_resale` because build_analysis.py moved Amazon out
        of third_party by seller id. Flagging it would flag the fix, not the bug."""
        self.db.execute("INSERT INTO offers VALUES ('B0AAA','SA',1,1,0,'amazon_resale','keepa')")
        self.db.commit()
        self.assertEqual(self.status(dh.check_vocabularies), dh.OK)

    def test_an_unknown_source_is_caught(self):
        self.db.execute("INSERT INTO offers VALUES ('B0AAA','S8',1,1,0,'third_party','firecrawl')")
        self.db.commit()
        self.assertEqual(self.status(dh.check_vocabularies), dh.FAIL)

    def test_an_unknown_queue_status_is_caught(self):
        self.db.execute("INSERT INTO harvest_queue VALUES ('B0BBB',2,'in_progress')")
        self.db.commit()
        self.assertEqual(self.status(dh.check_vocabularies), dh.FAIL)

    def test_two_buy_box_winners_on_one_asin_is_caught(self):
        """One ASIN, one buy box. Two flagged sellers double-counts every buy-box alert."""
        self.db.execute("INSERT INTO offers VALUES ('B0AAA','S2',1500,1000,1,'third_party','keepa')")
        self.db.commit()
        f = dh.check_one_buy_box_per_asin(self.db)
        self.assertEqual(f.status, dh.FAIL)
        self.assertEqual(f.count, 1)

    def test_two_winners_from_different_sources_is_not_a_defect(self):
        """keepa and spapi observed the ASIN at different times and may disagree — that is the
        two sources doing their job, not a contradiction inside one of them."""
        self.db.execute("INSERT INTO offers VALUES ('B0AAA','S3',1500,1000,1,'third_party','spapi')")
        self.db.commit()
        self.assertEqual(self.status(dh.check_one_buy_box_per_asin), dh.OK)

    def test_a_non_boolean_dominant_flag_is_caught(self):
        self.db.execute("INSERT INTO offers VALUES ('B0AAA','S4',1,1,2,'third_party','keepa')")
        self.db.commit()
        self.assertEqual(self.status(dh.check_dominant_is_boolean), dh.FAIL)

    def test_negative_money_is_caught(self):
        self.db.execute("INSERT INTO offers VALUES ('B0AAA','S5',-100,1,0,'third_party','keepa')")
        self.db.commit()
        self.assertEqual(self.status(dh.check_money_is_not_negative), dh.FAIL)

    def test_an_orphan_offer_is_caught(self):
        self.db.execute("INSERT INTO offers VALUES ('B0ZZZ','S6',1,1,0,'third_party','keepa')")
        self.db.commit()
        f = dh.check_no_orphan_offers(self.db)
        self.assertEqual(f.status, dh.FAIL)
        self.assertEqual(f.count, 1)

    def test_a_duplicate_rev_rank_is_caught(self):
        self.db.execute("INSERT INTO harvest_queue VALUES ('B0CCC',1,'pending')")
        self.db.commit()
        self.assertEqual(self.status(dh.check_rev_rank_unique), dh.FAIL)

    def test_a_null_owner_class_is_allowed(self):
        """An offer written mid-pass is unclassified until reconcile() runs at the end of it.
        Failing on that would fire on every healthy run in progress."""
        self.db.execute("INSERT INTO offers VALUES ('B0AAA','S7',1,1,0,NULL,'spapi')")
        self.db.commit()
        self.assertEqual(self.status(dh.check_vocabularies), dh.OK)

    # -- the Amazon Resale landmine -------------------------------------------------------------
    def test_amazon_in_third_party_warns_but_does_not_fail(self):
        """Keepa calling Amazon Resale third_party is a CORRECT raw answer — it is a 3P account.
        The raw table is not the thing to fix, so this must not FAIL a restore. It warns, loudly,
        because a reader that forgets to exclude it overstates the recoverable layer by 83%."""
        for sid in sorted(AMAZON_RESALE_IDS | AMAZON_RETAIL_IDS):
            self.db.execute("INSERT INTO offers VALUES ('B0AAA',?,1,1,1,'third_party','keepa')",
                            (sid,))
        self.db.commit()
        f = dh.check_amazon_not_a_reseller(self.db)
        self.assertEqual(f.status, dh.WARN)
        # Counted from the fixture, not written as a literal: this asserted 2 while the id sets
        # had grown to 17, so the test failed for being out of date rather than for finding a bug,
        # and a checker whose test cries wolf gets its failures skimmed past.
        self.assertEqual(f.count, len(AMAZON_RESALE_IDS | AMAZON_RETAIL_IDS))
        self.assertNotIn(f.status, (dh.FAIL,))

    def test_the_warning_is_silent_when_amazon_is_classified_properly(self):
        for sid in sorted(AMAZON_RETAIL_IDS):
            self.db.execute("INSERT INTO offers VALUES ('B0AAA',?,1,1,0,'amazon_1p','keepa')",
                            (sid,))
        self.db.commit()
        self.assertEqual(self.status(dh.check_amazon_not_a_reseller), dh.OK)

    def test_warnings_do_not_make_the_run_fail(self):
        # On its own ASIN, so the fixture does not also trip the one-buy-box check.
        self.db.execute("INSERT INTO listings VALUES ('B0AMZ','Another','Brand')")
        for sid in sorted(AMAZON_RESALE_IDS):
            self.db.execute("INSERT INTO offers VALUES ('B0AMZ',?,1,1,1,'third_party','keepa')",
                            (sid,))
        self.db.commit()
        findings = dh.run_checks(self.db)
        self.assertTrue(any(f.status == dh.WARN for f in findings))
        self.assertFalse(any(f.status == dh.FAIL for f in findings))

    # -- the tool itself ------------------------------------------------------------------------
    def test_the_checker_opens_the_database_read_only(self):
        """A health check must never be the thing that damages the database it is inspecting."""
        db = dh.open_readonly(self.path)
        with self.assertRaises(sqlite3.OperationalError):
            db.execute("INSERT INTO listings VALUES ('B0NEW','x','y')")
        db.close()

    def test_structural_only_skips_the_invariants(self):
        """A restore gate cares whether the file is sound, not whether the data upstream is."""
        self.db.execute("INSERT INTO offers VALUES ('B0AAA','S2',1,1,1,'third_party','keepa')")
        self.db.commit()
        self.assertTrue(any(f.status == dh.FAIL for f in dh.run_checks(self.db)))
        self.assertFalse(any(f.status == dh.FAIL
                             for f in dh.run_checks(self.db, structural_only=True)))


class BackupProcedureTest(unittest.TestCase):
    """The backup scripts, which run on a timer with no one watching.

    A raw `cp` of a live SQLite file can capture a torn transaction — committed data lives partly
    in the journal (or the -wal sidecar) until checkpointed, and a copy taken mid-write restores as
    a corrupt file. Both scripts take a consistent snapshot instead. These assert they still do,
    because the regression is invisible until a restore is needed.
    """

    def read(self, name: str) -> str:
        p = DEPLOY / name
        self.assertTrue(p.exists(), f"{p} is missing")
        return p.read_text(encoding="utf-8")

    def test_the_s3_backup_takes_a_consistent_snapshot(self):
        body = self.read("backup-to-s3.sh")
        self.assertIn(".backup(", body, "must use SQLite's online backup, not a file copy")

    def test_the_s3_backup_proves_the_snapshot_readable_before_upload(self):
        """The 747 MiB harvest database is the one that matters most and it used to ship
        unverified — the smaller databases were integrity-checked and this one was not."""
        body = self.read("backup-to-s3.sh")
        self.assertIn("integrity_check", body)
        self.assertLess(body.index("integrity_check"), body.index("aws s3 cp"),
                        "integrity must be proven BEFORE anything leaves the machine")

    def test_the_database_backup_snapshots_and_verifies(self):
        body = self.read("backup-databases.sh")
        self.assertIn("s.backup(d)", body)
        self.assertIn("integrity_check", body)

    def test_no_backup_script_raw_copies_a_live_database(self):
        """The specific regression being guarded: `cp data/reroute.db …` because it is faster.

        It is the SOURCE of the copy that matters, not the word .db appearing somewhere on the
        line — `aws s3 cp "$SNAP.gz" "$DEST/reroute.db.gz"` uploads an artefact already snapshotted
        and verified above, which is exactly the procedure working.
        """
        copy_cmd = re.compile(r"\b(?:cp|rsync|scp)\s+(?:-\S+\s+)*\"?([^\"\s]+)")
        for name in ("backup-to-s3.sh", "backup-databases.sh"):
            for line in self.read(name).splitlines():
                stripped = line.strip()
                if stripped.startswith("#") or stripped.startswith("aws "):
                    continue          # a comment explaining why NOT to cp is the point, not a bug
                m = copy_cmd.search(stripped)
                if not m:
                    continue
                self.assertFalse(
                    m.group(1).endswith(".db"),
                    f"{name} raw-copies a live SQLite file instead of snapshotting it: {stripped}")

    def test_the_explorer_snapshot_is_consistent_too(self):
        """explorer/ ships its own snapshot to the desk and has the same failure mode."""
        body = (REPO / "explorer" / "sync.sh").read_text(encoding="utf-8")
        self.assertIn("VACUUM INTO", body)



class DeepSplitCase(unittest.TestCase):
    """integrity_check and foreign_key_check read every page, so they are opt-in on a 13.6GB store.

    The risk of splitting them out is that a report quietly loses a check and still says "all ok",
    which is indistinguishable from the check passing. These pin the split itself.
    """

    def setUp(self):
        self.path = Path(tempfile.NamedTemporaryFile(suffix=".db", delete=False).name)
        self.db = build_db(self.path)

    def test_deep_false_drops_exactly_the_two_full_file_scans(self):
        full = {f.name for f in dh.run_checks(self.db)}
        shallow = {f.name for f in dh.run_checks(self.db, deep=False)}
        self.assertEqual(full - shallow, {"integrity_check", "foreign_key_check"})

    def test_deep_false_keeps_every_invariant(self):
        """The cheap checks are the ones that catch OUR bugs, and must never be the ones dropped."""
        shallow = {f.name for f in dh.run_checks(self.db, deep=False)}
        for c in dh.INVARIANTS:
            self.assertIn(c(self.db).name, shallow)

    def test_the_deep_pair_is_a_subset_of_structural(self):
        for c in dh.DEEP:
            self.assertIn(c, dh.STRUCTURAL)

    def test_a_restore_gate_still_gets_the_full_file_scans(self):
        """--structural-only exists to gate a restored snapshot; that is exactly when a torn page
        matters, so it must not inherit the six-hourly run's shortcut."""
        names = {f.name for f in dh.run_checks(self.db, structural_only=True)}
        self.assertIn("integrity_check", names)



if __name__ == "__main__":
    unittest.main()


class BuyBoxSourceSemantics(unittest.TestCase):
    """An OBSERVED buy box must be unique; a MODELLED rotation band may not be, and is judged on
    whether its shares stay inside the 90% the buy box is worth."""

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript("""
            CREATE TABLE offers(asin TEXT, seller_id TEXT, price_cents INT, share REAL,
                                is_dominant INT, owner_class TEXT, source TEXT);
        """)

    def add(self, asin, seller, source, share=None, dom=1):
        self.db.execute("INSERT INTO offers VALUES (?,?,?,?,?,'third_party',?)",
                        (asin, seller, 1000, share, dom, source))
        self.db.commit()

    def test_two_observed_winners_is_still_a_defect(self):
        """Amazon says who holds it. Two is a contradiction — 23,850 ASINs of it, from storing the
        Prime and non-Prime featured offers as separate winners."""
        self.add("A1", "S1", "spapi")
        self.add("A1", "S2", "spapi")
        self.assertEqual(dh.check_one_buy_box_per_asin(self.db).status, dh.FAIL)

    def test_a_coherent_rotation_band_is_not_a_defect(self):
        """core/buybox.py splits the 90% across an FBA band that genuinely rotates. Ten sellers at
        0.09 each is the model working."""
        for i in range(10):
            self.add("A2", f"S{i}", "keepa", share=0.09)
        self.assertEqual(dh.check_one_buy_box_per_asin(self.db).status, dh.OK)

    def test_a_band_with_no_shares_recorded_is_a_defect(self):
        """Two bare flags and nothing saying how the volume splits is not a rotation band — it is
        indistinguishable from the observed defect, so it must not be waved through."""
        self.add("A6", "S1", "keepa")
        self.add("A6", "S2", "keepa")
        self.assertEqual(dh.check_one_buy_box_per_asin(self.db).status, dh.FAIL)

    def test_a_rotation_band_that_overshoots_90_percent_is_caught(self):
        """The failure worth catching: a group whose shares sum past what the buy box is worth is
        double-counting volume, and that lands in reseller-held revenue."""
        for i in range(4):
            self.add("A3", f"S{i}", "keepa", share=0.5)
        f = dh.check_one_buy_box_per_asin(self.db)
        self.assertEqual(f.status, dh.FAIL)
        self.assertIn("90%", f.detail)

    def test_one_winner_each_passes(self):
        self.add("A4", "S1", "spapi")
        self.add("A5", "S2", "spapi")
        self.assertEqual(dh.check_one_buy_box_per_asin(self.db).status, dh.OK)


class BuyBoxWithoutShareColumn(unittest.TestCase):
    """An older snapshot has no `share`, so a rotation band cannot be told from a defect.

    `_count` answers 0 for a query naming a missing column, which would report "nothing is wrong"
    about a database it never actually checked. The strict rule has to stand instead — this is the
    same class of failure the module exists to refuse, one level up.
    """

    def test_missing_share_falls_back_to_strict(self):
        db = sqlite3.connect(":memory:")
        db.executescript("CREATE TABLE offers(asin TEXT, seller_id TEXT, is_dominant INT, "
                         "source TEXT);")
        db.executemany("INSERT INTO offers VALUES (?,?,1,'keepa')", [("A1", "S1"), ("A1", "S2")])
        db.commit()
        f = dh.check_one_buy_box_per_asin(db)
        self.assertEqual(f.status, dh.FAIL)
        self.assertIn("share", f.detail)
