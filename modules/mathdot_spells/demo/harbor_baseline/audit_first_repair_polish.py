#!/usr/bin/env python3
"""Actual rerendered first-repair versus current polish, with pinned historical evidence."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image
import numpy as np
ENGINE="c549ee450eddca69e2ecdb4f9a2e0327bb1e27b9"
ARCHIVE="7d129c79d96d93a764bad3e48473adad62c2943724eeeeb7e86b7c8ef6ff49c0"
PRIOR_DIGESTS="a8415ab2dbec23f491c5f064d28d8792dbe9d90cce91d31a60634ed391e6d299"
PRIOR_MANIFEST="d9345e13ba5e338c124c0592b6472a5fcb12cb6c0d8693f309a05e4e7dc03d2c"
PRIOR_AUDIT="db499557e932ccc574ce9556d5ab77c4ca98dfb07fc5053ec638281c6b2c6e13"

def need(ok,msg):
    if not ok: raise ValueError(msg)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pixels(path):
    with Image.open(path) as im:
        need(im.size==(960,540) and im.format=="PNG","actual PNG "+str(path))
        return np.array(im.convert("RGB"))
def delta(a,b):
    d=np.abs(a.astype(np.int16)-b.astype(np.int16))
    return dict(mean_rgb_codes=float(d.mean()),fraction_max_channel_gt5=float((d.max(2)>5).mean()))

def load(root,engine):
    m=json.loads((root/"spell_repair.json").read_text())
    need(m["engine"]["hash"]==engine and m["native"] and m["renderer"]=="forward_plus" and m["driver"]=="vulkan","wrong native engine")
    records={x["filename"]:x for x in m["records"]}
    need(len(records)==56 and set(records)=={f.name for f in root.glob("*.png")},"capture count")
    for name,x in records.items():
        need(digest(root/name)==x["sha256"],"current actual hash "+name)
    return records

def main():
    p=argparse.ArgumentParser()
    p.add_argument("first",type=Path);p.add_argument("polish",type=Path)
    p.add_argument("--prior-digests",type=Path,required=True);p.add_argument("--prior-manifest",type=Path,required=True);p.add_argument("--prior-audit",type=Path,required=True)
    p.add_argument("--engine-sha",required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    for path,sha in ((a.prior_digests,PRIOR_DIGESTS),(a.prior_manifest,PRIOR_MANIFEST),(a.prior_audit,PRIOR_AUDIT)):
        need(digest(path)==sha,"prior archive metadata hash "+str(path))
    old=json.loads(a.prior_manifest.read_text());audit=json.loads(a.prior_audit.read_text())
    need(old["engine"]["hash"]==ENGINE and old["native"] and audit["engine"]==ENGINE and audit["passed_integrity"],"prior linked native identity")
    prior={x["filename"]:x for x in old["records"]}
    prior_sha={}
    for line in a.prior_digests.read_text().splitlines():
        sha,name=line.split("  ",1)
        q=Path(name)
        if q.parent==Path("spell-repair"):
            need(q.name not in prior_sha,"duplicate prior digest")
            prior_sha[q.name]=sha
    first=load(a.first,a.engine_sha);polish=load(a.polish,a.engine_sha)
    need(set(prior)==set(prior_sha)==set(first)==set(polish),"prior/first/polish names")
    rows=[]
    for name in sorted(first):
        p,f,n=prior[name],first[name],polish[name]
        need(p["sha256"]==prior_sha[name],"prior manifest digest disagreement")
        fields=("mode","view","lighting","camera_position","camera_target","camera_fov","hero_position","spell_origin","glow_enabled")
        for k in fields:
            need(p[k]==f[k]==n[k],"unaligned prior/first/polish metadata "+name+" "+k)
        if "effect" in p:
            need(p["effect"]==f["effect"],"first rerender native metadata mismatch "+name)
            for k in ("native_class","kind","seed","quality","elapsed","phase","progress","alpha","scale","light_energy","light_radius","light_position","light_visible","light_color","shadows","body_visible","overlay_visible","authored_visible"):
                need(f["effect"][k]==n["effect"][k],"polish changed native state "+name+" "+k)
        d=delta(pixels(a.first/name),pixels(a.polish/name))
        if f["mode"] in ("ordinary_no_spell","native_light_only"):
            need(d["mean_rgb_codes"]<.2 and d["fraction_max_channel_gt5"]<.001,"polish changed common scene/light-only "+name)
        rows.append(dict(filename=name,mode=f["mode"],prior_first_sha256=prior_sha[name],same_run_first_sha256=f["sha256"],polish_sha256=n["sha256"],first_exact_prior_match=f["sha256"]==prior_sha[name],**d))
    hits=sum(x["first_exact_prior_match"] for x in rows)
    report=dict(scope="same-run first repair versus polish native stills; historic byte match separately reported, no visual quality claim",prior_first_engine=ENGINE,prior_first_artifact=18444968256,prior_first_archive_sha256=ARCHIVE,current_engine=a.engine_sha,prior_first_exact_matches=hits,prior_first_exact_mismatches=56-hits,rows=rows)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print("FIRST_REPAIR_PRIOR_EXACT_MATCHES",hits,"of 56; verified direct first→polish comparison")
if __name__=="__main__":main()
