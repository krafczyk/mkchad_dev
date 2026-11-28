"""Fixture-only U28 capture, independent preservation ledger and exact-set restore.

The CLI accepts no operator database. Compiled integration is opt-in, uses pinned
artifacts and newly generated data beneath the existing U28 runner, and retains
failed evidence. Public helpers raise RehearsalError on incomplete preservation;
SQLite/filesystem failures propagate. Quiescence is external, not discovered.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import uuid
import zlib


TASK = Path("/tmp/mkchad-v1/opencode-v2-port/u28")
REPOSITORY = Path(__file__).resolve().parents[1]
V2 = TASK / "runs/np-installed-host-acceptance-01/install/node_modules/opencode-ai/bin/opencode"
V1 = Path("/data1/matthew/mkchad-v1-tmp/opencode-v2-port/u28/v1-build/source/packages/opencode/dist/opencode-linux-x64/bin/opencode")
V2_SHA = "f39f71915310c115fc828dcb3797cf2a28165ea6ea4d545c8bda8178fd8e99ce"
V1_SHA = "5a80386fe99852e8fd1d07f76c77ef4352016c8264d43977e372c3da77d90dad"
DB_PORT = Path("/tmp/opencode-db-v1/mkchad-v1-2")
SID = "ses_u28_parent"
SIDECARS = ("", "-wal", "-shm", "-journal")
MANAGED_ROOTS = ("h", "c", "d", "s", "cd", "dd", "r", "service", "fixture-project", "auxiliary-project")
MAX_FILES = 4096
MAX_BYTES = 128 * 1024 * 1024


class RehearsalError(RuntimeError):
    """Reject incomplete capture/accounting/recovery; no acceptance is implied."""


def _require(condition, reason):
    if not condition:
        raise RehearsalError(reason)


def _visible_equal(actual, expected):
    if not isinstance(expected, str) or "\n\n{" not in expected:
        return actual == expected
    def normalize(text):
        return [json.loads(piece) if piece.startswith("{") else piece for piece in text.split("\n\n")]
    return isinstance(actual, str) and normalize(actual) == normalize(expected)


def _synthetic_id(source, used):
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    for salt in range(64):
        raw = "v1-synthetic:" + source + (":" + str(salt) if salt else "")
        value = int(hashlib.sha256(raw.encode()).hexdigest(), 16)
        suffix = ""
        for _ in range(14):
            value, digit = divmod(value, 62)
            suffix = alphabet[digit] + suffix
        identifier = source[:16] + suffix
        if identifier not in used:
            used.add(identifier)
            return identifier
    raise RehearsalError("fixture synthetic identity bound exceeded")


def _json(path, value):
    temporary = path.with_name(path.name + ".writing")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _state(path):
    if not path.exists():
        return None
    _require(path.is_file(), "declared input is not a file")
    _require(path.stat().st_size <= MAX_BYTES, "fixture input exceeds byte bound")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _names(names):
    _require(0 < len(names) <= MAX_FILES and len(names) == len(set(names)), "invalid declared file set")
    for name in names:
        path = Path(name)
        _require(not path.is_absolute() and ".." not in path.parts and str(path) == name and name != ".",
                 "declared path outside fixture")
    return sorted(names)


def capture(root, names, destination, *, after_copy=None):
    """Capture declared relative files/absences under Path root into a new directory.

    Returns a SHA256 manifest, writes manifest.json and private retained copies,
    and checks the entire set again after copying. after_copy is a deterministic
    test interruption/change seam. Raises on changed/missing/non-file inputs or
    bounds. This proves only the declared set at capture, never earlier history.
    """
    names = _names(names)
    before = {name: _state(root / name) for name in names}
    destination.mkdir(mode=0o700)
    for name, digest in before.items():
        if digest is not None:
            target = destination / name
            target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            shutil.copyfile(root / name, target)
            target.chmod(0o600)
            _require(_state(target) == digest, "input changed during capture")
    if after_copy:
        after_copy()
    _require(before == {name: _state(root / name) for name in names}, "input set changed during capture")
    manifest = {"files": before, "historical_completeness": "unproven before capture"}
    _json(destination / "manifest.json", manifest)
    return manifest


def _verify(directory, files):
    _names(list(files))
    _require(all(_state(directory / name) == digest for name, digest in files.items()), "retained set changed or missing")


def begin_restore(root, retained, names):
    """Prepare full-set restore; retain divergent files and durable recovery intent.

    root/retained are fixture Paths; names must include every retained file plus
    newly declared v2 paths. Returns the new canonical operation.json Path. A
    unique restore-preparation-* directory retains each interrupted attempt;
    only a completed capture/journal is published by directory rename. Legacy
    unpublished restore-operation directories are retained under a fresh prep
    name. A published journal refuses replacement: use recover instead. No target
    moves occur until recover; missing retained material refuses before mutation.
    """
    original = json.loads((retained / "manifest.json").read_text())["files"]
    names = _names(names)
    _require(set(original) <= set(names), "restore omits retained paths")
    original = {name: original.get(name) for name in names}
    _verify(retained, original)
    operation = root / "restore-operation"
    if operation.exists():
        _require(not (operation / "operation.json").exists(), "published restore journal exists; use recover")
        operation.rename(root / ("restore-preparation-" + uuid.uuid4().hex))
    preparation = root / ("restore-preparation-" + uuid.uuid4().hex)
    preparation.mkdir(mode=0o700)
    divergent = capture(root, names, preparation / "divergent")["files"]
    intent = {"schema": 1, "root": str(root), "retained": str(retained),
              "original": original, "divergent": divergent, "status": "incomplete",
              "direction": "resume", "completed": []}
    _json(preparation / "operation.json", intent)
    _require(not operation.exists(), "restore publication slot occupied; preparation retained")
    preparation.rename(operation)
    return operation / "operation.json"


def recover(operation, direction, *, interrupt_after=None):
    """Resume original-set restore or explicitly roll back to retained divergent v2.

    operation is the exact journal Path; direction is resume/rollback. Each target
    must equal a recorded before/after digest, including absence. All donor files
    and targets are checked before moves; intent precedes every replacement.
    interruption/failure leaves status incomplete. Returns only after full-set
    equality. interrupt_after simulates death after replacement before progress.
    """
    _require(direction in ("resume", "rollback"), "unknown recovery direction")
    intent = json.loads(operation.read_text())
    _require(intent.get("schema") == 1, "unknown restore journal")
    root, retained = Path(intent["root"]), Path(intent["retained"])
    _require(operation == root / "restore-operation/operation.json" and retained.parent == root,
             "restore journal path binding mismatch")
    original, divergent = intent["original"], intent["divergent"]
    _require(set(original) == set(divergent), "incomplete journal set")
    _verify(retained, original)
    _verify(operation.parent / "divergent", divergent)
    for name in _names(list(original)):
        _require(_state(root / name) in (original[name], divergent[name]), "unrecorded target state")
    donor = retained if direction == "resume" else operation.parent / "divergent"
    desired = original if direction == "resume" else divergent
    intent.update(status="incomplete", direction=direction, completed=[])
    _json(operation, intent)
    count = 0
    for name, digest in desired.items():
        target = root / name
        intent["pending"] = name
        _json(operation, intent)
        if _state(target) != digest:
            if digest is None:
                target.unlink(missing_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                temporary = operation.parent / "replacement"
                shutil.copyfile(donor / name, temporary)
                temporary.chmod(0o600)
                with temporary.open("rb") as stream:
                    os.fsync(stream.fileno())
                _require(_state(temporary) == digest, "donor changed during restore")
                os.replace(temporary, target)
            count += 1
            if count == interrupt_after:
                raise RehearsalError("restore incomplete: interruption after file replacement")
        intent["completed"].append(name)
        _json(operation, intent)
    _verify(root, desired)
    intent.update(status="restored" if direction == "resume" else "rolled-back-to-divergent", pending=None)
    _json(operation, intent)


def recover_run(label, direction):
    """Recover one generated U28 run, preparing its journal only when unpublished.

    label is a str matching [a-z0-9-]{1,64} beneath TASK/runs; direction is
    resume/rollback. Requires the isolated U28 runner and the exact result paths,
    accepted binary digests and generated Session identity/directory in its source
    inventory. Returns the canonical operation.json Path after full-set recovery.
    Missing/misbound evidence or changed donors/targets refuses before replacement
    (RehearsalError or filesystem/JSON errors). Preparation retains interrupted
    attempts; a published journal is reused with recover's binding/digest checks.
    Never starts a binary, retries migration or changes migration acceptance.
    """
    _require(re.fullmatch(r"[a-z0-9-]{1,64}", label), "invalid U28 run label")
    _require(direction in ("resume", "rollback"), "unknown recovery direction")
    _runner_root()
    root = TASK / "runs" / label
    retained = root / "retained-v1"
    report = json.loads((root / "rehearsal-result.json").read_text())
    _require(report.get("retained") == str(retained)
             and report.get("source_inventory") == str(root / "source-inventory.json")
             and report.get("auxiliary") in ("absent", "compatible")
             and report.get("identities", {}).get("v1_sha256") == V1_SHA
             and report.get("identities", {}).get("v2_sha256") == V2_SHA,
             "generated U28 fixture binding mismatch")
    source = json.loads((root / "source-inventory.json").read_text())
    _require(any(row["id"] == SID and row["directory"] == str(root / "fixture-project")
                 for row in source["main"]["session"]), "generated U28 source binding mismatch")
    manifest = json.loads((retained / "manifest.json").read_text())
    operation = root / "restore-operation/operation.json"
    if not operation.exists():
        operation = begin_restore(root, retained, sorted(set(manifest["files"]) | set(_declared(root))))
    recover(operation, direction)
    return operation


def inventory(database):
    """Read every row from existing SQLite Path in one bounded read-only snapshot.

    Returns table-name -> row dictionaries. Never creates a missing database;
    SQLite errors propagate. Reads can perform ordinary SQLite sidecar handling.
    Capture file bytes before invoking this on a retained SQLite working copy.
    """
    with contextlib.closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=5)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        result = {}
        for table in tables:
            quoted = '"' + table.replace('"', '""') + '"'
            rows = [dict(row) for row in db.execute(f"SELECT * FROM {quoted} LIMIT 10001")]
            _require(len(rows) <= 10000, "fixture row bound exceeded")
            result[table] = sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))
        return result


def auxiliary_fixture(directory):
    """Return a small disjoint previous-v2 fixture, not a native schema validator.

    directory is the synthetic absolute placement string. Returned three-table
    records use the pinned migrator's supported previous-v2 columns; no I/O.
    """
    return {
        "project": [{"id": "u28_aux", "worktree": directory, "time_created": 1,
                     "time_updated": 2, "sandboxes": "[]"}],
        "session": [{"id": "ses_u28_aux", "project_id": "u28_aux", "slug": "aux", "directory": directory,
                     "version": "2.0.0", "cost": 0, "tokens_input": 0, "tokens_output": 0,
                     "tokens_reasoning": 0, "tokens_cache_read": 0, "tokens_cache_write": 0,
                     "time_created": 1, "time_updated": 2}],
        "session_message": [{"id": "msg_000000000009aaaaaaaaaaaaaa", "session_id": "ses_u28_aux", "type": "user",
                             "seq": 0, "time_created": 1, "time_updated": 2,
                             "data": json.dumps({"text": "U28 auxiliary history", "time": {"created": 1}})}],
    }


def preflight_auxiliary(main, auxiliary, *, sidecars_present=False):
    """Admit only the generated previous-v2 profile or absent auxiliary input.

    Inventories are independently captured table dictionaries; sidecars_present
    records whether any auxiliary sidecar was captured. Refuse orphan sidecars,
    ambiguous
    overlap (even equal IDs), unknown/nonempty extra state and incompatible data
    before startup. This deliberately bounded fixture policy does not validate or
    extend native support for arbitrary previous-v2 databases.
    """
    if auxiliary is None:
        _require(not sidecars_present, "auxiliary sidecars without main database")
        return "absent"
    template = auxiliary_fixture("/synthetic")
    _require(set(auxiliary) == set(template), "incompatible auxiliary tables")
    for table, required in template.items():
        _require(all(set(row) == set(required[0]) for row in auxiliary[table]), "incompatible auxiliary columns")
        ids = [row["id"] for row in auxiliary[table]]
        _require(len(ids) == len(set(ids)), "duplicate auxiliary identity")
        _require(not set(ids) & {row["id"] for row in main.get(table if table != "session_message" else "message", [])},
                 "ambiguous auxiliary overlap")
    project_ids = {row["id"] for row in auxiliary["project"]}
    sessions = {row["id"] for row in auxiliary["session"]}
    _require(all(row["project_id"] in project_ids for row in auxiliary["session"]), "missing auxiliary project")
    _require(all(row["session_id"] in sessions for row in auxiliary["session_message"]), "orphan auxiliary message")
    return "compatible-disjoint"


def reconcile(source, output, captured_references, auxiliary=None, *, captured_auth=None):
    """Reconcile a source-first ledger for this generated fixture's supported rules.

    source/output are complete SQLite inventories; captured_references maps exact
    file URIs to verified retained byte digests. captured_auth is the optional Path
    of a caller-verified retained auth.json for the generated API-key-only profile;
    compiled runs always supply it. Its file-to-native Credential.Key mapping is
    required independently of SQL source credentials (no conflicting precedence
    is admitted). No arbitrary OAuth/credential migration is implemented here.
    Returns source/output mappings,
    named rule evidence, baseline/watermark/removed-event accounting. Any required
    unmatched row, unsupported part, metadata-only preservation, changed visible
    content or unavailable external bytes raises RehearsalError. No warnings,
    integrity checks, row counts or output metadata alone authorize acceptance.
    """
    ledger = []
    messages = {row["id"]: row for row in sorted(source["message"], key=lambda row: (row["time_created"], row["id"]))}
    _require(len(messages) == len(source["message"]), "duplicate source identity")
    parts = {mid: sorted([p for p in source["part"] if p["message_id"] == mid], key=lambda p: p["id"])
             for mid in messages}
    _require(all(p["message_id"] in messages and p["session_id"] == messages[p["message_id"]]["session_id"]
                 for p in source["part"]), "orphan/cross-session source part")
    expected_sources = {mid: {"messageID": mid, "data": json.loads(row["data"]),
                             "parts": [{"partID": p["id"], "data": json.loads(p["data"])} for p in parts[mid]]}
                        for mid, row in messages.items()}
    used_outputs = set()
    used_sources = set()
    split_ids = set(messages)
    expected_order = {}
    visible = output.get("session_message", [])
    for mid, original in messages.items():
        payload = expected_sources[mid]["data"]
        if payload.get("summary"):
            continue
        owned = [json.loads(p["data"]) for p in parts[mid]]
        candidates = [row for row in visible if json.loads(row["data"]).get("metadata", {}).get("mkchadV1", {}).get("messageID") == mid]
        _require(candidates, "required source message unmatched")
        accounted = [mid]
        compaction = next((p for p in owned if p.get("type") == "compaction"), None)
        summaries = [key for key, value in expected_sources.items()
                     if value["data"].get("summary") and value["data"].get("parentID") == mid]
        completed = summaries and "completed" in expected_sources[summaries[0]]["data"]["time"] and not expected_sources[summaries[0]]["data"].get("error")
        if compaction and completed:
            _require(len(summaries) == 1 and len(owned) == 1, "unaccountable compaction merge")
            _require(not compaction.get("tail_start_id"), "compaction tail rule unavailable for this fixture")
            accounted += summaries
            summary = "\n\n".join(p["data"]["text"] for p in expected_sources[summaries[0]]["parts"] if p["data"]["type"] == "text")
            expected = [(mid, "compaction", {"summary": summary, "status": "completed",
                                            "reason": "auto" if compaction["auto"] else "manual", "recent": ""})]
            rule = "completed-request-summary-merge"
        elif compaction:
            _require(len(owned) == 1, "mixed compaction unrepresentable")
            value = dict(compaction, id=parts[mid][0]["id"], messageID=mid, sessionID=original["session_id"])
            expected = [(mid, "system", {"text": "Recorded V1 compaction request (not completed; history only, no work scheduled)\n\n" + json.dumps(value, separators=(",", ":")),
                                         "description": "Recorded V1 compaction request (not completed)"})]
            rule = "inert-unfinished-compaction"
        elif payload["role"] == "assistant":
            _require(all(p["type"] == "text" for p in owned), "unavailable assistant-part rule")
            expected = [(mid, "assistant", {"content": [{"type": "text", "text": p["text"]} for p in owned],
                                            "finish": payload["finish"], "agent": payload["agent"],
                                            "cost": payload["cost"], "tokens": payload["tokens"],
                                            "model": {"id": payload["modelID"], "providerID": payload["providerID"], "variant": "default"}})]
            rule = "completed-assistant"
        else:
            _require(payload["role"] == "user", "unsupported source role")
            ordinary, synthetic, files = [], [], []
            for row, part in zip(parts[mid], owned):
                _require(part["type"] in ("text", "subtask", "file"), "unsupported required source part")
                if part["type"] == "text":
                    _require(not part.get("ignored"), "ignored required text is not approved")
                    (synthetic if part.get("synthetic") else ordinary).append(part["text"])
                elif part["type"] == "subtask" or not part["url"].startswith("data:"):
                    record = dict(part, id=row["id"], messageID=mid, sessionID=original["session_id"])
                    heading = "Recorded V1 subtask (history only; not scheduled)"
                    if part["type"] == "file":
                        _require(re.fullmatch(r"[0-9a-f]{64}", captured_references.get(part["url"]) or ""), "required external bytes unavailable")
                        heading = "Recorded V1 attachment reference (bytes not captured; no file read or fetch)"
                    ordinary.append(heading + "\n\n" + json.dumps(record, separators=(",", ":")))
                else:
                    header, content = part["url"].split(",", 1)
                    raw = base64.b64decode(content, validate=True) if header.endswith(";base64") else urllib.parse.unquote_to_bytes(content)
                    files.append({"data": base64.b64encode(raw).decode(), "mime": part["mime"],
                                  "source": {"type": "inline"}, "name": part["filename"]})
            only_subtask = owned and all(p["type"] == "subtask" for p in owned)
            fields = {"text": "\n\n".join(ordinary)}
            if files:
                fields["files"] = files
            if only_subtask:
                fields["description"] = "Recorded V1 subtask history"
            expected = [(mid, "system" if only_subtask else "user", fields)]
            if synthetic:
                split = [row for row in candidates if row["type"] == "synthetic"]
                _require(len(split) == 1 and split[0]["id"] == _synthetic_id(mid, split_ids), "missing/ambiguous synthetic split identity")
                expected.append((split[0]["id"], "synthetic", {"text": "\n\n".join(synthetic)}))
            rule = "inert-subtask" if only_subtask else "user-reference-and-synthetic-split"
        _require(len(candidates) == len(expected), "unexpected transformed outputs")
        for identifier, kind, fields in expected:
            matches = [row for row in candidates if row["id"] == identifier and row["type"] == kind]
            _require(len(matches) == 1, "required output identity/type missing")
            row = matches[0]
            data = json.loads(row["data"])
            for key, value in fields.items():
                _require(_visible_equal(data.get(key), value), f"visible preservation condition failed: {mid}/{rule}/{key}")
            _require(data["metadata"]["mkchadV1"] == {"messageID": mid, "partIDs": [p["id"] for p in parts[mid]],
                                                     "sources": [expected_sources[key] for key in accounted]}, "source payload accounting failed")
            _require(row["session_id"] == original["session_id"] and row["time_created"] == original["time_created"], "output placement/time changed")
            expected_updated = max(messages[key]["time_updated"] for key in accounted)
            _require(row["time_updated"] == expected_updated, "output update time changed")
            expected_time = {"created": original["time_created"]}
            if kind == "assistant" and "completed" in payload["time"]:
                expected_time["completed"] = original["time_updated"]
            _require(data.get("time") == expected_time, "output completion time changed")
            used_outputs.add(identifier)
        used_sources.update(accounted)
        expected_order.setdefault(original["session_id"], []).extend(row[0] for row in expected)
        ledger.append({"sources": accounted, "source_parts": [p["id"] for key in accounted for p in parts[key]],
                       "outputs": [row[0] for row in expected], "rule": rule, "preservation_verified": True})
    _require(used_sources == set(messages), "required summary source unmatched")
    for session_id, expected_ids in expected_order.items():
        actual_ids = [row["id"] for row in sorted(visible, key=lambda row: row["seq"]) if row["session_id"] == session_id]
        _require(actual_ids == expected_ids, "source order or split adjacency changed")
    session_ledger = []
    for table, target in (("project", "project"), ("session", "session_v2")):
        for original in source[table]:
            matches = [row for row in output.get(target, []) if row["id"] == original["id"]]
            _require(len(matches) == 1, "required identity missing")
            projected = matches[0]
            if table == "project":
                _require(all(projected.get(key) == value for key, value in original.items()), "project changed")
            else:
                derived = {"agent", "model", "permission", "revert", "cost", "time_compacting",
                           "tokens_input", "tokens_output", "tokens_reasoning", "tokens_cache_read", "tokens_cache_write"}
                for key, value in original.items():
                    if key not in derived:
                        _require(projected.get(key) == value, "session identity/placement changed: " + key)
                revert = json.loads(original["revert"] or "null")
                _require(revert is None or (set(revert) == {"messageID"} and revert["messageID"] in used_outputs),
                         "fixture revert reference rule unavailable")
                _require(json.loads(projected["revert"] or "null") == json.loads(original["revert"] or "null"), "revert boundary lost")
                rules = json.loads(original["permission"] or "null")
                _require(rules == [{"permission": "read", "pattern": "*", "action": "deny"}], "fixture permission equivalence unavailable")
                _require(json.loads(projected["permission"]) == [{"action": "read", "resource": "*", "effect": "deny"}], "permission changed")
                assistants = [json.loads(row["data"]) for row in messages.values()
                              if row["session_id"] == original["id"] and json.loads(row["data"])["role"] == "assistant"]
                for key, path in {"cost": ("cost",), "tokens_input": ("tokens", "input"), "tokens_output": ("tokens", "output"),
                                  "tokens_reasoning": ("tokens", "reasoning"), "tokens_cache_read": ("tokens", "cache", "read"),
                                  "tokens_cache_write": ("tokens", "cache", "write")}.items():
                    if key in original:
                        total = 0
                        for assistant in assistants:
                            value = assistant
                            for field in path:
                                value = value[field]
                            total += value
                        _require(projected[key] == total, "session aggregate derived value changed")
                if "agent" in original:
                    _require(projected["agent"] == (original["agent"] or "build"), "fixture agent inference changed")
                    expected_model = json.loads(original["model"]) if original["model"] else {"providerID": "fixture", "id": "unused", "variant": "default"}
                    _require(json.loads(projected["model"]) == expected_model, "fixture model inference changed")
                    _require(projected["time_compacting"] is None, "migration retained active compaction")
                session_ledger.append({"source": original["id"], "output": projected["id"],
                                       "unchanged_columns": sorted(set(original) - derived),
                                       "derived_columns": sorted(set(original) & derived),
                                       "rules": ["aggregate-completed-and-summary-assistant-accounting", "fixture-agent-model-inference",
                                                 "exact-visible-message-revert", "ordered-universal-read-deny-equivalence", "no-active-compaction"]})
    auxiliary_ledger = []
    if auxiliary is not None:
        for table, target in (("project", "project"), ("session", "session_v2"), ("session_message", "session_message")):
            for row in auxiliary[table]:
                matches = [item for item in output[target] if item["id"] == row["id"]]
                _require(len(matches) == 1 and all(matches[0].get(k) == v for k, v in row.items()), "auxiliary required state changed")
                auxiliary_ledger.append({"source_table": table, "source": row["id"], "output_table": target,
                                         "output": row["id"], "rule": "disjoint-previous-v2-copy"})
                if target == "session_message":
                    used_outputs.add(row["id"])
    _require(used_outputs == {row["id"] for row in visible}, "unexplained output history")
    for session in output["session_v2"]:
        seqs = sorted(row["seq"] for row in visible if row["session_id"] == session["id"])
        _require(seqs == list(range(len(seqs))), "noncontiguous fixture baseline")
        watermark = [row for row in output["event_sequence"] if row["aggregate_id"] == session["id"]]
        _require(len(watermark) == 1 and watermark[0]["seq"] == len(seqs) - 1, "incorrect reserved watermark")
    _require(output["event"] == [], "unexpected migration event prefix")
    _require(output["session_inbox"] == output["session_pending"] == [], "migration scheduled work")
    table_ledger = {}
    for table, rows in source.items():
        if table in ("session", "project", "event", "event_sequence"):
            continue
        _require(all(row in output.get(table, []) for row in rows), "unaccounted required table: " + table)
        table_ledger[table] = {"source_rows": len(rows), "rule": "exact-retained-rows" if rows else "empty-source"}
    credentials = []
    if captured_auth is not None:
        auth = json.loads(captured_auth.read_text())
        _require(isinstance(auth, dict) and set(auth) == {"fixture"}, "unsupported fixture credential input")
        value = auth["fixture"]
        _require(isinstance(value, dict) and set(value) == {"type", "key"} and value["type"] == "api"
                 and isinstance(value["key"], str), "unsupported fixture credential input")
        _require(not any(row["integration_id"] == "fixture" for row in source.get("credential", [])),
                 "ambiguous fixture credential precedence")
        matches = [row for row in output.get("credential", []) if row["integration_id"] == "fixture"]
        _require(len(matches) == 1 and matches[0]["label"] == "API key"
                 and json.loads(matches[0]["value"]) == {"type": "key", "key": value["key"]},
                 "captured credential missing or altered")
        credentials.append({"source": "d/opencode/auth.json", "sha256": _state(captured_auth),
                            "integration_id": "fixture", "output": matches[0]["id"],
                            "rule": "native-legacy-api-to-credential-key", "preservation_verified": True})
    return {"history": ledger, "sessions": session_ledger, "auxiliary": auxiliary_ledger, "other_tables": table_ledger,
            "credentials": credentials,
            "removed_old_events": source["event"], "old_reservations": source["event_sequence"],
            "watermark": output["event_sequence"], "mode": "projection baseline + reserved watermark; optional tail absent",
            "instructions": {key: output[key] for key in ("instruction_state", "instruction_entry", "instruction_blob")},
            "historical_completeness": "unproven before capture"}


def _declared(root):
    names = {"d/fixture.db" + suffix for suffix in SIDECARS}
    names.update("d/opencode/opencode-next.db" + suffix for suffix in SIDECARS)
    names.update(("d/opencode/auth.json", "c/opencode/opencode.json", "c/opencode/cli.json",
                  "c/opencode/tui.json", "s/opencode/kv.json", "c/opencode/service.json",
                  "s/opencode/service.json", "models.json"))
    for name in MANAGED_ROOTS:
        directory = root / name
        if directory.exists():
            for path in directory.rglob("*"):
                if path.is_file():
                    names.add(str(path.relative_to(root)))
                _require(len(names) <= MAX_FILES, "fixture file bound exceeded")
    return sorted(names)


def _command(root, name, argv, *, env=None, cwd=None, timeout=45):
    record = {"argv": list(map(str, argv)), "cwd": str(cwd or root), "bound_seconds": timeout}
    _json(root / (name + ".command.json"), dict(record, status="running"))
    try:
        result = subprocess.run(record["argv"], env=env, cwd=record["cwd"], timeout=timeout, capture_output=True)
        (root / (name + ".stdout")).write_bytes(result.stdout)
        (root / (name + ".stderr")).write_bytes(result.stderr)
        record["exit"] = result.returncode
        _require(result.returncode == 0, "command failed: " + name)
        return result.stdout.decode().strip()
    except subprocess.TimeoutExpired as error:
        record["timeout"] = True
        (root / (name + ".stdout")).write_bytes(error.stdout or b"")
        (root / (name + ".stderr")).write_bytes(error.stderr or b"")
        raise
    finally:
        _json(root / (name + ".command.json"), record)


def _runner_root():
    root = Path(os.environ["HOME"]).parent
    _require(root.parent == TASK / "runs", "existing U28 runner required")
    for key, suffix in {"HOME": "h", "OPENCODE_TEST_HOME": "h", "XDG_CONFIG_HOME": "c",
                        "XDG_DATA_HOME": "d", "XDG_STATE_HOME": "s", "XDG_CACHE_HOME": "cache",
                        "XDG_RUNTIME_DIR": "r", "XDG_CONFIG_DIRS": "cd", "XDG_DATA_DIRS": "dd",
                        "TMPDIR": "t", "TMP": "t", "TEMP": "t", "OPENCODE_SERVICE_DIR": "service",
                        "OPENCODE_CONFIG_DIR": "c/opencode", "OPENCODE_DB": "d/fixture.db"}.items():
        _require(os.environ.get(key) == str(root / suffix), "runner isolation mismatch: " + key)
    return root


def _mid(number):
    return f"msg_00000000000{number}aaaaaaaaaaaaaa"


def _fixture(root, db, auxiliary):
    project = root / "fixture-project"
    project.mkdir(mode=0o700)
    reference = project / "required.txt"
    definition = json.loads((REPOSITORY / "tests/fixtures/opencode_v2_migration.json").read_text())
    reference.write_text(definition["reference_bytes"])
    # Materialize deterministic fixture Git objects, detached HEAD and an empty
    # tree. No checkout, branch, index or commit command touches any repository.
    git = project / ".git"
    (git / "objects").mkdir(parents=True)
    (git / "refs").mkdir()
    tree = _fixture_object(git, b"tree", b"")
    commit = _fixture_object(git, b"commit", ("tree " + tree + "\nauthor U28 Fixture <fixture@example.invalid> 1 +0000\n"
                                             "committer U28 Fixture <fixture@example.invalid> 1 +0000\n\nU28 generated fixture\n").encode())
    (git / "HEAD").write_text(commit + "\n")
    (git / "config").write_text("[core]\nrepositoryformatversion = 0\nbare = false\n")
    config = root / "c/opencode/opencode.json"
    _json(config, {"update": "disable", "share": "disabled", "snapshots": False, "providers": {}})
    (root / "d/opencode").mkdir(mode=0o700)
    _json(root / "d/opencode/auth.json", {"fixture": {"type": "api", "key": "u28-synthetic-unused"}})
    _json(root / "models.json", {})
    legacy_env = dict(os.environ, OPENCODE_PURE="1", OPENCODE_DISABLE_PROJECT_CONFIG="1",
                      OPENCODE_EXPERIMENTAL_DISABLE_FILEWATCHER="1")
    _require(_command(root, "v1-version", [V1, "--version"], env=legacy_env) == "1.18.35-mkchad.2", "wrong v1 version")
    _command(root, "v1-initialize", [V1, "db", "SELECT 1 AS initialized", "--format", "json"], env=legacy_env, cwd=project)
    with contextlib.closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("INSERT INTO project(id,worktree,time_created,time_updated,sandboxes) VALUES(?,?,1,2,'[]')", (commit, str(project)))
        conn.execute("INSERT INTO session(id,project_id,slug,directory,path,title,version,time_created,time_updated,revert,permission) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                     (SID, commit, "parent-u28", str(project), "", "U28 parent history", "1.18.35-mkchad.2", 1, 80,
                      json.dumps({"messageID": _mid(1)}), json.dumps([{"permission": "read", "pattern": "*", "action": "deny"}])))
        for message in definition["messages"]:
            number = message["number"]
            created = number * 10
            payload = {"role": message["kind"], "time": {"created": created}, "agent": "build"}
            if message["kind"] == "user":
                payload["model"] = {"providerID": "fixture", "modelID": "unused"}
            else:
                payload.update(parentID=_mid(message["parent"]), providerID="fixture", modelID="unused", mode="build",
                               path={"cwd": str(project), "root": str(project)}, cost=0, finish="stop",
                               tokens={"input": 0, "output": 0, "reasoning": 0, "cache": {"read": 0, "write": 0}})
                payload["time"]["completed"] = created + 1
                if message.get("summary"):
                    payload["summary"] = True
            conn.execute("INSERT INTO message VALUES(?,?,?,?,?)", (_mid(number), SID, created, created + 1, json.dumps(payload)))
            for index, part in enumerate(message["parts"]):
                if part.get("url") == "$REFERENCE":
                    part["url"] = reference.as_uri()
                conn.execute("INSERT INTO part VALUES(?,?,?,?,?,?)", (f"prt_u28_{number:02d}_{index:02d}", _mid(number), SID,
                                                                     created, created + 1, json.dumps(part)))
        conn.execute("INSERT INTO event_sequence(aggregate_id,seq) VALUES(?,7)", (SID,))
        conn.execute("INSERT INTO event(id,aggregate_id,seq,type,data) VALUES('evt_u28_old',?,7,'fixture.old.event','{}')", (SID,))
    if auxiliary == "compatible":
        auxiliary_project = root / "auxiliary-project"
        auxiliary_project.mkdir(mode=0o700)
        values = auxiliary_fixture(str(auxiliary_project))
        with contextlib.closing(sqlite3.connect(root / "d/opencode/opencode-next.db")) as conn, conn:
            for table, rows in values.items():
                columns = list(rows[0])
                conn.execute(f'CREATE TABLE "{table}" (' + ",".join('"' + key + '"' for key in columns) + ")")
                conn.executemany(f'INSERT INTO "{table}" VALUES (' + ",".join("?" for _ in columns) + ")",
                                 [tuple(row[key] for key in columns) for row in rows])
    return project, reference, legacy_env


@contextlib.contextmanager
def _server(root, db, project, name):
    env = dict(os.environ, OPENCODE_DB=str(db), OPENCODE_CONFIG=str(root / "c/opencode/opencode.json"),
               OPENCODE_MODELS_PATH=str(root / "models.json"), OPENCODE_CONFIG_PROJECT_DISABLE="1",
               OPENCODE_DISABLE_FILEWATCHER="1", OPENCODE_DISABLE_FFF="1", OPENCODE_DISABLE_EXTERNAL_SKILLS="1",
               OPENCODE_PASSWORD="u28-generated-fixture-password")
    log_path = root / (name + ".log")
    record = {"argv": [str(V2), "serve", "--hostname", "127.0.0.1", "--port", "0"],
              "database": str(db), "cwd": str(project), "bound_seconds": 60,
              "transport": "existing trusted-host authenticated loopback fixture profile"}
    _json(root / (name + ".json"), dict(record, status="starting"))
    with log_path.open("xb") as log:
        proc = subprocess.Popen(record["argv"], env=env, cwd=project, stdout=log, stderr=subprocess.STDOUT)
        record["pid"] = proc.pid
        try:
            deadline = time.monotonic() + 60
            url = None
            while time.monotonic() < deadline:
                _require(proc.poll() is None, "compiled server exited: " + name)
                match = re.search(r"server listening on (http://127\.0\.0\.1:\d+)", log_path.read_text())
                if match:
                    url = match[1]
                    break
                time.sleep(.05)
            _require(url, "bounded server startup unavailable")
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            auth = base64.b64encode(b"opencode:u28-generated-fixture-password").decode()
            def request(route, payload=None, method="GET"):
                body = None if payload is None else json.dumps(payload).encode()
                req = urllib.request.Request(url + route, data=body, method=method,
                                             headers={"Authorization": "Basic " + auth, "Content-Type": "application/json"})
                with opener.open(req, timeout=5) as response:
                    data = response.read()
                    return json.loads(data) if data else None
            while time.monotonic() < deadline:
                status = request("/api/experimental/migration/v1")
                _require(status.get("status") != "error", "native managed preservation refused")
                if status.get("status") == "completed":
                    break
                time.sleep(.05)
            else:
                raise RehearsalError("bounded migration incomplete")
            info = request("/api/info")
            _require(info["pid"] == proc.pid and info["version"] == "2.0.26-mkchad.1", "installed server identity mismatch")
            record.update(info=info, migration=status, status="ready")
            yield request
            record["status"] = "observed"
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
            record.update(exit_after_owned_stop=proc.returncode, owned_child_reaped=True)
            _json(root / (name + ".json"), record)


def _api_history(request, source):
    result = {}
    for row in source["session_v2"]:
        page = request(f'/api/session/{row["id"]}/message?order=asc&limit=100')
        expected = [dict(id=item["id"], type=item["type"], **json.loads(item["data"]))
                    for item in sorted(source["session_message"], key=lambda item: item["seq"]) if item["session_id"] == row["id"]]
        _require(page["data"] == expected, "SQL/API visible history differs")
        cursor = page.get("cursor", {}).get("next")
        if cursor:
            extra = request(f'/api/session/{row["id"]}/message?' + urllib.parse.urlencode({"cursor": cursor, "limit": 100}))
            _require(extra["data"] == [], "unaccounted history page")
        result[row["id"]] = {"history": page, "session": request(f'/api/session/{row["id"]}')}
    return result


def compiled_rehearsal(auxiliary="absent"):
    """Run the opt-in generated fixture through pinned compiled v1/v2 artifacts.

    auxiliary selects absent/compatible generated previous-v2 input. Requires the
    existing U28 runner's fresh roots. Writes private inventories, ledger, native
    receipts, divergent set and journal; retains all failures. Returns its result
    Path after full exact restore and actual v1 reopen. Never accepts live data.
    Requires captured auth-to-credential accounting, archive reconstruction into
    a pruned schema-compatible copy, repeat-import stability and source-derived
    placement-only move equality before actual native reopens can pass.
    """
    root = _runner_root()
    report = {"status": "incomplete", "phase": "prepare", "full_U28_acceptance": False, "auxiliary": auxiliary,
              "historical_completeness": "unproven before capture", "commands_private": True}
    result_path = root / "rehearsal-result.json"
    _require(not result_path.exists() and not Path(os.environ["OPENCODE_DB"]).exists(), "fresh fixture required")
    _json(result_path, report)
    try:
        _require(_state_binary(V1) == V1_SHA and _state_binary(V2) == V2_SHA, "exact compiled prerequisite mismatch")
        report["identities"] = {"v1": str(V1), "v1_sha256": V1_SHA, "v2": str(V2), "v2_sha256": V2_SHA,
                                "v1_source": "6356184ac960c833dab7880edfac73c2d0c59935",
                                "v2_source": "11078adccd5bb8aacf7017dc357d66504d0cd9ca",
                                "driver_sha256": _state_binary(Path(__file__)),
                                "fixture_sha256": _state_binary(REPOSITORY / "tests/fixtures/opencode_v2_migration.json")}
        db = Path(os.environ["OPENCODE_DB"])
        project, reference, legacy_env = _fixture(root, db, auxiliary)
        names = _declared(root)
        captured = capture(root, names, root / "retained-v1")
        working = root / "inventory-copy"
        working.mkdir(mode=0o700)
        for name in names:
            if name.startswith("d/") and (root / "retained-v1" / name).is_file():
                target = working / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(root / "retained-v1" / name, target)
        before = inventory(working / "d/fixture.db")
        next_db = working / "d/opencode/opencode-next.db"
        aux = inventory(next_db) if next_db.exists() else None
        _json(root / "source-inventory.json", {"main": before, "auxiliary": aux})
        report["preflight"] = preflight_auxiliary(before, aux, sidecars_present=any(
            captured["files"]["d/opencode/opencode-next.db" + suffix] is not None for suffix in SIDECARS[1:]))
        references = {reference.as_uri(): _state(root / "retained-v1" / reference.relative_to(root))}
        _json(root / "captured-references.json", references)
        report.update(phase="captured-before-native", retained=str(root / "retained-v1"), source_inventory=str(root / "source-inventory.json"))
        _json(result_path, report)
        _verify(root, captured["files"])
        with _server(root, db, project, "native-migration") as request:
            migrated = inventory(db)
            _json(root / "baseline.json", migrated)
            auth = root / "retained-v1/d/opencode/auth.json"
            _require(_state(auth) == captured["files"]["d/opencode/auth.json"], "retained credential input changed")
            ledger = reconcile(before, migrated, references, aux, captured_auth=auth)
            _json(root / "ledger.json", ledger)
            _json(root / "baseline-api.json", _api_history(request, migrated))
            report["phase"] = "native-migrated-ledger-verified"
            _json(result_path, report)
            request(f"/api/session/{SID}", {"title": "U28 deterministic later title"}, "PATCH")
        later = inventory(db)
        _require(later["session_message"] == migrated["session_message"], "native event changed baseline history")
        for table in ("instruction_state", "instruction_entry", "instruction_blob"):
            _require(later[table] == migrated[table], "native event changed instructions")
        for original in migrated["session_v2"]:
            current_session = next(row for row in later["session_v2"] if row["id"] == original["id"])
            _require(all(current_session[key] == value for key, value in original.items() if key not in ("title", "time_updated")),
                     "native state event changed identity or placement")
        previous = next(row["seq"] for row in migrated["event_sequence"] if row["aggregate_id"] == SID)
        current = next(row["seq"] for row in later["event_sequence"] if row["aggregate_id"] == SID)
        _require(current == previous + 1, "native state event did not advance once")
        _require(next(row for row in later["session_v2"] if row["id"] == SID)["title"] == "U28 deterministic later title", "native event delta missing")
        report["tail"] = {"sanctioned_event": "session title PATCH", "before": previous, "after": current,
                          "persisted_events": later["event"], "prefix_reconstruction": False,
                          "instruction_baseline": "empty and unchanged"}
        _json(root / "later.json", later)
        with _server(root, db, project, "native-restart") as request:
            _require(inventory(db) == later, "restart replayed or changed projection/tail")
            _json(root / "restart-api.json", _api_history(request, later))
        _transfer_move(root, db, project, later, report)
        current_names = sorted(set(names) | set(_declared(root)))
        operation = begin_restore(root, root / "retained-v1", current_names)
        report["restore_operation"] = str(operation)
        report["phase"] = "restoring-original-set"
        _json(result_path, report)
        try:
            recover(operation, "resume", interrupt_after=1)
        except RehearsalError as error:
            _require("incomplete" in str(error), "unexpected restore refusal")
            _json(root / "interrupted-restore.json", json.loads(operation.read_text()))
        else:
            raise RehearsalError("restore interruption seam did not execute")
        recover(operation, "resume")
        report["exact_set_restored_before_v1_start"] = True
        report["phase"] = "original-set-restored-before-v1"
        _json(result_path, report)
        query = "SELECT s.id,s.project_id,s.directory,s.title,m.id AS message_id,m.data,p.id AS part_id,p.data AS part_data FROM session s JOIN message m ON m.session_id=s.id JOIN part p ON p.message_id=m.id ORDER BY m.id,p.id"
        expected = _legacy_content(before)
        for number in (1, 2):
            actual = json.loads(_command(root, f"v1-restored-reopen-{number}", [V1, "db", query, "--format", "json"], env=legacy_env, cwd=project))
            _require(actual == expected, "compiled v1 restored content differs")
        _json(root / "restored-v1-content.json", expected)
        report.update(status="passed", phase="fixture-rehearsal-complete", fixture_rehearsal_complete=True, retained=str(root / "retained-v1"),
                      divergent=str(operation.parent / "divergent"), restored_content_rows=len(expected),
                      warnings="Native logs retained with default warnings; historical completeness unproven",
                      scope="generated fixtures only; host owns authoritative acceptance")
        return result_path
    except BaseException as error:
        report.update(status="failed-or-incomplete", error=type(error).__name__ + ": " + str(error), full_U28_acceptance=False)
        raise
    finally:
        _json(result_path, report)


def _state_binary(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _fixture_object(git, kind, content):
    raw = kind + b" " + str(len(content)).encode() + b"\0" + content
    identifier = hashlib.sha1(raw).hexdigest()
    target = git / "objects" / identifier[:2] / identifier[2:]
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(zlib.compress(raw))
    return identifier


def _legacy_content(source):
    rows = []
    for session in source["session"]:
        for message in source["message"]:
            if message["session_id"] != session["id"]:
                continue
            for part in source["part"]:
                if part["message_id"] == message["id"]:
                    rows.append({"id": session["id"], "project_id": session["project_id"], "directory": session["directory"],
                                 "title": session["title"], "message_id": message["id"], "data": message["data"],
                                 "part_id": part["id"], "part_data": part["data"]})
    return sorted(rows, key=lambda row: (row["message_id"], row["part_id"]))


def _transfer_move(root, db, project, baseline, report):
    identity = _command(root, "db-port-identity", ["git", "rev-parse", "HEAD"], cwd=DB_PORT, timeout=10)
    _require(identity == "48fe2862579b95ec4eaabaa3333658bfaec69ac7", "database port identity mismatch")
    env = dict(os.environ, PYTHONPATH=str(DB_PORT / "src"))
    copied = root / "transfer.db"
    with contextlib.closing(sqlite3.connect(db)) as source, contextlib.closing(sqlite3.connect(copied)) as target:
        source.backup(target)
    export = root / "export"
    _command(root, "transfer-export", [sys.executable, "-B", "-m", "opencode_db", "export", "--db", copied,
                                      "--project-dir", project, "--export-dir", export], env=env)
    archives = list(export.iterdir())
    _require(len(archives) == 1, "ambiguous transfer archive")
    project_id = next(row["project_id"] for row in baseline["session_v2"] if row["id"] == SID)
    _require([row["id"] for row in baseline["session_v2"] if row["project_id"] == project_id] == [SID],
             "transfer fixture requires exactly its selected session")
    # Keep schema, Project/catalog and unrelated auxiliary state; force history
    # to come back through the archive rather than survive in the initial backup.
    _command(root, "transfer-destination-prune", [sys.executable, "-B", "-m", "opencode_db", "prune", "--db", copied,
                                                "--project-id", project_id, "--oldest", "1", "--yes",
                                                "--timeout-seconds", "10"], env=env)
    selectors = {"session": "id", "session_v2": "id", "message": "session_id", "part": "session_id",
                 "todo": "session_id", "session_share": "session_id", "session_message": "session_id",
                 "session_pending": "session_id", "session_inbox": "session_id", "instruction_entry": "session_id",
                 "instruction_state": "session_id", "event_sequence": "aggregate_id", "event": "aggregate_id"}
    expected_pruned = {table: [row for row in rows if table not in selectors or row[selectors[table]] != SID]
                       for table, rows in baseline.items()}
    _require(inventory(copied) == expected_pruned, "transfer destination did not remove exact selected fixture closure")
    _json(root / "transfer-before-import.json", expected_pruned)
    for number in (1, 2):
        _command(root, f"transfer-import-{number}", [sys.executable, "-B", "-m", "opencode_db", "import", "--db", copied,
                                                  "--target-project-dir", project, "--import", archives[0]], env=env)
        observed = inventory(copied)
        _require(observed == baseline, "placement-preserving transfer changed source state")
        _json(root / f"transfer-after-import-{number}.json", observed)
    with _server(root, copied, project, "native-transfer-reopen") as request:
        _require(inventory(copied) == baseline, "native transfer reopen changed projection")
        _json(root / "transfer-api.json", _api_history(request, baseline))
    report["transfer"] = {"database": str(copied), "archive": str(archives[0]), "imports": 2,
                          "reconstructed_from_archive": True, "selected_sessions": [SID],
                          "native_reopened": True, "placement_remapped": False}
    moved_parent = root / "moved"
    moved_parent.mkdir(mode=0o700)
    moved_project = moved_parent / project.name
    shutil.copytree(project, moved_project)
    project_files = [str(path.relative_to(project)) for path in project.rglob("*") if path.is_file()]
    before_files = {name: _state(project / name) for name in project_files}
    expected_moved = copy.deepcopy(baseline)
    for row in expected_moved["project"]:
        if row["id"] == project_id:
            _require(row["worktree"] == str(project) and json.loads(row["sandboxes"]) == [],
                     "structured move fixture placement differs")
            row["worktree"] = str(moved_project)
    for table in ("session_v2", "project_directory", "worktree"):
        for row in expected_moved[table]:
            if row["project_id"] == project_id:
                _require(row["directory"] == str(project), "structured move fixture directory differs")
                row["directory"] = str(moved_project)
    for rows in expected_moved.values():
        rows.sort(key=lambda row: json.dumps(row, sort_keys=True))
    _json(root / "move-expected.json", expected_moved)
    _command(root, "structured-move", [sys.executable, "-B", "-m", "opencode_db", "mv", "--db", copied,
                                        "--project-id", project_id, "--target-project-dir", moved_project, "--yes",
                                       "--application-timeout-seconds", "10"], env=env)
    moved = inventory(copied)
    _require(moved == expected_moved, "structured move differs from source-derived placement-only state")
    _verify(project, before_files)
    _verify(moved_project, before_files)
    with _server(root, copied, moved_project, "native-move-reopen") as request:
        _require(inventory(copied) == expected_moved, "native move reopen changed projection")
        _json(root / "move-api.json", _api_history(request, expected_moved))
    _json(root / "moved-baseline.json", moved)
    report["move"] = {"status": "passed", "database": str(copied), "target": str(moved_project),
                      "native_reopened": True, "checkout_bytes_unchanged": True,
                      "scope": "supported structured sibling move; transfer never remaps placement"}


def main():
    """Parse fixture-only CLI; compiled execution requires explicit --compiled.

    --recover accepts an existing U28-run journal; --recover-run selects a bound
    generated run and can prepare an unpublished journal. Both require --direction
    resume/rollback and exclude --compiled/--auxiliary. --direction requires a
    recovery selector. Invalid combinations refuse before mutation. Errors retain
    artifacts and exit nonzero; no implicit native launch or retry is performed.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiled", action="store_true")
    parser.add_argument("--auxiliary", choices=("absent", "compatible"))
    parser.add_argument("--recover", type=Path)
    parser.add_argument("--recover-run", metavar="LABEL")
    parser.add_argument("--direction", choices=("resume", "rollback"))
    args = parser.parse_args()
    recovery = args.recover is not None or args.recover_run is not None
    _require(not (args.recover is not None and args.recover_run is not None), "one recovery selector required")
    if recovery:
        _require(not args.compiled and args.direction, "one explicit recovery direction required")
        _require(args.auxiliary is None, "--auxiliary requires --compiled")
    else:
        _require(args.direction is None, "--direction requires recovery")
        _require(args.compiled, "actual compiled execution requires explicit --compiled opt-in")
    _runner_root()
    os.umask(0o077)
    if args.recover_run is not None:
        operation = recover_run(args.recover_run, args.direction)
        print(json.dumps({"operation": str(operation), "status": json.loads(operation.read_text())["status"],
                          "native_reopen": "not invoked; exact-set operation only"}))
        return
    if args.recover is not None:
        _require(args.recover.is_relative_to(TASK / "runs") and args.recover.name == "operation.json", "U28 journal required")
        _require(args.recover.parent.parent.parent == TASK / "runs", "exact U28 run journal required")
        recover(args.recover, args.direction)
        print(json.dumps({"journal": str(args.recover), "status": json.loads(args.recover.read_text())["status"]}))
        return
    print(compiled_rehearsal(args.auxiliary or "absent"))


if __name__ == "__main__":
    main()
