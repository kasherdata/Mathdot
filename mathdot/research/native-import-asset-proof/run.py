"""Run trusted fixture source in fresh temp dirs; never imports user files."""
import os, pathlib, shutil, subprocess, sys, tempfile, json, hashlib
ROOT=pathlib.Path(__file__).resolve().parent
# Optional explicit trusted local Godot executable as launch configuration only.
engine=os.path.abspath(sys.argv[1]) if len(sys.argv)==2 else shutil.which("godot")
assert engine and pathlib.Path(engine).is_file() and len(sys.argv)<=2
with tempfile.TemporaryDirectory(prefix="mathdot-asset-proof-") as tmp:
 base=pathlib.Path(tmp); project=base/"project"; project.mkdir()
 for name in ("fixture.py","validate.gd","project.godot"):
  shutil.copyfile(ROOT/name,project/name)
 env=os.environ.copy()
 for k,v in (("XDG_CONFIG_HOME","config"),("XDG_DATA_HOME","data"),("XDG_CACHE_HOME","cache"),("APPDATA","appdata"),("LOCALAPPDATA","localappdata")):
  p=base/v;p.mkdir();env[k]=str(p)
 def run(args, marker=None):
  p=subprocess.run(args,cwd=project,env=env,capture_output=True,text=True,errors="replace",timeout=120)
  if p.returncode or "ERROR:" in p.stdout+p.stderr or (marker and marker not in p.stdout):
   raise RuntimeError(p.stdout+p.stderr)
  return p.stdout
 pre=run([sys.executable,"fixture.py"],"PREFLIGHT_CASES 8")
 digest=hashlib.sha256((project/"fixture.glb").read_bytes()).hexdigest()
 direct=run([engine,"--headless","--path",str(project),"--script","validate.gd"],"NATIVE_GLTF_CASES=17 FAILURES=0")
 imported=run([engine,"--headless","--editor","--import","--path",str(project)])
 assert (project/"fixture.glb.import").exists()
 assert hashlib.sha256((project/"fixture.glb").read_bytes()).hexdigest()==digest
 replay=run([engine,"--headless","--path",str(project),"--script","validate.gd","--","--imported"],"NATIVE_GLTF_CASES=17 FAILURES=0")
 print(json.dumps({"fixture_sha256":digest,"preflight":pre,"direct":direct,"editor_import":"exit 0, no ERROR, import metadata exists, fixture bytes unchanged","imported":replay},indent=2))
