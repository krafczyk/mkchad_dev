"""R19 parent capture, accounting and interrupted exact-set recovery contracts."""
import importlib.util
import copy
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]


class RehearsalTests(unittest.TestCase):
    """Exercise real files/SQLite; native execution is an explicit CLI opt-in."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("rehearsal", ROOT / "deploy/opencode_v2_rehearsal.py")
        self.driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.driver)
        self.temp = tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"])
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "main.db").write_bytes(b"original-main")
        (self.root / "config.json").write_bytes(b"original-config")
        self.names = ["main.db", "main.db-wal", "main.db-shm", "main.db-journal", "config.json"]

    def capture(self):
        return self.driver.capture(self.root, self.names, self.root / "retained")

    def test_capture_records_absence_and_exact_bytes(self):
        manifest = self.capture()
        self.assertIsNone(manifest["files"]["main.db-wal"])
        self.assertEqual((self.root / "retained/main.db").read_bytes(), b"original-main")
        self.assertEqual(manifest["historical_completeness"], "unproven before capture")

    def test_capture_refuses_change_in_sidecar_after_copy(self):
        def changed():
            (self.root / "main.db-wal").write_bytes(b"new committed WAL")
        with self.assertRaisesRegex(self.driver.RehearsalError, "changed"):
            self.driver.capture(self.root, self.names, self.root / "retained", after_copy=changed)

    def test_capture_refuses_outside_and_duplicate_paths(self):
        for paths in [["../outside"], ["main.db", "main.db"]]:
            with self.assertRaises(self.driver.RehearsalError):
                self.driver.capture(self.root, paths, self.root / "bad")

    def test_interrupted_restore_resumes_whole_set_including_absences(self):
        self.capture()
        (self.root / "main.db").write_bytes(b"divergent-v2")
        (self.root / "main.db-wal").write_bytes(b"divergent-wal")
        (self.root / "config.json").write_bytes(b"v2-config")
        operation = self.driver.begin_restore(self.root, self.root / "retained", self.names)
        with self.assertRaisesRegex(self.driver.RehearsalError, "incomplete"):
            self.driver.recover(operation, "resume", interrupt_after=1)
        self.assertEqual(json.loads(operation.read_text())["status"], "incomplete")
        self.driver.recover(operation, "resume")
        self.assertEqual((self.root / "main.db").read_bytes(), b"original-main")
        self.assertEqual((self.root / "config.json").read_bytes(), b"original-config")
        self.assertFalse((self.root / "main.db-wal").exists())
        self.assertEqual((operation.parent / "divergent/main.db-wal").read_bytes(), b"divergent-wal")
        self.assertEqual(json.loads(operation.read_text())["status"], "restored")

    def test_interrupted_restore_can_rollback_exact_divergent_set(self):
        self.capture()
        (self.root / "main.db").write_bytes(b"v2")
        operation = self.driver.begin_restore(self.root, self.root / "retained", self.names)
        with self.assertRaises(self.driver.RehearsalError):
            self.driver.recover(operation, "resume", interrupt_after=1)
        self.driver.recover(operation, "rollback")
        self.assertEqual((self.root / "main.db").read_bytes(), b"v2")
        self.assertEqual(json.loads(operation.read_text())["status"], "rolled-back-to-divergent")

    def test_recovery_refuses_unknown_target_or_changed_retained_material(self):
        self.capture()
        (self.root / "main.db").write_bytes(b"v2")
        operation = self.driver.begin_restore(self.root, self.root / "retained", self.names)
        (self.root / "config.json").write_bytes(b"concurrent-edit")
        with self.assertRaisesRegex(self.driver.RehearsalError, "unrecorded"):
            self.driver.recover(operation, "resume")
        self.assertEqual((self.root / "main.db").read_bytes(), b"v2")

    def test_missing_retained_file_blocks_before_first_move(self):
        self.capture()
        (self.root / "retained/config.json").unlink()
        with self.assertRaises(self.driver.RehearsalError):
            self.driver.begin_restore(self.root, self.root / "retained", self.names)

    def test_restore_preparation_restarts_without_discarding_partial_evidence(self):
        real_capture, real_json = self.driver.capture, self.driver._json
        for boundary in ("directory", "capture", "journal-write", "publication"):
            with self.subTest(boundary=boundary), tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as directory:
                self.root = Path(directory)
                (self.root / "main.db").write_bytes(b"original-main")
                (self.root / "config.json").write_bytes(b"original-config")
                self.capture()
                (self.root / "main.db").write_bytes(b"divergent-v2")
                def interrupted_capture(root, names, destination):
                    if boundary == "directory":
                        raise InterruptedError("directory boundary")
                    if boundary == "capture":
                        destination.mkdir()
                        (destination / "partial").write_bytes(b"retained partial evidence")
                        raise InterruptedError("capture boundary")
                    return real_capture(root, names, destination)
                def interrupted_json(path, value):
                    if path.name == "operation.json" and boundary == "journal-write":
                        path.with_name("operation.json.writing").write_bytes(b"partial journal")
                        raise InterruptedError("journal write boundary")
                    real_json(path, value)
                    if path.name == "operation.json":
                        raise InterruptedError("completed journal before directory publication")
                with mock.patch.object(self.driver, "capture", side_effect=interrupted_capture), \
                     mock.patch.object(self.driver, "_json", side_effect=interrupted_json):
                    with self.assertRaises(InterruptedError):
                        self.driver.begin_restore(self.root, self.root / "retained", self.names)
                partials = {p: p.read_bytes() for directory in self.root.iterdir()
                            if directory.name.startswith("restore-")
                            for p in directory.rglob("*") if p.is_file()}
                self.assertEqual((self.root / "main.db").read_bytes(), b"divergent-v2")
                operation = self.driver.begin_restore(self.root, self.root / "retained", self.names)
                self.driver.recover(operation, "resume")
                self.driver.recover(operation, "rollback")
                self.assertEqual((self.root / "main.db").read_bytes(), b"divergent-v2")
                for path, value in partials.items():
                    self.assertEqual(path.read_bytes(), value)

    def test_legacy_partial_preparation_is_retained_and_published_journal_never_replaced(self):
        self.capture()
        orphan = self.root / "restore-operation/divergent"
        orphan.mkdir(parents=True)
        (orphan / "partial").write_bytes(b"old incomplete capture")
        (self.root / "main.db").write_bytes(b"v2")
        operation = self.driver.begin_restore(self.root, self.root / "retained", self.names)
        journal = operation.read_bytes()
        with self.assertRaisesRegex(self.driver.RehearsalError, "published"):
            self.driver.begin_restore(self.root, self.root / "retained", self.names)
        self.assertEqual(operation.read_bytes(), journal)
        self.assertTrue(any((d / "divergent/partial").read_bytes() == b"old incomplete capture" for d in self.root.iterdir()
                            if d.name.startswith("restore-preparation-")))

    def test_auxiliary_absent_compatible_incompatible_overlap(self):
        main = {"project": [], "session": [{"id": "ses_main"}], "message": [], "part": []}
        self.assertEqual(self.driver.preflight_auxiliary(main, None), "absent")
        with self.assertRaisesRegex(self.driver.RehearsalError, "sidecars without main"):
            self.driver.preflight_auxiliary(main, None, sidecars_present=True)
        compatible = self.driver.auxiliary_fixture("/synthetic/project")
        self.assertEqual(self.driver.preflight_auxiliary(main, compatible), "compatible-disjoint")
        with self.assertRaises(self.driver.RehearsalError):
            self.driver.preflight_auxiliary(main, {"unrelated": []})
        compatible["session"][0]["id"] = "ses_main"
        with self.assertRaisesRegex(self.driver.RehearsalError, "overlap"):
            self.driver.preflight_auxiliary(main, compatible)

    def test_auxiliary_sidecar_change_blocks_capture(self):
        auxiliary = self.root / "opencode-next.db"
        auxiliary.write_bytes(b"synthetic auxiliary main")
        names = ["opencode-next.db" + suffix for suffix in ("", "-wal", "-shm", "-journal")]
        def changed():
            (self.root / "opencode-next.db-wal").write_bytes(b"new auxiliary WAL")
        with self.assertRaisesRegex(self.driver.RehearsalError, "changed"):
            self.driver.capture(self.root, names, self.root / "retained-aux", after_copy=changed)

    def test_inventory_reads_real_sqlite_without_creating_missing_db(self):
        database = self.root / "source.db"
        with contextlib.closing(sqlite3.connect(database)) as db, db:
            db.execute("CREATE TABLE message(id TEXT, data TEXT)")
            db.execute("INSERT INTO message VALUES ('required', 'not silently lost')")
        self.assertEqual(self.driver.inventory(database)["message"][0]["id"], "required")
        with self.assertRaises(sqlite3.OperationalError):
            self.driver.inventory(self.root / "missing.db")
        self.assertFalse((self.root / "missing.db").exists())

    def test_warning_free_omission_and_metadata_only_preservation_block(self):
        source = {"message": [{"id": "required", "session_id": "s", "time_created": 1,
                               "time_updated": 2, "data": json.dumps({"role": "user"})}],
                  "part": [{"id": "p", "message_id": "required", "session_id": "s",
                            "data": json.dumps({"type": "subtask", "prompt": "required prompt", "agent": "build", "description": "d"})}],
                  "session": [], "project": [], "event": [], "event_sequence": []}
        for outputs in [[], [{"id": "required", "session_id": "s", "type": "system", "seq": 0,
                              "time_created": 1, "time_updated": 2,
                              "data": json.dumps({"text": "transformed", "metadata": {"mkchadV1": {"sources": []}}})}]]:
            with self.assertRaises(self.driver.RehearsalError):
                self.driver.reconcile(source, {"session_message": outputs}, {})

    def _history_case(self):
        message = {"id": "required", "session_id": "s", "time_created": 1, "time_updated": 2,
                   "data": json.dumps({"role": "user", "time": {"created": 1}})}
        part = {"id": "p", "message_id": "required", "session_id": "s",
                "data": json.dumps({"type": "subtask", "prompt": "required prompt", "agent": "build", "description": "d"})}
        session = {"id": "s", "project_id": "p", "directory": "/synthetic", "permission": json.dumps([
            {"permission": "read", "pattern": "*", "action": "deny"}]), "revert": '{"messageID":"required"}'}
        source = {"message": [message], "part": [part], "session": [session], "project": [{"id": "p"}],
                  "event": [{"id": "old-event", "aggregate_id": "s", "seq": 7}],
                  "event_sequence": [{"aggregate_id": "s", "seq": 7}]}
        data = {"text": 'Recorded V1 subtask (history only; not scheduled)\n\n{"id":"p","messageID":"required","sessionID":"s","type":"subtask","prompt":"required prompt","agent":"build","description":"d"}',
                "description": "Recorded V1 subtask history", "time": {"created": 1},
                "metadata": {"mkchadV1": {"messageID": "required", "partIDs": ["p"], "sources": [
                    {"messageID": "required", "data": json.loads(message["data"]),
                     "parts": [{"partID": "p", "data": json.loads(part["data"])}]}]}}}
        projected = dict(session, permission='[{"action":"read","resource":"*","effect":"deny"}]')
        output = {"session_message": [dict(message, type="system", seq=0, data=json.dumps(data))],
                  "message": [dict(message)], "part": [dict(part)],
                  "session_v2": [projected], "project": [{"id": "p"}], "event": [],
                  "event_sequence": [{"aggregate_id": "s", "seq": 0}], "session_inbox": [], "session_pending": [],
                  "instruction_state": [], "instruction_entry": [], "instruction_blob": []}
        return source, output

    def test_source_first_ledger_proves_inert_history_and_removed_event_accounting(self):
        source, output = self._history_case()
        ledger = self.driver.reconcile(source, output, {})
        self.assertEqual(ledger["history"][0]["source_parts"], ["p"])
        self.assertEqual(ledger["history"][0]["rule"], "inert-subtask")
        self.assertEqual(ledger["removed_old_events"], source["event"])
        self.assertEqual(ledger["watermark"][0]["seq"], 0)

    def test_intact_accounting_metadata_does_not_approve_missing_visible_prompt(self):
        source, output = self._history_case()
        data = json.loads(output["session_message"][0]["data"])
        data["text"] = "transformed"
        output["session_message"][0]["data"] = json.dumps(data)
        with self.assertRaisesRegex(self.driver.RehearsalError, "visible preservation"):
            self.driver.reconcile(source, output, {})

    def test_revert_permission_payload_watermark_and_unknown_table_loss_block(self):
        source, output = self._history_case()
        cases = []
        changed = copy.deepcopy(output)
        changed["session_v2"][0]["revert"] = None
        cases.append((source, changed))
        changed = copy.deepcopy(output)
        changed["session_v2"][0]["permission"] = "[]"
        cases.append((source, changed))
        changed = copy.deepcopy(output)
        changed["event_sequence"][0]["seq"] = 99
        cases.append((source, changed))
        changed = copy.deepcopy(source)
        changed["required_extra_state"] = [{"id": "unavailable"}]
        cases.append((changed, output))
        changed = copy.deepcopy(output)
        payload = json.loads(changed["session_message"][0]["data"])
        payload["metadata"]["mkchadV1"]["sources"][0]["parts"] = []
        changed["session_message"][0]["data"] = json.dumps(payload)
        cases.append((source, changed))
        for before, after in cases:
            with self.subTest(source=before.keys(), changed=after.keys()):
                with self.assertRaises(self.driver.RehearsalError):
                    self.driver.reconcile(before, after, {})

    def test_malformed_source_json_is_not_accepted(self):
        source, output = self._history_case()
        source["part"][0]["data"] = "{broken"
        with self.assertRaises(json.JSONDecodeError):
            self.driver.reconcile(source, output, {})

    def test_captured_auth_file_requires_native_key_mapping_not_empty_sql_inventory(self):
        source, output = self._history_case()
        source["credential"] = []
        auth = self.root / "auth.json"
        auth.write_text('{"fixture":{"type":"api","key":"u28-synthetic-unused"}}')
        credential = {"id": "cred_generated", "integration_id": "fixture", "label": "API key",
                      "value": '{"type":"key","key":"u28-synthetic-unused"}'}
        database = self.root / "credential.db"
        with contextlib.closing(sqlite3.connect(database)) as db:
            db.execute("CREATE TABLE credential(id, integration_id, label, value)")
        for rows in ([], [dict(credential, value='{"type":"key","key":"altered"}')],
                     [dict(credential, integration_id="other")]):
            with self.subTest(rows=rows):
                with contextlib.closing(sqlite3.connect(database)) as db, db:
                    db.execute("DELETE FROM credential")
                    for row in rows:
                        db.execute("INSERT INTO credential VALUES (?,?,?,?)", tuple(row.values()))
                output["credential"] = self.driver.inventory(database)["credential"]
                with self.assertRaisesRegex(self.driver.RehearsalError, "credential"):
                    self.driver.reconcile(source, output, {}, captured_auth=auth)
        output["credential"] = [credential]
        ledger = self.driver.reconcile(source, output, {}, captured_auth=auth)
        self.assertEqual(ledger["credentials"][0]["output"], "cred_generated")

    def _transfer_case(self, fault=None):
        project = self.root / "fixture-project"
        project.mkdir()
        (project / "required.txt").write_bytes(b"checkout bytes")
        sid = self.driver.SID
        baseline = {
            "project": [{"id": "main", "worktree": str(project), "sandboxes": "[]", "time_updated": 2},
                        {"id": "aux", "worktree": "/auxiliary", "sandboxes": "[]", "time_updated": 3}],
            "session_v2": [{"id": sid, "project_id": "main", "directory": str(project), "title": "later title",
                            "permission": '[{"action":"read","resource":"*","effect":"deny"}]',
                            "revert": '{"messageID":"required"}', "time_updated": 80},
                           {"id": "aux-session", "project_id": "aux", "directory": "/auxiliary", "title": "aux title",
                            "permission": "aux deny", "revert": None, "time_updated": 2}],
            "session_message": [{"id": "required", "session_id": sid, "data": "history"},
                                {"id": "aux-message", "session_id": "aux-session", "data": "aux history"}],
            "instruction_state": [], "instruction_entry": [], "instruction_blob": [],
            "event_sequence": [{"aggregate_id": sid, "seq": 6}, {"aggregate_id": "aux-session", "seq": 0}],
            "worktree": [], "project_directory": []}
        database = self.root / "source.db"
        with contextlib.closing(sqlite3.connect(database)) as db, db:
            for table, rows in baseline.items():
                columns = list(rows[0]) if rows else ["id"]
                db.execute(f'CREATE TABLE "{table}" (' + ','.join('"' + key + '"' for key in columns) + ')')
                for row in rows:
                    db.execute(f'INSERT INTO "{table}" VALUES (' + ','.join('?' for _ in columns) + ')', tuple(row.values()))
        baseline = self.driver.inventory(database)
        imports = []
        def remove_selected(db):
            db.execute("DELETE FROM session_v2 WHERE id=?", (sid,))
            db.execute("DELETE FROM session_message WHERE session_id=?", (sid,))
            db.execute("DELETE FROM event_sequence WHERE aggregate_id=?", (sid,))
        def command(root, name, argv, **kwargs):
            if name == "db-port-identity":
                return "48fe2862579b95ec4eaabaa3333658bfaec69ac7"
            copied = root / "transfer.db"
            if name == "transfer-export":
                (root / "export").mkdir()
                with contextlib.closing(sqlite3.connect(copied)) as db, \
                     contextlib.closing(sqlite3.connect(root / "export/archive.sqlite")) as archive:
                    db.backup(archive)
                    if fault == "omitted-archive-session":
                        remove_selected(archive)
                        archive.commit()
                return ""
            with contextlib.closing(sqlite3.connect(copied)) as db, db:
                if name == "transfer-destination-prune":
                    remove_selected(db)
                elif name.startswith("transfer-import-"):
                    imports.append(self.driver.inventory(copied))
                    with contextlib.closing(sqlite3.connect(root / "export/archive.sqlite")) as archive:
                        if archive.execute("SELECT 1 FROM session_v2 WHERE id=?", (sid,)).fetchone():
                            remove_selected(db)
                            for table, column in (("session_v2", "id"), ("session_message", "session_id"), ("event_sequence", "aggregate_id")):
                                for row in archive.execute(f'SELECT * FROM "{table}" WHERE "{column}"=?', (sid,)):
                                    db.execute(f'INSERT INTO "{table}" VALUES (' + ','.join('?' for _ in row) + ')', row)
                elif name == "structured-move":
                    destination = str(root / "moved/fixture-project")
                    db.execute("UPDATE session_v2 SET directory=? WHERE id=?", (destination, sid))
                    if fault != "project-placement":
                        db.execute("UPDATE project SET worktree=? WHERE id='main'", (destination,))
                    if fault in ("title", "permission", "revert", "project_id", "time_updated"):
                        damaged = {"title": "old title", "permission": "[]", "revert": None,
                                   "project_id": "aux", "time_updated": 1}[fault]
                        db.execute(f'UPDATE session_v2 SET "{fault}"=? WHERE id=?', (damaged, sid))
                    if fault == "auxiliary":
                        db.execute("UPDATE session_v2 SET title='lost' WHERE id='aux-session'")
                    if fault == "missing-session":
                        db.execute("DELETE FROM session_v2 WHERE id='aux-session'")
                    if fault == "extra-project":
                        db.execute("INSERT INTO project VALUES ('extra','/unexpected','[]',1)")
            return ""
        report = {}
        with mock.patch.object(self.driver, "_command", side_effect=command), \
             mock.patch.object(self.driver, "_server", return_value=contextlib.nullcontext(None)), \
             mock.patch.object(self.driver, "_api_history", return_value={}):
            self.driver._transfer_move(self.root, database, project, baseline, report)
        self.assertEqual(self.driver.inventory(database), baseline)
        return imports, report

    def test_move_rejects_nonplacement_loss_identity_set_and_auxiliary_changes(self):
        for fault in ("title", "permission", "revert", "project_id", "time_updated", "project-placement",
                      "auxiliary", "missing-session", "extra-project"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as directory:
                self.root = Path(directory)
                with self.assertRaisesRegex(self.driver.RehearsalError, "structured move"):
                    self._transfer_case(fault)

    def test_transfer_reconstructs_absent_history_then_is_idempotent(self):
        imports, report = self._transfer_case()
        self.assertFalse(any(row["id"] == self.driver.SID for row in imports[0]["session_v2"]))
        self.assertTrue(any(row["id"] == self.driver.SID for row in imports[1]["session_v2"]))
        self.assertTrue(report["transfer"]["reconstructed_from_archive"])

    def test_archive_omitting_required_session_cannot_pass_using_prepopulated_target(self):
        with self.assertRaisesRegex(self.driver.RehearsalError, "transfer"):
            self._transfer_case("omitted-archive-session")

    def _recovery_fixture(self, label, *, bound=True):
        self.driver.TASK = self.root / "task"
        run = self.driver.TASK / "runs" / label
        run.mkdir(parents=True)
        (run / "d").mkdir()
        (run / "d/fixture.db").write_bytes(b"original synthetic database")
        self.driver.capture(run, ["d/fixture.db"], run / "retained-v1")
        (run / "d/fixture.db").write_bytes(b"divergent database")
        partial = run / "restore-operation/divergent"
        partial.mkdir(parents=True)
        (partial / "partial").write_bytes(b"interrupted pre-journal capture")
        report = {"retained": str(run / "retained-v1") if bound else "/outside/retained-v1",
                  "source_inventory": str(run / "source-inventory.json"), "auxiliary": "absent",
                  "identities": {"v1_sha256": self.driver.V1_SHA, "v2_sha256": self.driver.V2_SHA}}
        (run / "rehearsal-result.json").write_text(json.dumps(report))
        (run / "source-inventory.json").write_text(json.dumps({"main": {"session": [
            {"id": self.driver.SID, "directory": str(run / "fixture-project")} ]}}))
        return run

    def test_documented_host_label_recovers_exact_generated_run_before_journal(self):
        label = "host-parent-compiled-01"
        run = self._recovery_fixture(label)
        with mock.patch.object(self.driver, "_runner_root"):
            operation = self.driver.recover_run(label, "resume")
        self.assertEqual((run / "d/fixture.db").read_bytes(), b"original synthetic database")
        self.assertEqual(operation, run / "restore-operation/operation.json")
        self.assertEqual(json.loads(operation.read_text())["root"], str(run))
        self.assertTrue(any((d / "divergent/partial").read_bytes() == b"interrupted pre-journal capture"
                            for d in run.iterdir() if d.name.startswith("restore-preparation-")))

    def test_recovery_helper_refuses_misbound_fixture(self):
        self._recovery_fixture("parent-misbound", bound=False)
        with mock.patch.object(self.driver, "_runner_root"), self.assertRaises(self.driver.RehearsalError):
            self.driver.recover_run("parent-misbound", "resume")

    def test_recovery_helper_refuses_path_labels(self):
        for label in ("", "../outside", "host/parent", "a" * 65, "Parent", "parent\n"):
            with self.subTest(label=label), mock.patch.object(self.driver, "_runner_root"):
                with self.assertRaisesRegex(self.driver.RehearsalError, "invalid U28 run label"):
                    self.driver.recover_run(label, "resume")

    def test_run_recovery_requires_known_direction_and_isolated_runner(self):
        with self.assertRaisesRegex(self.driver.RehearsalError, "unknown recovery direction"):
            self.driver.recover_run("parent-run", "retry")
        self.driver.TASK = self.root / "task"
        with self.assertRaisesRegex(self.driver.RehearsalError, "existing U28 runner required"):
            self.driver.recover_run("parent-run", "resume")

    def test_tracked_cli_exposes_run_recovery(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "deploy/opencode_v2_rehearsal.py"), "--help"],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--recover-run", result.stdout)

    def _cli(self, *args):
        output = io.StringIO()
        with mock.patch.object(sys, "argv", ["opencode_v2_rehearsal.py", *args]), \
             mock.patch.object(self.driver, "_runner_root"), contextlib.redirect_stdout(output):
            self.driver.main()
        return output.getvalue()

    def test_run_cli_recovers_real_sqlite_and_absences_then_uses_published_journal(self):
        label = "host-parent-aux-01"
        run = self._recovery_fixture(label)
        database = run / "d/fixture.db"
        database.unlink()
        with contextlib.closing(sqlite3.connect(database)) as db, db:
            db.execute("CREATE TABLE required(value TEXT)")
            db.execute("INSERT INTO required VALUES ('original')")
        # Replace this test's small byte fixture with a retained real SQLite set.
        retained = run / "retained-v1"
        shutil.rmtree(retained)
        original = self.driver.capture(run, self.driver._declared(run), retained)["files"]
        with contextlib.closing(sqlite3.connect(database)) as db, db:
            db.execute("UPDATE required SET value='divergent'")
        (run / "d/fixture.db-wal").write_bytes(b"divergent sidecar")
        (run / "c").mkdir()
        (run / "c/new-config").write_bytes(b"new divergent config")
        divergent = {name: self.driver._state(run / name) for name in self.driver._declared(run)}
        report = (run / "rehearsal-result.json").read_bytes()
        with mock.patch.object(self.driver, "compiled_rehearsal") as compiled, \
             mock.patch.object(self.driver, "_command") as command:
            result = json.loads(self._cli("--recover-run", label, "--direction", "resume"))
            operation = run / "restore-operation/operation.json"
            self.assertEqual(result, {"operation": str(operation), "status": "restored",
                                     "native_reopen": "not invoked; exact-set operation only"})
            self.driver._verify(run, original)
            self.assertFalse((run / "c/new-config").exists())
            self.assertEqual(self.driver.inventory(database)["required"], [{"value": "original"}])
            with mock.patch.object(self.driver, "begin_restore", side_effect=AssertionError("journal replaced")):
                result = json.loads(self._cli("--recover-run", label, "--direction", "rollback"))
            self.assertEqual(result["status"], "rolled-back-to-divergent")
            self.driver._verify(run, divergent)
            # The original exact-journal selector can still resume the same operation.
            result = json.loads(self._cli("--recover", str(operation), "--direction", "resume"))
            self.assertEqual(result, {"journal": str(operation), "status": "restored"})
            compiled.assert_not_called()
            command.assert_not_called()
        self.assertEqual((run / "rehearsal-result.json").read_bytes(), report)

    def test_run_recovery_refuses_missing_misbound_or_changed_evidence_without_mutation(self):
        faults = ("retained", "source_inventory", "auxiliary", "v1_sha256", "v2_sha256",
                  "session-id", "directory", "missing-report", "missing-source", "changed-donor",
                  "future-journal", "misbound-journal", "unknown-target", "changed-divergent")
        for fault in faults:
            with self.subTest(fault=fault):
                label = "parent-" + fault
                run = self._recovery_fixture(label)
                report_path = run / "rehearsal-result.json"
                report = json.loads(report_path.read_text())
                if fault in ("retained", "source_inventory", "auxiliary"):
                    report[fault] = "wrong-binding"
                elif fault in ("v1_sha256", "v2_sha256"):
                    report["identities"][fault] = "wrong-digest"
                report_path.write_text(json.dumps(report))
                source_path = run / "source-inventory.json"
                if fault in ("session-id", "directory"):
                    source = json.loads(source_path.read_text())
                    source["main"]["session"][0]["id" if fault == "session-id" else "directory"] = "wrong-binding"
                    source_path.write_text(json.dumps(source))
                if fault == "missing-report":
                    report_path.unlink()
                if fault == "missing-source":
                    source_path.unlink()
                if fault == "changed-donor":
                    (run / "retained-v1/d/fixture.db").write_bytes(b"changed donor")
                if fault in ("future-journal", "misbound-journal", "unknown-target", "changed-divergent"):
                    operation = self.driver.begin_restore(run, run / "retained-v1", self.driver._declared(run))
                    journal = json.loads(operation.read_text())
                    if fault == "future-journal":
                        journal["schema"] = 99
                    if fault == "misbound-journal":
                        journal["root"] = str(run.parent / "other")
                    operation.write_text(json.dumps(journal))
                    if fault == "unknown-target":
                        (run / "d/fixture.db-wal").write_bytes(b"unrecorded writer")
                    if fault == "changed-divergent":
                        (operation.parent / "divergent/d/fixture.db").write_bytes(b"changed divergent donor")
                before = {str(p.relative_to(run)): p.read_bytes() for p in run.rglob("*") if p.is_file()}
                with mock.patch.object(self.driver, "_runner_root"), \
                     self.assertRaises((self.driver.RehearsalError, FileNotFoundError)):
                    self.driver.recover_run(label, "resume")
                self.assertEqual({str(p.relative_to(run)): p.read_bytes() for p in run.rglob("*") if p.is_file()}, before)

    def test_cli_rejects_incompatible_selectors_before_preparation_or_launch(self):
        cases = [
            (["--recover", "/missing", "--recover-run", "parent-run", "--direction", "resume"], "one recovery selector required"),
            (["--recover", "/missing", "--compiled", "--direction", "resume"], "one explicit recovery direction required"),
            (["--recover-run", "parent-run", "--compiled", "--direction", "resume"], "one explicit recovery direction required"),
            (["--recover-run", "parent-run"], "one explicit recovery direction required"),
            (["--recover", "/missing"], "one explicit recovery direction required"),
            (["--recover-run", "parent-run", "--direction", "resume", "--auxiliary", "absent"], "--auxiliary requires --compiled"),
            (["--recover", "/missing", "--direction", "resume", "--auxiliary", "compatible"], "--auxiliary requires --compiled"),
            (["--compiled", "--direction", "rollback"], "--direction requires recovery"),
            (["--direction", "resume"], "--direction requires recovery"),
            ([], "actual compiled execution requires explicit --compiled opt-in"),
            (["--auxiliary", "compatible"], "actual compiled execution requires explicit --compiled opt-in"),
        ]
        for args, error in cases:
            with self.subTest(args=args), mock.patch.object(sys, "argv", ["driver", *args]), \
                 mock.patch.object(self.driver, "_runner_root") as runner, \
                 mock.patch.object(self.driver, "recover") as recover, \
                 mock.patch.object(self.driver, "begin_restore") as prepare, \
                 mock.patch.object(self.driver, "compiled_rehearsal") as compiled:
                with self.assertRaisesRegex(self.driver.RehearsalError, error):
                    self.driver.main()
                runner.assert_not_called()
                recover.assert_not_called()
                prepare.assert_not_called()
                compiled.assert_not_called()

    def test_compiled_cli_keeps_absent_default_and_compatible_selection(self):
        for args, auxiliary in ((["--compiled"], "absent"),
                                (["--compiled", "--auxiliary", "absent"], "absent"),
                                (["--compiled", "--auxiliary", "compatible"], "compatible")):
            with self.subTest(args=args), mock.patch.object(self.driver, "compiled_rehearsal", return_value="result") as compiled:
                self.assertEqual(self._cli(*args), "result\n")
                compiled.assert_called_once_with(auxiliary)

    def test_exact_journal_cli_keeps_path_and_direction_errors(self):
        for path, error in (("/outside/operation.json", "U28 journal required"),
                            (str(self.driver.TASK / "runs/parent-run/operation.json"), "exact U28 run journal required")):
            with self.subTest(path=path), self.assertRaisesRegex(self.driver.RehearsalError, error):
                self._cli("--recover", path, "--direction", "resume")
        with mock.patch.object(sys, "argv", ["driver", "--recover-run", "parent-run", "--direction", "retry"]), \
             contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            self.driver.main()
        self.assertEqual(error.exception.code, 2)

    def test_default_suite_needs_only_tracked_sources_without_session_artifacts(self):
        if os.environ.get("U28_PORTABLE_TEST_CHILD") == "1":
            return
        checkout = self.root / "tracked-checkout"
        for name in ("deploy/opencode_v2_rehearsal.py", "tests/test_opencode_v2_rehearsal.py",
                     "tests/fixtures/opencode_v2_migration.json"):
            target = checkout / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        # Deny session-artifact reads even on a host where the old helper exists.
        program = '''import os, sys, unittest
def without_session_artifacts(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.fsdecode(args[0])
        if path.startswith("/tmp/mkchad-v1/opencode-v2-port/u28/") and not path.startswith(os.environ["TMPDIR"] + "/"):
            raise FileNotFoundError("session artifact unavailable: " + path)
sys.addaudithook(without_session_artifacts)
suite = unittest.defaultTestLoader.discover("tests", pattern="test_opencode_v2_rehearsal.py")
sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
'''
        result = subprocess.run([sys.executable, "-B", "-c", program], cwd=checkout,
                                env=dict(os.environ, U28_PORTABLE_TEST_CHILD="1"),
                                capture_output=True, text=True, timeout=45)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_recovery_after_success_is_idempotent_but_refuses_new_sqlite_sidecar(self):
        self.capture()
        (self.root / "main.db").write_bytes(b"v2")
        operation = self.driver.begin_restore(self.root, self.root / "retained", self.names)
        self.driver.recover(operation, "resume")
        self.driver.recover(operation, "resume")
        (self.root / "main.db-wal").write_bytes(b"unexpected new writer")
        with self.assertRaisesRegex(self.driver.RehearsalError, "unrecorded"):
            self.driver.recover(operation, "resume")

    def test_real_sqlite_wal_and_complete_absence_are_retained(self):
        database = self.root / "wal.db"
        connection = sqlite3.connect(database)
        self.addCleanup(connection.close)
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("CREATE TABLE required(value TEXT)")
        connection.execute("INSERT INTO required VALUES ('committed only in WAL')")
        connection.commit()
        names = ["wal.db" + suffix for suffix in ("", "-wal", "-shm", "-journal")]
        manifest = self.driver.capture(self.root, names, self.root / "wal-retained")
        self.assertIsNotNone(manifest["files"]["wal.db-wal"])
        copied = self.driver.inventory(self.root / "wal-retained/wal.db")
        self.assertEqual(copied["required"], [{"value": "committed only in WAL"}])

    def test_external_reference_requires_real_capture_digest(self):
        source, output = self._history_case()
        source["part"][0]["data"] = json.dumps({"type": "file", "url": "file:///synthetic/required.txt",
                                              "mime": "text/plain", "filename": "required.txt"})
        for references in ({}, {"file:///synthetic/required.txt": None}, {"file:///synthetic/required.txt": "transformed"}):
            with self.assertRaisesRegex(self.driver.RehearsalError, "bytes unavailable"):
                self.driver.reconcile(source, output, references)

    def test_future_and_misbound_recovery_journal_refuse(self):
        self.capture()
        operation = self.driver.begin_restore(self.root, self.root / "retained", self.names)
        original = json.loads(operation.read_text())
        for changed in (dict(original, schema=99), dict(original, root="/outside")):
            operation.write_text(json.dumps(changed))
            with self.assertRaises(self.driver.RehearsalError):
                self.driver.recover(operation, "resume")

    def test_revert_part_boundary_is_not_blindly_approved(self):
        source, output = self._history_case()
        source["session"][0]["revert"] = '{"messageID":"required","partID":"p"}'
        output["session_v2"][0]["revert"] = source["session"][0]["revert"]
        with self.assertRaisesRegex(self.driver.RehearsalError, "revert reference"):
            self.driver.reconcile(source, output, {})

    def test_migration_boundary_interruption_retains_originals_and_explicit_incomplete_result(self):
        database = self.root / "d/fixture.db"
        database.parent.mkdir()
        project = self.root / "fixture-project"
        project.mkdir()
        def fixture(*_args):
            with contextlib.closing(sqlite3.connect(database)) as db, db:
                db.execute("CREATE TABLE required(value TEXT)")
                db.execute("INSERT INTO required VALUES ('captured before interruption')")
            return project, project / "unused-reference", {}
        def digest(path):
            return self.driver.V1_SHA if path == self.driver.V1 else self.driver.V2_SHA
        with mock.patch.object(self.driver, "_runner_root", return_value=self.root), \
             mock.patch.object(self.driver, "_fixture", side_effect=fixture), \
             mock.patch.object(self.driver, "_state_binary", side_effect=digest), \
             mock.patch.object(self.driver, "_server", side_effect=KeyboardInterrupt), \
             mock.patch.dict(os.environ, {"OPENCODE_DB": str(database)}):
            with self.assertRaises(KeyboardInterrupt):
                self.driver.compiled_rehearsal()
        result = json.loads((self.root / "rehearsal-result.json").read_text())
        self.assertEqual(result["status"], "failed-or-incomplete")
        self.assertFalse(result["full_U28_acceptance"])
        self.assertEqual(result["phase"], "captured-before-native")
        manifest = json.loads((self.root / "retained-v1/manifest.json").read_text())
        self.assertIn("d/opencode/opencode-next.db-wal", manifest["files"])
        self.assertEqual(self.driver.inventory(self.root / "retained-v1/d/fixture.db")["required"],
                         [{"value": "captured before interruption"}])


if __name__ == "__main__":
    unittest.main()
