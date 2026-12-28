"""Fixed original 3D area lighting/GI visual smoke; no arbitrary project input."""
import argparse, hashlib,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN={"project.godot":"b5c9f582333e18df7063239d656bdedf882bb5b161176ee0d68f3beac05fd170","area_probe.gd":"ebcc931d2df82260821364d0e112b5f16ddbad0f70610cc5ea100cd64921d2f5"}
NAMES=("01_area_off","02_area_on","03_area_fog","04_area_sdfgi","05_area_voxelgi")
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--godot",required=True);a=p.parse_args()
    g=Path(a.godot)
    if not g.is_absolute() or not g.is_file():p.error("trusted absolute Godot executable required")
    dest=Path(tempfile.mkdtemp(prefix="mathdot-area-gi-"));print("output:",dest,flush=True)
    for n,h in PIN.items():
        b=(HERE/n).read_bytes().replace(b"\r\n",b"\n")
        if sha(b)!=h:raise ValueError("fixture changed: "+n)
        (dest/n).write_bytes(b)
    cmd=[str(g),"--path",str(dest),"--rendering-method","forward_plus","--rendering-driver","vulkan","--audio-driver","Dummy","--script","res://area_probe.gd","--quit-after","1100"]
    proc=subprocess.run(cmd,cwd=dest,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=150,check=False)
    log=proc.stdout.decode("utf-8",errors="replace");(dest/"run.log").write_text(log,encoding="utf-8")
    marks=[l.split("=",1)[1] for l in log.splitlines() if l.startswith("AREA_GI_RESULT=")]
    if proc.returncode or len(marks)!=1 or re.search(r"(?m)^(ERROR|SCRIPT ERROR|SHADER ERROR):",log):raise ValueError(f"render failed exit={proc.returncode} markers={len(marks)}")
    r=json.loads(marks[0]);adapter=r.get("adapter","").lower()
    if not adapter or any(s in adapter for s in ("llvmpipe","lavapipe","swiftshader","software","basic render")) or r.get("driver")!="vulkan" or r.get("renderer")!="forward_plus" or r.get("captures")!=5 or r.get("size")!=[640,360] or r.get("voxel_cell_bytes",0)<=0 or r.get("voxel_octree_bytes",0)<=0:raise ValueError("invalid render/bake evidence")
    if r["area_delta"]["rms"]<.002 or r["fog_delta"]["rms"]<.002:raise ValueError("missing expected area/fog signal")
    report={"data":r,"png_sha256":{},"launcher_sha256":sha(g.read_bytes())}
    sibling=g.with_name(g.name.replace(".console.exe",".exe"))
    if sibling!=g and sibling.is_file():report["native_sha256"]=sha(sibling.read_bytes())
    for n in NAMES:
        b=(dest/(n+".png")).read_bytes()
        if not b.startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError("no PNG"+n)
        report["png_sha256"][n]=sha(b)
    (dest/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
