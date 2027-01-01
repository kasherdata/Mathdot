"""Cloud POSIX synthetic file/evidence tests. No native artifact claimed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from p0_artifact_gate import SCENE, Publisher, Refusal, canonical, identity, sha, verify

def fixture(stage,label="Group",scope="room"):
    stage.mkdir()
    # Deliberately synthetic text bytes, not actual native P0 export.
    data=("[gd_scene format=3]\n[node name=\""+label+"\" type=\"Node\"]\n").encode()
    (stage/SCENE).write_bytes(data)
    entries=[{"kind":"group","name":label,"parent":-1},{"kind":"node2d","name":"Child","parent":0,"position":[1,2]}]
    exp={"publication_scope":scope,"project_id":"owned_"+label,"revision":3,"entries":entries,
         "project_sha256":sha(b"trusted-project-template"),"engine_sha256":sha(b"test-engine"),"source_commit":"a"*40}
    nr={"ok":True,"project_id":exp["project_id"],"token":"","revision":3,"phase":"saved","entries":json.loads(json.dumps(entries)),
        "committed":True,"saved":True,"disk_sha256":sha(data),"readback_nodes":3,"editor_history_marked_saved":False,"terminal":True}
    ev={"evidence_kind":"synthetic-test","engine_sha256":exp["engine_sha256"],"source_commit":exp["source_commit"],
        "project_sha_before":exp["project_sha256"],"project_sha_after":exp["project_sha256"],"source_unchanged":True,
        "clean_exit":True,"exit_code":0,"diagnostic_count":0,"uncertain":False,
        "independent_loader":{"valid":True,"scene_sha256":sha(data),"readback_nodes":3,"entries_sha256":identity(entries),"fresh_process":True,"resource_free":True}}
    return exp,nr,ev

class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="owned-p0-artifact-")
        self.root=Path(self.temp.name)
        self.stage=self.root/"stage"
        self.exp,self.nr,self.ev=fixture(self.stage)
        self.pub=Publisher(self.root/"publish","room")
    def tearDown(self):
        self.pub.close()
        self.temp.cleanup()
    def bundle(self):
        return verify(self.stage,self.exp,self.nr,self.ev)
    def test_valid_exact_p0_receipt_and_stage_copy(self):
        b=self.bundle()
        self.assertEqual(b.manifest["evidence_kind"],"synthetic-test")
        self.assertEqual(self.pub.active()["revision"],0)
        r=self.pub.publish("one",0,b)
        self.assertEqual(r["revision"],1)
        self.assertEqual(self.pub.read_object(r["scene_sha256"]), (self.stage/SCENE).read_bytes())
        self.assertEqual(self.pub.status("one"),r)
    def test_native_json_numeric_equivalence_not_bool(self):
        self.nr["entries"][1]["position"]=[1.0,2.0]
        self.bundle()
        self.nr["entries"][1]["position"]=[True,2.0]
        with self.assertRaisesRegex(Refusal,"descriptor_mismatch"):self.bundle()
    def test_missing_native_terminal_evidence(self):
        self.nr["terminal"]=False
        with self.assertRaisesRegex(Refusal,"native_not_successful_terminal"):self.bundle()
    def test_native_token_or_history_refusal(self):
        self.nr["token"]="not-empty"
        with self.assertRaisesRegex(Refusal,"native_terminal_scope"):self.bundle()
    def test_project_scene_identity_mismatch(self):
        self.nr["project_id"]="elsewhere"
        with self.assertRaisesRegex(Refusal,"native_identity_revision"):self.bundle()
    def test_owned_process_uncertain(self):
        self.ev["uncertain"]=True
        with self.assertRaisesRegex(Refusal,"owned_process_uncertain"):self.bundle()
    def test_wrong_engine_source_or_project(self):
        self.ev["engine_sha256"]="b"*64
        with self.assertRaisesRegex(Refusal,"engine_source_mismatch"):self.bundle()
    def test_changed_project_bytes(self):
        self.ev["project_sha_after"]="a"*64
        with self.assertRaisesRegex(Refusal,"project_source_changed"):self.bundle()
    def test_independent_loader_wrong_content(self):
        self.ev["independent_loader"]["scene_sha256"]="f"*64
        with self.assertRaisesRegex(Refusal,"loader_identity"):self.bundle()
    def test_independent_loader_not_fresh(self):
        self.ev["independent_loader"]["fresh_process"]=False
        with self.assertRaisesRegex(Refusal,"loader_not_verified"):self.bundle()
    def test_actual_stage_mutated_after_receipt(self):
        (self.stage/SCENE).write_bytes(b"not the reported scene")
        with self.assertRaisesRegex(Refusal,"staged_bytes_mismatch"):self.bundle()
    def test_fixed_scene_symlink_refused(self):
        p=self.stage/SCENE
        data=p.read_bytes()
        p.unlink()
        target=self.root/"outside_stage"
        target.write_bytes(data)
        p.symlink_to(target)
        with self.assertRaisesRegex(Refusal,"fixed_scene_unavailable"):self.bundle()
    def test_duplicate_returns_receipt_after_active_advanced(self):
        b=self.bundle()
        one=self.pub.publish("one",0,b)
        exp,nr,ev=fixture(self.root/"second","Other")
        other=verify(self.root/"second",exp,nr,ev)
        self.pub.publish("two",1,other)
        self.assertEqual(self.pub.publish("one",0,b),one)
        self.assertEqual(self.pub.active()["revision"],2)
    def test_distinct_candidate_stale_never_active(self):
        b=self.bundle()
        exp,nr,ev=fixture(self.root/"other","Other")
        other=verify(self.root/"other",exp,nr,ev)
        r=self.pub.publish("one",0,b)
        with self.assertRaisesRegex(Refusal,"stale_base"):self.pub.publish("two",0,other)
        self.assertEqual(self.pub.active()["scene_sha"],r["scene_sha256"])
        self.assertEqual(self.pub.status("two"),{"status":"unknown"})
    def test_duplicate_changed_payload_refused(self):
        b=self.bundle();self.pub.publish("one",0,b)
        exp,nr,ev=fixture(self.root/"other","Other")
        with self.assertRaisesRegex(Refusal,"operation_key_conflict"):
            self.pub.publish("one",0,verify(self.root/"other",exp,nr,ev))
    def test_wrong_publication_scope(self):
        exp,nr,ev=fixture(self.root/"wrong","Other","different")
        with self.assertRaisesRegex(Refusal,"wrong_bundle_scope"):
            self.pub.publish("one",0,verify(self.root/"wrong",exp,nr,ev))
    def test_spooled_orphan_before_pointer_commit(self):
        b=self.bundle()
        with self.assertRaisesRegex(Refusal,"simulated_pointer_commit_failure"):
            self.pub.publish("one",0,b,simulate_before_pointer_commit=True)
        self.assertEqual(self.pub.active()["revision"],0)
        self.assertEqual(self.pub.status("one"),{"status":"unknown"})
        self.assertEqual(self.pub.read_object(b.manifest["scene_sha256"]),b.data)
        self.pub.close();self.pub=Publisher(self.root/"publish","room")
        self.assertEqual(self.pub.publish("one",0,b)["revision"],1)
    def test_lost_reply_after_actual_subprocess_commit(self):
        cfg=self.root/"trusted_fixture.json"
        cfg.write_text(json.dumps([self.exp,self.nr,self.ev]),encoding="utf-8")
        script=("import os,sys,json,pathlib; from p0_artifact_gate import Publisher,verify;"
                "exp,nr,ev=json.loads(pathlib.Path(sys.argv[1]).read_text());"
                "p=Publisher(sys.argv[2],'room');p.publish('one',0,verify(sys.argv[3],exp,nr,ev));os._exit(17)")
        p=subprocess.run([sys.executable,"-c",script,str(cfg),str(self.root/"publish"),str(self.stage)],
                         cwd=Path(__file__).parent,capture_output=True,timeout=10)
        self.assertEqual((p.returncode,p.stdout,p.stderr),(17,b"",b""))
        self.pub.close();self.pub=Publisher(self.root/"publish","room")
        receipt=self.pub.status("one")
        self.assertEqual(receipt["revision"],1)
        self.assertEqual(self.pub.publish("one",0,self.bundle()),receipt)
        self.assertEqual(self.pub.active()["revision"],1)
    def test_existing_object_mutated_refuses_status_and_active(self):
        r=self.pub.publish("one",0,self.bundle())
        self.pub.object_path(r["scene_sha256"]).write_bytes(b"mutated")
        with self.assertRaisesRegex(Refusal,"immutable_object_corrupt"):self.pub.status("one")
        with self.assertRaisesRegex(Refusal,"immutable_object_corrupt"):self.pub.active()

if __name__=="__main__":
    unittest.main(verbosity=2)
