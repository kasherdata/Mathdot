#!/usr/bin/env python3
"""Actual native pine comparison: archived control parity, descriptive screen coverage."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
PRIOR="1ed38a605897237738568e638c99c75c248bb9fefa931e8de41f67b0f9aab790"
OLD="b203ca98a6c7348e8774eaf3fe54936e9239c88873788c36c2fbcbfef724d4ed"
VIEWS=("hero14m","street14m","pine_crown3p2m","distant_hero14m")
MODES=("no_tree_control","ordinary_geometry","narrow_fascicles")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def coverage(im,background,roi):
    x0,y0,x1,y1=roi
    a=im[y0:y1,x0:x1].astype(float); b=background[y0:y1,x0:x1].astype(float)
    r,g,z=np.moveaxis(a,-1,0)
    return int(np.count_nonzero((g>1.10*r)&(g>1.05*z)&(g>15)&(np.max(abs(a-b),axis=2)>5)))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("captures",type=Path);p.add_argument("--prior",type=Path,required=True);p.add_argument("--engine-sha",required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();need(sha(a.prior)==PRIOR,"pinned bark native ordinary manifest")
    prior=json.loads(a.prior.read_text());m=json.loads((a.captures/"forest_pine.json").read_text())
    need(prior["engine"]["hash"]=="64cd57cc6dc34846f964a400be7b9a1ace3a9937","exact prior native build")
    need(m["engine"]["hash"]==a.engine_sha and m["native"] and m["renderer"]=="forward_plus" and m["driver"]=="vulkan" and m["display"].lower()!="headless" and m["dimensions"]==[960,540] and len(m["records"])==24,"actual new native manifest")
    for k,ident in m["identities"].items():
        old=prior["identities"][k]
        for field in ("seed","species","nominal_height","ordinary_geometry","local_shader_center","local_aabb"):need(ident[field]==old[field],"prior exact geometry "+k+" "+field)
        old_sig=ident["ordinary_geometry"]
        for i,mat in enumerate(ident["materials"]):
            need(mat["mode"]==MODES[i+1] and mat["shader_sha256"]==[OLD]*(1 if k=="5" else 2),"exact legacy shaders")
            current=mat["arrays"]
            if k!="4" or i==0:need(current==old_sig,"unchanged legacy/nonpine")
            else:
                need(current[0]==old_sig[0] and current[1]["indices"]==old_sig[1]["indices"] and current[1]["arrays_sha256"]!=old_sig[1]["arrays_sha256"],"pine geometry only and triangle budget")
                need(current[1]["vertices"]<=2.5*old_sig[1]["vertices"],"bounded vertex expansion")
    prior_records={r["filename"]:r for r in prior["records"]};records={r["filename"]:r for r in m["records"]}
    expected={f"{v}_{l}_{mode}.png" for v in VIEWS for l in ("noon","low_sun") for mode in MODES}
    need(set(records)==expected and {p.name for p in a.captures.glob("*.png")}==expected,"actual complete image set")
    fields=("view","lighting","target","distance_to_target","extended_ground","camera_position","camera_basis","camera_fov","hero_position","sun_shadow_enabled","sun_shadow_max_distance","sun_rotation","sun_energy","ambient_energy","background_mode")
    tree_fields=("species","kind","native_class","seed","nominal_height","position","transform","visible","picture_enabled","tree_range_end","card_exists","card_visible_node","card_range_begin","card_shadow_setting","center","camera_center_distance","camera_local_direction","wind_strength","leaf_loss","bark_detail")
    groups={};count=0;gate=[]
    for v in VIEWS:
      for l in ("noon","low_sun"):
        key=v+"_"+l;data={};meta={}
        for i,mode in enumerate(MODES):
          name=key+"_"+mode+".png";path=a.captures/name;r=records[name];meta[mode]=r
          need(sha(path)==r["sha256"] and r["mode"]==mode,"actual image hash/mode")
          with Image.open(path) as im:
            need(im.format=="PNG" and im.size==(960,540),"actual image dimensions");data[mode]=np.asarray(im.convert("RGB")).copy()
          for t in r["trees"]:
            need(t["native_class"]=="MathdotForestTree3D" and not t["picture_enabled"] and not t["card_exists"] and t["tree_range_end"]==0 and t["wind_strength"]==0 and t["leaf_loss"]==0 and t["bark_detail"]==0 and t["pine_fascicles"]==int(i==2 and t["kind"]==4),"native pine-only selection")
          p0=prior_records[name] if i<2 else meta["ordinary_geometry"]
          need(all(r[x]==p0[x] for x in fields),"matched actual camera/light")
          need(len(r["trees"])==len(p0["trees"]),"matched tree count")
          for t,old in zip(r["trees"],p0["trees"]):
            need(all(t[x]==old[x] for x in tree_fields),"unchanged tree transforms, center, shader settings")
            if i<2 or t["kind"]!=4:need(t["projected_aabb_pixels"]==old["projected_aabb_pixels"],"unchanged other AABB")
          if i<2:
            need(r["sha256"]==p0["sha256"],"archived ordinary/control byte exact");count+=1
        ordinary=data["ordinary_geometry"];candidate=data["narrow_fascicles"];bg=data["no_tree_control"]
        d=np.abs(ordinary.astype(np.int16)-candidate.astype(np.int16))
        row=dict(mean_rgb_codes=float(d.mean()),p95_rgb_codes=float(np.percentile(d,95)),changed_pixels_gt5=int(np.sum(d.max(2)>5)))
        # Predeclared fixed pine-dominated screen regions. Green changed-pixel
        # proxy, not exact silhouette/alpha/physical projected surface area.
        if v in ("pine_crown3p2m","hero14m"):
            roi=(0,0,800,540) if v=="pine_crown3p2m" else (590,100,960,540)
            old=coverage(ordinary,bg,roi);new=coverage(candidate,bg,roi);ratio=new/old if old else 0.
            passed=old>=1000 and .65<=ratio<=1.15
            gate.append(passed);row.update(coverage_roi=roi,ordinary_green_pixels=old,narrow_green_pixels=new,ratio=ratio,coverage_guard=passed)
        groups[key]=row
    need(count==16,"all archived legacy/no-tree parity")
    result=dict(scope="actual native pine-only geometry; matched ordinary pixels, screen color proxy only, no quality or performance claim",engine=a.engine_sha,prior_manifest_sha256=PRIOR,legacy_and_control_exact_images=count,coverage_guard_all=all(gate),groups=groups)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print("FOREST_PINE_AUDIT 24 actual images, 16 archived exact controls, coverage guard",all(gate),"visual review still required")
if __name__=="__main__":main()
