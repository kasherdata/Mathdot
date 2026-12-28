"""Headless native export-pack proof, fixed disposable project and trusted engine."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
FILES = ("project.godot", "main.tscn", "main.gd", "main.gd.uid", "proof.tres", "export_presets.cfg")
PRESET = "Fixture Linux Pack"
MARKER = "RELEASE_PACK_PROOF=true points=2 revision=mathdot-release-fixture-v1"
if len(sys.argv) > 2:
    raise SystemExit("usage: run.py [/trusted/local/godot]")
engine = os.path.abspath(sys.argv[1]) if len(sys.argv) == 2 else shutil.which("godot")
if not engine or not Path(engine).is_file():
    raise SystemExit("trusted local engine required")
checks = 0
events = []
def check(ok, label):
    global checks
    if not ok:
        raise RuntimeError(label)
    checks += 1
    events.append(label)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(dir, names=FILES):
    return {n: sha(dir/n) for n in names}
source = digest(ROOT/"fixture")
def launch(args, cwd, env):
    r = subprocess.run([engine, *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       errors="replace", timeout=150)
    return r.returncode, r.stdout
def clean(rc, out, label):
    check(rc == 0 and "ERROR:" not in out, label)
with tempfile.TemporaryDirectory(prefix="mathdot-release-proof-") as td:
    base = Path(td)
    packs = []
    copies = []
    for repeat in range(2):
        scope = base/str(repeat)
        project = scope/"project"
        outdir = scope/"pack-only"
        project.mkdir(parents=True)
        outdir.mkdir()
        env = os.environ.copy()
        for key, folder in (("XDG_DATA_HOME","data"), ("XDG_CONFIG_HOME","config"), ("XDG_CACHE_HOME","cache"), ("APPDATA","appdata"), ("LOCALAPPDATA","localappdata")):
            d = scope/folder
            d.mkdir()
            env[key] = str(d)
        for name in FILES:
            shutil.copyfile(ROOT/"fixture"/name, project/name)
        check(digest(project) == source, f"copy {repeat} source exact")
        rc, log = launch(["--headless","--editor","--import","--path",str(project)],project,env)
        clean(rc, log, f"copy {repeat} native import")
        pack=outdir/"fixture.pck"
        rc, log=launch(["--headless","--path",str(project),"--export-pack",PRESET,str(pack)],project,env)
        clean(rc,log,f"copy {repeat} native export-pack")
        check(pack.is_file() and 32 < pack.stat().st_size < 1024*1024 and pack.read_bytes()[:4]==b"GDPC",f"copy {repeat} pack header and bounded size")
        check(digest(project)==source,f"copy {repeat} source exact after export")
        # Pack-only run from isolated directory, rename source to ensure original path unavailable.
        hidden=scope/"archived-project"
        project.rename(hidden)
        check(list(outdir.iterdir())==[pack],f"copy {repeat} pack-only directory")
        rc, log=launch(["--headless","--main-pack",str(pack)],outdir,env)
        clean(rc,log,f"copy {repeat} pack runtime exit clean")
        check(MARKER in log,f"copy {repeat} native packed resource proof")
        check(digest(hidden)==source,f"copy {repeat} source exact after pack run")
        packs.append({"bytes":pack.stat().st_size,"sha256":sha(pack)})
        hidden.rename(project)
        copies.append((project,outdir,env))
    project,outdir,env=copies[-1]
    invalid=outdir/"invalid.pck"
    rc, log=launch(["--headless","--path",str(project),"--export-pack","No Such Fixture Profile",str(invalid)],project,env)
    check(rc!=0 and "Invalid export preset name" in log and not invalid.exists(),"invalid profile native refusal, no pack")
    check(digest(project)==source,"invalid profile leaves source exact")
    preset=project/"export_presets.cfg"
    held=project.parent/"held-preset.cfg"
    preset.rename(held)
    missing=outdir/"missing.pck"
    rc, log=launch(["--headless","--path",str(project),"--export-pack",PRESET,str(missing)],project,env)
    check(rc!=0 and ("doesn't have an" in log and "export_presets.cfg" in log) and not missing.exists(),"missing profile native refusal, no pack")
    check(not preset.exists() and sha(held)==source["export_presets.cfg"] and digest(project,FILES[:-1])=={n:source[n] for n in FILES[:-1]},"missing profile leaves remaining source exact")
    held.rename(preset)
    check(digest(project)==source and digest(ROOT/"fixture")==source,"all final fixed source bytes exact")
    print(json.dumps({"checks":checks,"source_sha256":source,"packs":packs,"pack_byte_reproducible":packs[0]==packs[1],"events":events},indent=2))
    print(f"NATIVE_RELEASE_PACK_CHECKS={checks} PASS")
