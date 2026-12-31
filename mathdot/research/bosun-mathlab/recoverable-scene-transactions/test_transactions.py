"""Focused deterministic tests of the disposable scene fixture."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from scene_transactions import Scene, Refusal, digest


class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "fixture.sqlite"
        self.scene = Scene(self.database, "paper-room")

    def tearDown(self):
        self.scene.close()
        self.temp.cleanup()

    def edit(self, key, changes, base=None, generation=None):
        s = self.scene.snapshot()
        return {"project": "paper-room", "key": key, "kind": "edit",
                "base": s["revision"] if base is None else base,
                "generation": s["generation"] if generation is None else generation,
                "changes": changes}

    def undo(self, key, original):
        s = self.scene.snapshot()
        return {"project": "paper-room", "key": key, "kind": "undo",
                "base": s["revision"], "generation": s["generation"], "undo_of": original}

    def apply(self, request):
        p = self.scene.prepare(request)
        return self.scene.publish(request["key"], p["token"])

    def test_01_prepare_is_not_playable(self):
        base = self.scene.snapshot()
        p = self.scene.prepare(self.edit("a", {"left": 7}))
        self.assertEqual(p["phase"], "staged")
        self.assertEqual(self.scene.snapshot(), base)
        r = self.scene.publish("a", p["token"])
        self.assertEqual(r["receipt"]["content_hash"], self.scene.snapshot()["content_hash"])
        self.assertEqual(self.scene.snapshot()["cells"]["left"], 7)

    def test_02_replay_receipt_even_after_stale_base(self):
        a = self.edit("a", {"left": 2, "right": 4})
        result = self.apply(a)
        self.apply(self.edit("b", {"middle": 5}))
        reordered = dict(reversed(list(a.items())))
        reordered["changes"] = {"right": 4, "left": 2}
        self.assertEqual(self.scene.prepare(reordered), result)
        self.assertEqual(self.scene.snapshot()["revision"], 2)

    def test_03_operation_key_conflict(self):
        a = self.edit("a", {"left": 2})
        self.scene.prepare(a)
        for changed in [{**a, "changes": {"left": 3}}, {**a, "base": 1}]:
            with self.assertRaisesRegex(Refusal, "operation_key_conflict"):
                self.scene.prepare(changed)

    def test_04_two_staged_writers(self):
        a = self.scene.prepare(self.edit("a", {"left": 2}))
        b = self.scene.prepare(self.edit("b", {"right": 3}))
        self.scene.publish("a", a["token"])
        with self.assertRaisesRegex(Refusal, "stale_base_or_import"):
            self.scene.publish("b", b["token"])
        self.assertEqual(self.scene.snapshot()["cells"]["right"], 0)

    def test_05_import_generation_changes(self):
        a = self.scene.prepare(self.edit("a", {"left": 2}))
        self.scene.import_completed()
        with self.assertRaisesRegex(Refusal, "stale_base_or_import"):
            self.scene.publish("a", a["token"])
        self.assertEqual(self.scene.snapshot()["revision"], 0)

    def test_06_tamper_stage_and_recomputed_hash(self):
        a = self.scene.prepare(self.edit("a", {"left": 2}))
        raw = json.loads(self.scene.row("a")["staged"])
        raw["cells"]["left"] = 9
        self.scene.db.execute("UPDATE pending SET staged=? WHERE op_key='a'", (json.dumps(raw),))
        with self.assertRaisesRegex(Refusal, "stage_integrity"):
            self.scene.publish("a", a["token"])
        self.scene.db.execute("UPDATE pending SET staged_digest=? WHERE op_key='a'", (digest(raw),))
        with self.assertRaisesRegex(Refusal, "stage_readback"):
            self.scene.publish("a", a["token"])
        self.assertEqual(self.scene.snapshot()["cells"]["left"], 0)

    def test_07_cancel_unpublished(self):
        a = self.scene.prepare(self.edit("a", {"left": 2}))
        self.assertEqual(self.scene.cancel("a", a["token"])["phase"], "cancelled")
        self.assertEqual(self.scene.row("a")["staged"], "")
        with self.assertRaisesRegex(Refusal, "not_staged"):
            self.scene.publish("a", a["token"])
        self.assertEqual(self.scene.snapshot()["revision"], 0)

    def test_08_late_cancel_returns_committed_receipt(self):
        a = self.scene.prepare(self.edit("a", {"left": 2}))
        receipt = self.scene.publish("a", a["token"])
        self.assertEqual(self.scene.cancel("a", a["token"]), receipt)
        self.assertEqual(self.scene.publish("a", a["token"]), receipt)
        self.assertEqual(self.scene.snapshot()["revision"], 1)

    def test_09_process_exit_after_commit_lost_reply(self):
        req = self.edit("a", {"left": 2})
        a = self.scene.prepare(req)
        # Real separate process commits, intentionally exits before any reply.
        script = ("from scene_transactions import Scene; import os,sys; "
                  "s=Scene(sys.argv[1],'paper-room'); s.publish('a',sys.argv[2]); os._exit(17)")
        p = subprocess.run([sys.executable, "-c", script, str(self.database), a["token"]],
                           cwd=Path(__file__).parent, capture_output=True, timeout=10)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (17, b"", b""))
        fresh = Scene(self.database, "paper-room")
        try:
            status = fresh.status("a")
            self.assertEqual(status["phase"], "published")
            self.assertEqual(fresh.prepare(req), status)
            self.assertEqual(fresh.snapshot()["revision"], 1)
            self.assertEqual(fresh.snapshot()["cells"]["left"], 2)
        finally:
            fresh.close()

    def test_10_failure_before_commit_rolls_back_both(self):
        a = self.scene.prepare(self.edit("a", {"left": 2}))
        before = self.scene.snapshot()
        with self.assertRaisesRegex(Refusal, "simulated_precommit_failure"):
            self.scene.publish("a", a["token"], inject_rollback=True)
        self.assertEqual(self.scene.snapshot(), before)
        self.assertEqual(self.scene.status("a")["phase"], "staged")
        self.assertEqual(self.scene.publish("a", a["token"])["receipt"]["revision"], 1)

    def test_11_compensating_undo_preserves_disjoint_edit(self):
        self.apply(self.edit("a", {"left": 2}))
        self.apply(self.edit("b", {"right": 5}))
        undo = self.undo("u", "a")
        receipt = self.apply(undo)
        self.assertEqual(receipt["receipt"]["revision"], 3)
        self.assertEqual(self.scene.snapshot()["cells"], {"left": 0, "middle": 0, "right": 5})
        self.assertEqual(self.scene.prepare(undo), receipt)

    def test_12_undo_refuses_overlap_even_if_value_returns(self):
        self.apply(self.edit("a", {"left": 2}))
        self.apply(self.edit("b", {"left": 3}))
        self.apply(self.edit("c", {"left": 2}))
        with self.assertRaisesRegex(Refusal, "dependent_edit"):
            self.scene.prepare(self.undo("u", "a"))
        self.assertEqual(self.scene.snapshot()["cells"]["left"], 2)
        self.assertEqual(self.scene.snapshot()["revision"], 3)

    def test_13_wrong_project_bad_request_and_unknown_stage(self):
        req = self.edit("a", {"left": 2})
        for invalid in [{**req, "project": "elsewhere"}, {**req, "base": True},
                        {**req, "changes": {"outside": 1}}, {**req, "extra": 1}]:
            with self.assertRaises(Refusal):
                self.scene.prepare(invalid)
        self.assertEqual(self.scene.status("missing"), {"phase": "unknown"})
        p = self.scene.prepare(req)
        with self.assertRaisesRegex(Refusal, "unknown_stage"):
            self.scene.publish("a", "not-the-token")
        self.assertEqual(self.scene.snapshot()["revision"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
