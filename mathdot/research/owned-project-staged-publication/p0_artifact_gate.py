"""Owned P0 artifact evidence gate and immutable local spool model.

Trusted launcher only; no MCP, arbitrary caller paths, engine invocation, user project,
or actual native proof in its synthetic tests. P0 terminal save remains unchanged.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
import re
import sqlite3
import stat
import tempfile
from pathlib import Path
from dataclasses import dataclass

SCENE = "mathdot_owned_scene.tscn"
MAX_BYTES = 262144
MAX_RECORDS = 64
HEX = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
KEY = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")

class Refusal(Exception):
    pass

def require(condition, reason):
    if not condition:
        raise Refusal(reason)

def canonical(v):
    # Exact finite numeric semantics for P0 JSON: integer and equal float are
    # equivalent; bool is distinct from numeric. No tolerance or NaN.
    def norm(x):
        if x is None or type(x) is bool or type(x) is str:
            return x
        if type(x) is int or type(x) is float:
            require(abs(x) <= 9007199254740991 and math.isfinite(x), "unsafe_numeric")
            return int(x) if int(x) == x else x
        if type(x) is list:
            return [norm(y) for y in x]
        if type(x) is dict:
            require(all(type(k) is str for k in x), "bad_key")
            return {k:norm(y) for k,y in x.items()}
        raise Refusal("unsupported_value")
    return json.dumps(norm(v),sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=True)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def identity(v):
    return sha(canonical(v).encode("ascii"))

def exact_keys(v, keys):
    return type(v) is dict and set(v)==set(keys)

def valid_hex(v):
    return type(v) is str and HEX.fullmatch(v) is not None

def valid_key(v):
    return type(v) is str and KEY.fullmatch(v) is not None

def read_regular(path):
    # POSIX test adapter. No caller-selected arbitrary path. Symlinks refused
    # at leaf; parent directory must already be a trusted exclusive launcher path.
    require(hasattr(os,"O_NOFOLLOW"),"nofollow_unavailable")
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    except OSError as e:
        raise Refusal("fixed_scene_unavailable") from e
    try:
        s=os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and 0<s.st_size<=MAX_BYTES,"artifact_size_or_type")
        with os.fdopen(fd,"rb",closefd=False) as f:
            data=f.read(MAX_BYTES+1)
        after=os.fstat(fd)
        require(len(data)==s.st_size==after.st_size and s.st_mtime_ns==after.st_mtime_ns,"artifact_changed_during_read")
        return data
    finally:
        os.close(fd)

@dataclass(frozen=True)
class VerifiedArtifact:
    data: bytes
    manifest_json: str

    @property
    def manifest(self):
        return json.loads(self.manifest_json)

def verify(stage_dir, expected, native_receipt, evidence):
    """Consume a trusted host's real future P0 evidence. Tests use synthetic evidence."""
    require(exact_keys(expected,{"publication_scope","project_id","revision","entries","project_sha256","engine_sha256","source_commit"}),"expected_shape")
    require(valid_key(expected["publication_scope"]) and valid_key(expected["project_id"]) and type(expected["revision"]) is int and expected["revision"]>=1,"expected_identity")
    require(type(expected["entries"]) is list and 1<=len(expected["entries"])<=16,"entry_count")
    require(valid_hex(expected["project_sha256"]) and valid_hex(expected["engine_sha256"]) and type(expected["source_commit"]) is str and COMMIT.fullmatch(expected["source_commit"]),"expected_digests")
    keys={"ok","project_id","token","revision","phase","entries","committed","saved","disk_sha256","readback_nodes","editor_history_marked_saved","terminal"}
    require(exact_keys(native_receipt,keys),"native_receipt_shape")
    for k in ("ok","committed","saved","terminal"):
        require(native_receipt[k] is True,"native_not_successful_terminal")
    require(native_receipt["editor_history_marked_saved"] is False and native_receipt["phase"]=="saved" and native_receipt["token"]=="","native_terminal_scope")
    require(native_receipt["project_id"]==expected["project_id"] and type(native_receipt["revision"]) is int and native_receipt["revision"]==expected["revision"],"native_identity_revision")
    require(canonical(native_receipt["entries"])==canonical(expected["entries"]),"descriptor_mismatch")
    require(type(native_receipt["readback_nodes"]) is int and native_receipt["readback_nodes"]==len(expected["entries"])+1,"native_node_count")
    require(valid_hex(native_receipt["disk_sha256"]),"native_disk_digest")
    ekeys={"evidence_kind","engine_sha256","source_commit","project_sha_before","project_sha_after","source_unchanged","clean_exit","exit_code","diagnostic_count","uncertain","independent_loader"}
    require(exact_keys(evidence,ekeys),"launcher_evidence_shape")
    require(evidence["evidence_kind"] in ("synthetic-test","trusted-native"),"evidence_kind")
    require(evidence["engine_sha256"]==expected["engine_sha256"] and evidence["source_commit"]==expected["source_commit"],"engine_source_mismatch")
    require(evidence["project_sha_before"]==expected["project_sha256"]==evidence["project_sha_after"] and evidence["source_unchanged"] is True,"project_source_changed")
    require(evidence["clean_exit"] is True and type(evidence["exit_code"]) is int and evidence["exit_code"]==0 and type(evidence["diagnostic_count"]) is int and evidence["diagnostic_count"]==0 and evidence["uncertain"] is False,"owned_process_uncertain")
    loader=evidence["independent_loader"]
    require(exact_keys(loader,{"valid","scene_sha256","readback_nodes","entries_sha256","fresh_process","resource_free"}),"loader_shape")
    require(loader["valid"] is True and loader["fresh_process"] is True and loader["resource_free"] is True,"loader_not_verified")
    require(loader["scene_sha256"]==native_receipt["disk_sha256"] and type(loader["readback_nodes"]) is int and loader["readback_nodes"]==native_receipt["readback_nodes"] and loader["entries_sha256"]==identity(expected["entries"]),"loader_identity")
    data=read_regular(Path(stage_dir)/SCENE)
    require(sha(data)==native_receipt["disk_sha256"],"staged_bytes_mismatch")
    manifest={
      "format":1,"publication_scope":expected["publication_scope"],"scene_sha256":sha(data),"scene_size":len(data),
      "project_id":expected["project_id"],"native_revision":expected["revision"],
      "entries_sha256":identity(expected["entries"]),"native_receipt_sha256":identity(native_receipt),
      "launcher_evidence_sha256":identity(evidence),"engine_sha256":expected["engine_sha256"],
      "source_commit":expected["source_commit"],"project_sha256":expected["project_sha256"],
      "evidence_kind":evidence["evidence_kind"]
    }
    return VerifiedArtifact(data,canonical(manifest))

def fsync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

class Publisher:
    """Distinct artifact publication pilot, not a replacement for owned editor save.

    Trusted local spool, one project scope, immutable scene bytes stored by SHA
    before SQLite active pointer + receipt transaction. POSIX cloud test only.
    """
    def __init__(self, directory, scope):
        require(valid_key(scope),"scope")
        self.scope=scope
        self.directory=Path(directory)
        self.objects=self.directory/"objects"
        self.objects.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.directory/"publication.sqlite",isolation_level=None,timeout=3)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS current_pointer(
          singleton INTEGER PRIMARY KEY CHECK(singleton=1), scope TEXT NOT NULL,
          revision INTEGER NOT NULL, scene_sha TEXT, manifest_json TEXT);
        CREATE TABLE IF NOT EXISTS receipts(
          op_key TEXT PRIMARY KEY, semantics TEXT NOT NULL, receipt TEXT NOT NULL);
        """)
        self.db.execute("INSERT OR IGNORE INTO current_pointer VALUES(1,?,0,NULL,NULL)",(scope,))
        if self.pointer()["scope"]!=scope:
            self.db.close()
            raise Refusal("wrong_scope")

    def close(self):
        self.db.close()

    def object_path(self,digest):
        require(valid_hex(digest),"artifact_digest")
        return self.objects/(digest+".tscn")

    def read_object(self,digest):
        p=self.object_path(digest)
        data=read_regular(p)
        require(sha(data)==digest,"immutable_object_corrupt")
        return data

    def pointer(self):
        return dict(self.db.execute("SELECT * FROM current_pointer WHERE singleton=1").fetchone())

    def active(self):
        p=self.pointer()
        if p["scene_sha"] is not None:
            self.read_object(p["scene_sha"])
            m=json.loads(p["manifest_json"])
            require(m["scene_sha256"]==p["scene_sha"],"active_manifest")
        return p

    def spool(self,bundle):
        require(isinstance(bundle,VerifiedArtifact),"trusted_verified_object_required")
        m=bundle.manifest
        require(m["publication_scope"]==self.scope,"wrong_bundle_scope")
        require(m["scene_sha256"]==sha(bundle.data) and m["scene_size"]==len(bundle.data),"bundle_mutated")
        target=self.object_path(m["scene_sha256"])
        if target.exists() or target.is_symlink():
            require(self.read_object(m["scene_sha256"])==bundle.data,"existing_object_conflict")
            return
        fd,tmp=tempfile.mkstemp(prefix=".staging-",dir=self.objects)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(bundle.data)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.link(tmp,target)  # POSIX atomic non-replacing name publication
            except FileExistsError:
                require(self.read_object(m["scene_sha256"])==bundle.data,"existing_object_conflict")
            fsync_dir(self.objects)
            require(self.read_object(m["scene_sha256"])==bundle.data,"spool_readback")
        finally:
            os.unlink(tmp)

    def status(self,key):
        require(valid_key(key),"operation_key")
        row=self.db.execute("SELECT receipt FROM receipts WHERE op_key=?",(key,)).fetchone()
        if row is None:
            return {"status":"unknown"}
        receipt=json.loads(row["receipt"])
        require(receipt["scope"]==self.scope,"receipt_scope")
        self.read_object(receipt["scene_sha256"])
        return receipt

    def publish(self,key,base,bundle,*,simulate_before_pointer_commit=False):
        require(valid_key(key) and type(base) is int and 0<=base<=MAX_RECORDS,"invalid_operation")
        require(isinstance(bundle,VerifiedArtifact),"trusted_verified_object_required")
        m=bundle.manifest
        # Source-only test uses simulated evidence; no claim it is native proof.
        semantics=canonical({"scope":self.scope,"key":key,"base":base,"manifest":m})
        self.spool(bundle)  # May safely leave an unreferenced immutable object on stale/crash.
        self.db.execute("BEGIN IMMEDIATE")
        try:
            previous=self.db.execute("SELECT semantics,receipt FROM receipts WHERE op_key=?",(key,)).fetchone()
            if previous:
                require(previous["semantics"]==semantics,"operation_key_conflict")
                receipt=json.loads(previous["receipt"])
                self.read_object(receipt["scene_sha256"])
                self.db.execute("COMMIT")
                return receipt
            current=self.active()
            require(current["revision"]==base,"stale_base")
            require(self.db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]<MAX_RECORDS,"receipt_capacity")
            self.read_object(m["scene_sha256"])
            rev=base+1
            receipt={"status":"published","scope":self.scope,"operation_key":key,"revision":rev,"base":base,
                     "scene_sha256":m["scene_sha256"],"manifest_sha256":identity(m),"evidence_kind":m["evidence_kind"]}
            self.db.execute("UPDATE current_pointer SET revision=?,scene_sha=?,manifest_json=? WHERE singleton=1",(rev,m["scene_sha256"],bundle.manifest_json))
            self.db.execute("INSERT INTO receipts VALUES(?,?,?)",(key,semantics,canonical(receipt)))
            if simulate_before_pointer_commit:
                raise Refusal("simulated_pointer_commit_failure")
            self.db.execute("COMMIT")
            return receipt
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise
