"""Original, bounded synthetic scene transaction fixture. No engine integration."""
from __future__ import annotations
import hashlib
import json
import re
import sqlite3
import uuid
from contextlib import contextmanager

CELLS = ("left", "middle", "right")
KEY = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")


class Refusal(Exception):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def integer(value):
    return type(value) is int and value >= 0


def check_key(value):
    if not isinstance(value, str) or not KEY.fullmatch(value):
        raise Refusal("invalid_key")


class Scene:
    """Single SQLite file, one fixed synthetic project, three integer cells."""

    def __init__(self, database, project):
        check_key(project)
        self.project = project
        self.db = sqlite3.connect(database, isolation_level=None, timeout=3)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS active (
          singleton INTEGER PRIMARY KEY CHECK(singleton=1),
          project TEXT NOT NULL, revision INTEGER NOT NULL,
          generation INTEGER NOT NULL, snapshot TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS pending (
          op_key TEXT PRIMARY KEY, token TEXT UNIQUE NOT NULL,
          phase TEXT NOT NULL, request TEXT NOT NULL, fingerprint TEXT NOT NULL,
          staged TEXT NOT NULL, staged_digest TEXT NOT NULL,
          receipt TEXT);
        """)
        with self.write():
            self.db.execute("INSERT OR IGNORE INTO active VALUES(1, ?, 0, 0, ?)", (
                project, canonical({"cells": {c: 0 for c in CELLS},
                                    "writers": {c: 0 for c in CELLS}})))
            if self.db.execute("SELECT project FROM active").fetchone()[0] != project:
                raise Refusal("wrong_project")

    def close(self):
        self.db.close()

    @contextmanager
    def write(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def snapshot(self):
        row = self.db.execute("SELECT * FROM active WHERE singleton=1").fetchone()
        state = json.loads(row["snapshot"])
        return {"revision": row["revision"], "generation": row["generation"], **state,
                "content_hash": digest(state["cells"])}

    def import_completed(self):
        """Trusted fixture hook, not a real importer."""
        with self.write():
            self.db.execute("UPDATE active SET generation=generation+1 WHERE singleton=1")
        return self.snapshot()

    def validate(self, request):
        if not isinstance(request, dict):
            raise Refusal("invalid_request")
        required = {"project", "key", "kind", "base", "generation"}
        kind = request.get("kind")
        extra = {"changes"} if kind == "edit" else {"undo_of"} if kind == "undo" else set()
        if not extra or set(request) != required | extra:
            raise Refusal("invalid_request")
        if request["project"] != self.project:
            raise Refusal("wrong_project")
        check_key(request["key"])
        if not integer(request["base"]) or not integer(request["generation"]):
            raise Refusal("invalid_revision")
        if kind == "edit":
            changes = request["changes"]
            if (not isinstance(changes, dict) or not changes or
                not set(changes) <= set(CELLS) or
                any(not integer(v) or v > 9 for v in changes.values())):
                raise Refusal("invalid_changes")
        else:
            check_key(request["undo_of"])
            if request["undo_of"] == request["key"]:
                raise Refusal("self_undo")

    def row(self, key):
        return self.db.execute("SELECT * FROM pending WHERE op_key=?", (key,)).fetchone()

    @staticmethod
    def view(row):
        if row is None:
            return {"phase": "unknown"}  # No permission to infer success.
        if row["phase"] == "published":
            return {"phase": "published", "receipt": json.loads(row["receipt"])}
        return {"phase": row["phase"], "token": row["token"]}

    def status(self, key):
        check_key(key)
        return self.view(self.row(key))

    def propose(self, request, state):
        if request["base"] != state["revision"] or request["generation"] != state["generation"]:
            raise Refusal("stale_base_or_import")
        if request["kind"] == "edit":
            changes = request["changes"]
        else:
            original = self.row(request["undo_of"])
            if original is None or original["phase"] != "published":
                raise Refusal("no_published_edit")
            receipt = json.loads(original["receipt"])
            if receipt["kind"] != "edit":
                raise Refusal("undo_of_undo_unsupported")
            # The writer stamp detects later edits even when a value changed back.
            if any(state["writers"][c] != receipt["revision"] for c in receipt["before"]):
                raise Refusal("dependent_edit")
            changes = receipt["before"]
        before = {c: state["cells"][c] for c in changes}
        cells, writers = dict(state["cells"]), dict(state["writers"])
        for c, v in changes.items():
            cells[c] = v
            writers[c] = state["revision"] + 1
        return {"cells": cells, "writers": writers, "before": before}

    def prepare(self, request):
        self.validate(request)
        fp = digest(request)
        with self.write():
            old = self.row(request["key"])
            if old is not None:
                if old["fingerprint"] != fp:
                    raise Refusal("operation_key_conflict")
                return self.view(old)
            staged = self.propose(request, self.snapshot())
            token = uuid.uuid4().hex
            self.db.execute("INSERT INTO pending VALUES(?,?,?,?,?,?,?,NULL)", (
                request["key"], token, "staged", canonical(request), fp,
                canonical(staged), digest(staged)))
            return {"phase": "staged", "token": token}

    def publish(self, key, token, *, inject_rollback=False):
        check_key(key)
        with self.write():
            row = self.row(key)
            if row is None or row["token"] != token:
                raise Refusal("unknown_stage")
            if row["phase"] == "published":
                return self.view(row)
            if row["phase"] != "staged":
                raise Refusal("not_staged")
            request, staged = json.loads(row["request"]), json.loads(row["staged"])
            self.validate(request)
            if request["key"] != key or digest(request) != row["fingerprint"]:
                raise Refusal("request_integrity")
            if digest(staged) != row["staged_digest"]:
                raise Refusal("stage_integrity")
            state = self.snapshot()
            if staged != self.propose(request, state):
                raise Refusal("stage_readback")
            rev = state["revision"] + 1
            receipt = {"key": key, "kind": request["kind"], "revision": rev,
                       "generation": state["generation"],
                       "content_hash": digest(staged["cells"]), "before": staged["before"]}
            self.db.execute("UPDATE active SET revision=?, snapshot=? WHERE singleton=1", (
                rev, canonical({k: staged[k] for k in ("cells", "writers")})))
            self.db.execute("UPDATE pending SET phase='published', receipt=? WHERE op_key=?",
                            (canonical(receipt), key))
            if inject_rollback:
                raise Refusal("simulated_precommit_failure")
            return {"phase": "published", "receipt": receipt}

    def cancel(self, key, token):
        check_key(key)
        with self.write():
            row = self.row(key)
            if row is None or row["token"] != token:
                raise Refusal("unknown_stage")
            if row["phase"] == "staged":
                self.db.execute("UPDATE pending SET phase='cancelled', staged='' WHERE op_key=?", (key,))
                row = self.row(key)
            # A committed publication is not a cancellation or rollback.
            return self.view(row)
