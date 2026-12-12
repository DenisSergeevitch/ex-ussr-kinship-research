import csv
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import closing
from pathlib import Path

from scripts import build_register_db as export


class RegisterSnapshot(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.east = self.root / "case-east"
        self.west = self.root / "case-west"
        self.east.mkdir()
        self.west.mkdir()
        self.output = self.root / "registers.sqlite"

    def write(self, case, filename, *rows):
        path = case / filename
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            csv.writer(stream).writerows(rows)
        return path

    def query(self, sql):
        with closing(sqlite3.connect(self.output.as_uri() + "?mode=ro", uri=True)) as db:
            return db.execute(sql).fetchall()

    def cli(self, *cases):
        command = [sys.executable, "-I", str(export.ASSETS.parent / "scripts/build_register_db.py"),
                   "--output", str(self.output)]
        for case in cases:
            command.extend(["--case-dir", str(case)])
        return subprocess.run(command, cwd=self.root, capture_output=True, encoding="utf-8",
                              env=dict(os.environ, KINSHIP_LANG="en"))

    def test_scoped_evidence_searches_and_examples(self):
        self.write(self.east, "person-register.csv", ["person_id", "source_artifact_ids"], ["P-0001", "A-0001"])
        self.write(self.east, "claims-register.csv",
                   ["claim_id", "subject_person_ids", "artifact_ids", "contradicting_artifact_ids", "status"],
                   ["C-0001", "P-0001", "A-0001; A-0002,A-0001", "A-0003;A-0004", "hypothesis"])
        self.write(self.east, "artifact-register.csv",
                   ["artifact_id", "source_title", "independence_group", "person_ids", "related_claim_ids",
                    "archival_reference"],
                   ["A-0001", "Запись", "G1", "P-0001", "C-0001", ""],
                   ["A-0002", "Copy", "G1", "", "", "Ф. Р-1234, оп. 5, спр. 67"],
                   ["A-0003", "Conflicting testimony", "G2", "", "", ""])
        self.write(self.east, "search-log.csv",
                   ["search_id", "target_person_ids", "query", "result_status", "artifact_ids"],
                   ["S1", "P-0001", "fictional place", "no-result", ""], ["S2", "P-0001", "index", "found", "A-0001"],
                   ["S3", "", "ЁЛКИН, архив Р-1234", "no-result", ""])
        self.write(self.west, "artifact-register.csv", ["artifact_id", "source_title"],
                   ["A-0001", "Other case"], ["A-0004", "West only"])
        self.write(self.west, "claims-register.csv", ["claim_id", "artifact_ids"], ["C-0001", "A-0004"])
        result = self.cli(self.east, self.west)
        self.assertEqual(result.returncode, 0, result.stderr)
        guide = (export.ASSETS.parent / "references/register-sqlite.md").read_text(encoding="utf-8")
        evidence, searches, earlier, missing = [self.query(sql) for sql in re.findall(r"```sql\n(.*?)\n```", guide, re.S)]
        self.assertCountEqual([row[:4] for row in evidence], [
            ("support", "A-0001", "Запись", "G1"), ("support", "A-0002", "Copy", "G1"),
            ("contra", "A-0003", "Conflicting testimony", "G2"), ("contra", "A-0004", None, None)])
        self.assertEqual([(r[0], r[3]) for r in searches], [("S1", "no-result"), ("S2", "found")])
        self.assertEqual(earlier, [("artifacts", "A-0002"), ("searches", "S3")])
        self.assertEqual(self.query("SELECT id FROM register_text WHERE instr(folded, 'елкин') > 0"), [("S3",)])
        self.assertEqual(missing, [("case-east", "claims", "C-0001", "contradicting_artifact_ids", "artifacts", "A-0004")])
        self.assertEqual(self.query("SELECT person_id, claim_id, status FROM v_person_claims"),
                         [("P-0001", "C-0001", "hypothesis")])
        self.assertEqual(self.query("SELECT person_id, source_title FROM v_person_artifacts"), [("P-0001", "Запись")])
        self.assertEqual(self.query("SELECT ref_id FROM search_artifacts"), [("A-0001",)])
        self.assertEqual(self.query("PRAGMA foreign_key_check"), [])
        self.assertEqual(self.query("PRAGMA integrity_check"), [("ok",)])

    def test_direction_roles_and_missing_targets(self):
        self.write(self.east, "relationship-register.csv",
                   ["relationship_id", "person_a_id", "person_b_id", "claim_ids",
                    "supporting_artifact_ids", "contradicting_artifact_ids"],
                   ["R1", "P1", "P2", "C1", "A1", "A2"])
        self.write(self.east, "person-register.csv", ["person_id", "source_artifact_ids"], ["P1", "A1"])
        self.write(self.east, "artifact-register.csv", ["artifact_id", "related_claim_ids"], ["A1", "C2"])
        self.write(self.east, "claims-history.csv", ["claim_id", "seq", "text"], ["C3", "10", "Earlier rationale"])
        export.build([self.east], self.output)
        self.assertCountEqual(self.query("SELECT ref_id, role FROM relationship_persons"), [("P1", "a"), ("P2", "b")])
        self.assertCountEqual(self.query("SELECT ref_id, role FROM relationship_artifacts"),
                              [("A1", "support"), ("A2", "contra")])
        self.assertCountEqual(self.query("SELECT source_column, ref_id FROM v_dangling_refs"),
                              [("person_b_id", "P2"), ("claim_ids", "C1"), ("contradicting_artifact_ids", "A2"),
                               ("related_claim_ids", "C2"), ("claim_id", "C3")])
        self.assertEqual(self.query("SELECT seq, text FROM claim_history"), [(10, "Earlier rationale")])
        self.assertEqual(self.query("SELECT src_id, ref_id FROM person_artifacts"), [("P1", "A1")])
        self.assertEqual(self.query("SELECT * FROM v_person_artifacts"), [])
        self.assertEqual(self.query("SELECT * FROM claim_artifacts"), [])

    def test_older_headers_extended_columns_and_rebuild(self):
        note = '  Примітка, "цитата"\nдругий рядок  '
        path = self.write(self.east, "person-register.csv", ["person_id", 'extra"field', "notes"],
                          ["  P1 ", note, ""])
        original = path.read_bytes()
        self.write(self.west, "person-register.csv", ["person_id", "other"], ["P1", "West"])
        export.build([self.east, self.west], self.output)
        self.assertEqual(self.query('SELECT person_id, "extra""field", notes, other FROM persons ORDER BY case_id'),
                         [("P1", note, "", None), ("P1", None, None, "West")])
        self.assertEqual(path.read_bytes(), original)
        self.write(self.east, "person-register.csv", ["person_id"], ["P2"])
        export.build([self.east], self.output)
        self.assertEqual(self.query("SELECT case_id, person_id FROM persons"), [("case-east", "P2")])
        self.assertNotIn("other", [col[1] for col in self.query("PRAGMA table_info(persons)")])
        if os.name == "posix":
            self.assertEqual(self.output.stat().st_mode & 0o077, 0)

    def test_empty_templates_and_bad_inputs_preserve_snapshot(self):
        for name, _ in export.REGISTERS.values():
            shutil.copyfile(export.ASSETS / name, self.east / name)
        export.build([self.east], self.output)
        old = self.output.read_bytes()
        bad_csv = ['person_id,notes\nP1,ok\nP1,duplicate\n', 'person_id,notes\nP1\n',
                   'person_id\nP1,extra\n', 'person_id\n"unterminated', 'person_id\n" "\n',
                   'missing_id\nP1\n', 'person_id,notes,NOTES\n', 'person_id,case_id\n',
                   'person_id,\n', 'person_id,notes\nP1,broken\0text\n']
        for contents in bad_csv:
            with self.subTest(contents=contents):
                (self.east / "person-register.csv").write_bytes(contents.encode())
                result = self.cli(self.east)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("person-register.csv:", result.stderr)
                self.assertEqual(self.output.read_bytes(), old)

    def test_refuses_unrelated_files_and_ambiguous_case_names(self):
        path = self.write(self.east, "claims-register.csv", ["claim_id"], ["C1"])
        with closing(sqlite3.connect(self.output)) as db:
            db.execute("CREATE TABLE unrelated (note TEXT)")
        mode = self.output.stat().st_mode
        with self.assertRaises(ValueError):
            export.build([self.east], self.output)
        self.assertEqual(self.query("SELECT * FROM unrelated"), [])
        self.assertEqual(self.output.stat().st_mode, mode)
        with self.assertRaises(ValueError):
            export.build([self.east], path)
        with self.assertRaises(ValueError):
            export.build([self.west], self.output)
        other = self.root / "elsewhere" / self.east.name
        other.mkdir(parents=True)
        with self.assertRaises(ValueError):
            export.build([self.east, other], self.output)

    def test_first_publication_keeps_a_file_created_meanwhile(self):
        self.write(self.east, "person-register.csv", ["person_id"], ["P1"])
        self.write(self.west, "person-register.csv", ["person_id"], ["P2"])
        other = self.root / "other.sqlite"
        export.build([self.west], other)
        chmod = Path.chmod

        def racing_chmod(path, mode, **kwargs):
            # Another program creates the output just before the snapshot is published.
            if path.name == "snapshot.sqlite" and not self.output.exists():
                self.output.write_bytes(contents)
            return chmod(path, mode, **kwargs)

        for links in (True, False):
            for contents in (b"written by another program", other.read_bytes()):
                with self.subTest(hard_links=links, size=len(contents)):
                    self.output.unlink(missing_ok=True)
                    with patch.object(Path, "chmod", racing_chmod), \
                            patch.object(export.os, "link", export.os.link if links else self.no_link):
                        with self.assertRaises(FileExistsError):
                            export.build([self.east], self.output)
                    self.assertEqual(self.output.read_bytes(), contents)

    @staticmethod
    def no_link(source, target):
        raise PermissionError("hard links unsupported")

    def test_first_publication_without_hard_links(self):
        self.write(self.east, "person-register.csv", ["person_id"], ["P1"])
        with patch.object(export.os, "link", self.no_link):
            export.build([self.east], self.output)
        self.assertEqual(self.query("SELECT person_id FROM persons"), [("P1",)])
        self.assertEqual(self.query("PRAGMA application_id"), [(export.APPLICATION_ID,)])
        if os.name == "posix":
            self.assertEqual(self.output.stat().st_mode & 0o077, 0)
        self.assertEqual(list(self.root.glob("tmp*")), [])

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits")
    def test_rebuild_restores_private_permissions(self):
        self.write(self.east, "person-register.csv", ["person_id"], ["P1"])
        export.build([self.east], self.output)
        self.output.chmod(0o644)
        self.write(self.east, "person-register.csv", ["person_id"], ["P2"])
        export.build([self.east], self.output)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.query("SELECT person_id FROM persons"), [("P2",)])

    def test_rebuild_refuses_hard_linked_snapshot_and_sidecars(self):
        self.write(self.east, "person-register.csv", ["person_id"], ["P1"])
        self.write(self.west, "person-register.csv", ["person_id"], ["P2"])
        for suffix in ("", "-wal", "-shm", "-journal"):
            with self.subTest(suffix=suffix):
                output = self.root / f"case{suffix}.sqlite"
                export.build([self.east], output)
                original = output.read_bytes()
                path = output.with_name(output.name + suffix)
                if suffix:
                    path.write_bytes(b"unrelated data")
                    path.chmod(0o600)
                alias = output.with_suffix(".alias")
                os.link(path, alias)
                before = alias.read_bytes()
                with self.assertRaises(ValueError):
                    export.build([self.west], output)
                self.assertTrue(path.samefile(alias))
                self.assertEqual(alias.read_bytes(), before)
                self.assertEqual(output.read_bytes(), original)

    def test_orphan_sidecar_preserved_before_first_publication(self):
        self.write(self.east, "person-register.csv", ["person_id"], ["P1"])
        for path in export.sidecars(self.output):
            with self.subTest(path=path):
                path.write_bytes(b"existing")
                with self.assertRaises(FileExistsError):
                    export.build([self.east], self.output)
                self.assertEqual(path.read_bytes(), b"existing")
                self.assertFalse(self.output.exists())
                path.unlink()

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits")
    def test_new_wal_files_private_at_first_write_connection(self):
        self.write(self.east, "person-register.csv", ["person_id"], ["P1"])
        export.build([self.east], self.output)
        with closing(sqlite3.connect(self.output)) as db:
            db.execute("PRAGMA journal_mode=WAL")
        self.output.chmod(0o644)
        wal, shm, _ = export.sidecars(self.output)
        self.assertFalse(wal.exists() or shm.exists())
        connect = sqlite3.connect
        modes = []

        def observe(database, **options):
            db = connect(database, **options)
            if database == self.output.as_uri() + "?mode=rw":
                db.execute("SELECT COUNT(*) FROM persons").fetchone()
                modes.extend(path.stat().st_mode & 0o777 for path in (self.output, wal, shm))
            return db

        with patch.object(export.sqlite3, "connect", observe):
            export.build([self.east], self.output)
        self.assertEqual(modes, [0o600, 0o600, 0o600])

    def test_snapshot_rebuild_with_open_wal_reader(self):
        self.write(self.east, "person-register.csv", ["person_id"], ["P1"])
        export.build([self.east], self.output)
        with closing(sqlite3.connect(self.output)) as reader:
            reader.execute("PRAGMA journal_mode=WAL")
            reader.execute("BEGIN")
            self.assertEqual(reader.execute("SELECT person_id FROM persons").fetchone(), ("P1",))
            wal, shm, _ = export.sidecars(self.output)
            if os.name == "posix":
                for path in (wal, shm):
                    path.chmod(0o644)
            self.write(self.east, "person-register.csv", ["person_id"], ["P2"])
            export.build([self.east], self.output)
            self.assertEqual(reader.execute("SELECT person_id FROM persons").fetchone(), ("P1",))
            if os.name == "posix":
                for path in (wal, shm):
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            reader.rollback()
            self.assertEqual(reader.execute("SELECT person_id FROM persons").fetchone(), ("P2",))

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits")
    def test_busy_rollback_journal_is_private_and_writer_keeps_its_lock(self):
        self.write(self.east, "person-register.csv", ["person_id"], ["P1"])
        export.build([self.east], self.output)
        journal = self.output.with_name(self.output.name + "-journal")
        with closing(sqlite3.connect(self.output)) as writer, patch.object(export, "PUBLISH_TIMEOUT", 0):
            writer.execute("UPDATE persons SET notes = 'pending'")
            journal.chmod(0o644)
            with self.assertRaises(ValueError):
                export.build([self.east], self.output)
            self.assertEqual(journal.stat().st_mode & 0o777, 0o600)
            writer.rollback()
        self.assertEqual(self.query("SELECT person_id FROM persons"), [("P1",)])

    def test_busy_database_remains_usable_after_retry(self):
        self.write(self.east, "person-register.csv", ["person_id"], ["P1"])
        export.build([self.east], self.output)
        self.write(self.east, "person-register.csv", ["person_id"], ["P2"])
        with closing(sqlite3.connect(self.output)) as writer, patch.object(export, "PUBLISH_TIMEOUT", 0):
            writer.execute("BEGIN IMMEDIATE")
            with self.assertRaises(ValueError):
                export.build([self.east], self.output)
            self.assertEqual(writer.execute("SELECT person_id FROM persons").fetchone(), ("P1",))
            writer.rollback()
        export.build([self.east], self.output)
        self.assertEqual(self.query("SELECT person_id FROM persons"), [("P2",)])

    def test_history_errors_and_linked_registers_leave_no_output(self):
        self.write(self.east, "claims-register.csv", ["claim_id"], ["C1"])
        history = self.write(self.east, "claims-history.csv", ["claim_id", "seq", "text"],
                             ["C1", "bad", "Fictional text"])
        with self.assertRaisesRegex(ValueError, "claims-history.csv:2"):
            export.build([self.east], self.output)
        self.assertFalse(self.output.exists())
        history.unlink()
        source = self.write(self.west, "person-register.csv", ["person_id"], ["P1"])
        try:
            (self.east / "person-register.csv").symlink_to(source)
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaises(ValueError):
            export.build([self.east], self.output)
        self.assertFalse(self.output.exists())
