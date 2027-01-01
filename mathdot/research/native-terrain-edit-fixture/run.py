"""Run fixed synthetic terrain editor proof in a disposable project."""
import os, pathlib, shutil, subprocess, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parent
if len(sys.argv)>2: raise SystemExit("usage: run.py [/trusted/godot]")
engine=os.path.abspath(sys.argv[1]) if len(sys.argv)==2 else shutil.which("godot")
if not engine or not pathlib.Path(engine).is_file(): raise SystemExit("trusted local engine required")
with tempfile.TemporaryDirectory(prefix="mathdot-terrain-") as td:
    base=pathlib.Path(td)
    project=base/"project"
    shutil.copytree(ROOT/"fixture",project,ignore=shutil.ignore_patterns(".godot","*.uid"))
    env=os.environ.copy()
    for key,folder in (("XDG_DATA_HOME","data"),("XDG_CONFIG_HOME","config"),("XDG_CACHE_HOME","cache"),("APPDATA","appdata"),("LOCALAPPDATA","localappdata")):
        d=base/folder;d.mkdir();env[key]=str(d)
    cp=subprocess.run([engine,"--headless","--editor","--path",str(project)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace",timeout=120)
    print(cp.stdout,end="")
    ok=cp.returncode==0 and "NATIVE_TERRAIN_CHECKS=26 FAILED=0" in cp.stdout and "ERROR:" not in cp.stdout
    raise SystemExit(0 if ok else 1)
