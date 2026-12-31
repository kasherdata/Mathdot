"""Fixed native project validation test; no caller project or command."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, tempfile
ROOT=Path(__file__).resolve().parent
CASES={"good":("project.godot","main.tscn","main.gd","proof.tres"),"warning":("project.godot","main.tscn","main.gd","proof.tres"),"broken":("project.godot","main.tscn","main.gd")}
if len(sys.argv)>2: raise SystemExit("usage: run.py [/trusted/local/godot]")
engine=os.path.abspath(sys.argv[1]) if len(sys.argv)==2 else shutil.which("godot")
if not engine or not Path(engine).is_file(): raise SystemExit("trusted local engine required")
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(p,names): return {n:sha(p/n) for n in names}
checks=0
events=[]
def check(ok,label):
    global checks
    if not ok: raise RuntimeError(label)
    checks+=1;events.append(label)
reports={}
with tempfile.TemporaryDirectory(prefix="mathdot-validation-") as td:
    root=Path(td)
    for case,names in CASES.items():
        source=ROOT/case
        expected=digest(source,names)
        expected["validate.gd"]=sha(ROOT/"validate.gd")
        full=(*names,"validate.gd")
        base=root/case
        proj=base/"project";proj.mkdir(parents=True)
        for name in names: shutil.copyfile(source/name,proj/name)
        shutil.copyfile(ROOT/"validate.gd",proj/"validate.gd")
        check(digest(proj,full)==expected,case+" exact source before")
        env=os.environ.copy()
        for key,folder in (("XDG_DATA_HOME","data"),("XDG_CONFIG_HOME","config"),("XDG_CACHE_HOME","cache"),("APPDATA","appdata"),("LOCALAPPDATA","localappdata")):
            d=base/folder;d.mkdir();env[key]=str(d)
        cp=subprocess.run([engine,"--headless","--path",str(proj),"--script","validate.gd"],cwd=proj,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace",timeout=90)
        lines=[x[len("PROJECT_VALIDATION_REPORT="):] for x in cp.stdout.splitlines() if x.startswith("PROJECT_VALIDATION_REPORT=")]
        check(len(lines)==1,case+" exactly one report")
        report=json.loads(lines[0])
        reports[case]={"exit":cp.returncode,"report":report,"source_sha256":expected}
        check(report["schema"]==1 and report["revision"]=="mathdot-project-validation-v1",case+" report identity")
        check(report["dependencies"]==["res://main.gd","res://proof.tres"],case+" native dependencies exact")
        if case=="good":
            check(cp.returncode==0 and "ERROR:" not in cp.stdout,case+" clean exit")
            check(report["issues"]==[] and report["errors"]==0 and report["warnings"]==0,case+" no diagnostics")
            check(all(report[k] for k in ("script_ok","resource_ok","input_action_ok","input_binding_ok","scene_ok")) and not report["scene_load_skipped"],case+" all native checks pass")
        elif case=="warning":
            check(cp.returncode==0 and "ERROR:" not in cp.stdout,case+" nonblocking warning exit")
            check(report["issues"]==[{"code":"MISSING_INPUT_ACTION","resource":"fixture_jump","severity":"warning"}] and report["warnings"]==1 and report["errors"]==0,case+" exact typed warning")
            check(report["script_ok"] and report["resource_ok"] and report["scene_ok"] and not report["input_action_ok"] and not report["input_binding_ok"] and not report["scene_load_skipped"],case+" scene still loads")
        else:
            check(cp.returncode==2 and "SCRIPT ERROR: Parse Error:" in cp.stdout and 'Failed to load script "res://main.gd"' in cp.stdout,case+" intentional native parse failure")
            check(report["issues"]==[
                {"code":"MISSING_DEPENDENCY","resource":"res://proof.tres","severity":"error"},
                {"code":"SCRIPT_PARSE_OR_LOAD","resource":"res://main.gd","severity":"error"},
                {"code":"MISSING_REQUIRED_RESOURCE","resource":"res://proof.tres","severity":"error"},
                {"code":"MISSING_INPUT_ACTION","resource":"fixture_jump","severity":"warning"}],case+" exact typed diagnostics")
            check(report["errors"]==3 and report["warnings"]==1 and report["scene_load_skipped"] and not any(report[k] for k in ("scene_ok","script_ok","resource_ok","input_action_ok","input_binding_ok")),case+" failed mandatory gates")
            check(not (proj/"proof.tres").exists(),case+" missing dependency not created")
        check(digest(proj,full)==expected and digest(source,names)=={n:expected[n] for n in names} and sha(ROOT/"validate.gd")==expected["validate.gd"],case+" source unchanged")
print(json.dumps({"checks":checks,"events":events,"reports":reports},indent=2))
print(f"NATIVE_PROJECT_VALIDATION_CHECKS={checks} PASS")
