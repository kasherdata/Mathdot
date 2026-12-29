"""Trusted operator's bounded future native test. No existing projects/remote endpoint."""
import hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
from p0_artifact_gate import Publisher, SCENE, identity, require, sha, verify
HERE=Path(__file__).resolve().parent
SOURCE="8dd72ceb0434177875ce568b645692519b0b1833"
BLANK=b'[gd_scene format=3]\n\n[node name="MathdotOwnedScene" type="Node"]\n'
ENTRIES=[{"kind":"group","name":"Prototype","parent":-1},{"kind":"node2d","name":"Plane","parent":0,"position":[10,-20]},{"kind":"node3d","name":"Space","parent":0,"position":[1,-2,3]}]
def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def run(engine,args,env,where,marker,seconds):
    p=subprocess.run([str(engine),*args],env=env,cwd=where,capture_output=True,timeout=seconds)
    output=p.stdout.decode("utf-8","strict")+"\n"+p.stderr.decode("utf-8","strict")
    (where/(marker+".log")).write_text(output,encoding="utf-8")
    require(p.returncode==0,"process_exit_"+marker)
    require(not re.search(r"(?m)^\s*(?:ERROR|SCRIPT ERROR|WARNING):",output),"diagnostics_"+marker)
    lines=[line for line in output.splitlines() if line.startswith(marker+"=")]
    require(len(lines)==1,"marker_count_"+marker)
    proof=json.loads(lines[0].split("=",1)[1])
    require(proof.get("ok") is True,"marker_failure_"+marker)
    return proof
def main():
    require(len(sys.argv)==3,"provide absolute trusted editor path and independently pinned SHA256")
    engine=Path(sys.argv[1])
    require(engine.is_absolute() and engine.is_file(),"trusted_editor_path")
    pinned=sys.argv[2]
    require(digest(engine)==pinned,"wrong_editor_sha")
    # Operator must independently attest clean build of SOURCE. Version prefix
    # verifies expected embedded revision but is not cryptographic build provenance.
    with tempfile.TemporaryDirectory(prefix="mathdot-p0-native-publication-") as temp:
        root=Path(temp); stage=root/"stage"; stage.mkdir()
        env=os.environ.copy()
        for key in ("XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME","TMPDIR","APPDATA","LOCALAPPDATA"):
            folder=root/key; folder.mkdir(); env[key]=str(folder)
        version=subprocess.run([str(engine),"--version"],env=env,capture_output=True,timeout=30)
        require(version.returncode==0 and SOURCE[:9].encode() in version.stdout,"wrong_source_version")
        pid=os.urandom(16).hex()
        cfg=('config_version=5\n[application]\nconfig/name="Owned Publication '+pid+'"\nrun/main_scene="res://'+SCENE+'"\n[editor_plugins]\nenabled=PackedStringArray("res://addons/owned_publication/plugin.cfg")\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n[mathdot]\nowned_authoring/enabled=true\nowned_authoring/project_id="'+pid+'"\nowned_authoring/initial_scene_sha256="'+sha(BLANK)+'"\n').encode()
        add=stage/"addons"/"owned_publication"; add.mkdir(parents=True)
        sources={stage/"project.godot":cfg,add/"plugin.cfg":b'[plugin]\nname="Owned Publication Fixture"\ndescription="Exclusive fixture"\nauthor="Mathdot"\nversion="1"\nscript="plugin.gd"\n',add/"plugin.gd":(HERE/"native_plugin.gd").read_bytes(),stage/"loader.gd":(HERE/"native_loader.gd").read_bytes()}
        for path,content in sources.items():path.write_bytes(content)
        (stage/SCENE).write_bytes(BLANK)
        native=run(engine,["--headless","--editor","--path",str(stage),"--audio-driver","Dummy"],env,root,"P0_ARTIFACT_NATIVE",120)["receipt"]
        require(all(path.read_bytes()==content for path,content in sources.items()),"project_source_changed")
        project_after=digest(stage/"project.godot")
        require(digest(engine)==pinned,"engine_changed_after_native")
        # Fresh subprocess (not editor) reads fixed same bytes; no claimed
        # metadata substituted for its independent actual descriptor values.
        loaded=run(engine,["--headless","--path",str(stage),"--script","res://loader.gd","--audio-driver","Dummy"],env,root,"P0_ARTIFACT_LOADER",30)["data"]
        require(all(path.read_bytes()==content for path,content in sources.items()),"loader_source_changed")
        require(digest(engine)==pinned,"engine_changed_after_loader")
        require(identity(loaded["entries"])==identity(ENTRIES),"independent_entries_mismatch")
        expected={"publication_scope":"native-fixture","project_id":pid,"revision":3,"entries":ENTRIES,"project_sha256":sha(cfg),"engine_sha256":pinned,"source_commit":SOURCE}
        evidence={"evidence_kind":"trusted-native","engine_sha256":pinned,"source_commit":SOURCE,"project_sha_before":sha(cfg),"project_sha_after":project_after,"source_unchanged":True,"clean_exit":True,"exit_code":0,"diagnostic_count":0,"uncertain":False,"independent_loader":{"valid":True,"scene_sha256":loaded["scene_sha256"],"readback_nodes":loaded["readback_nodes"],"entries_sha256":identity(loaded["entries"]),"fresh_process":True,"resource_free":loaded["resource_free"]}}
        artifact=verify(stage,expected,native,evidence)
        pub=Publisher(root/"published","native-fixture")
        receipt=pub.publish("native-save",0,artifact)
        pub.close()
        pub=Publisher(root/"published","native-fixture")
        require(pub.status("native-save")==receipt and pub.publish("native-save",0,artifact)==receipt and pub.active()["revision"]==1,"native_restart_retry")
        pub.close()
        print(json.dumps({"pass":True,"native_receipt":native,"trusted_evidence":evidence,"publication_receipt":receipt},sort_keys=True))
if __name__=="__main__":main()
