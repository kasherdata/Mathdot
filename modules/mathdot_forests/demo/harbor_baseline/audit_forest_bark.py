#!/usr/bin/env python3
"""Audit actual matched native bark stills, archived ordinary baseline parity."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
PRIOR="31b05a037055d82f5c39d8abaf08cc6dc9e759e00eb6c49cefd8972a7088fb9f"
OLD="b203ca98a6c7348e8774eaf3fe54936e9239c88873788c36c2fbcbfef724d4ed"
NEW="78cf94d20207b1dab125d70458ed0d4cbc1e5be365c1660d3a3eb3ac5139cd34"
VIEWS=("hero14m","street14m","oak_root3p2m","pine_crown3p2m","distant_hero14m")
MODES=("no_tree_control","ordinary_geometry","colour_only","bark_relief")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def delta(a,b):
    d=np.abs(a.astype(np.int16)-b.astype(np.int16))
    return {"mean_rgb_codes":float(d.mean()),"p95_rgb_codes":float(np.percentile(d,95)),"changed_pixels_gt5":int(np.sum(d.max(2)>5))}
def texture_roi(im,box):
    # Fixed visual interior oak trunk patch; descriptive high-pass luma.
    c=Image.fromarray(im).crop(box).convert("L")
    a=np.asarray(c,float);b=np.asarray(c.filter(ImageFilter.GaussianBlur(2)),float)
    h=(a-b)[5:-5,5:-5]
    return {"mean_luma":float(a.mean()),"highpass_rms_codes":float(np.sqrt(np.mean(h*h))),"median_horizontal_luma_gradient":float(np.median(abs(np.diff(a,axis=1))))}
def main():
    p=argparse.ArgumentParser();p.add_argument("captures",type=Path);p.add_argument("--prior",type=Path,required=True);p.add_argument("--engine-sha",required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();need(sha(a.prior)==PRIOR,"pinned original native baseline manifest")
    prior=json.loads(a.prior.read_text());m=json.loads((a.captures/"forest_bark.json").read_text())
    need(prior["engine"]["hash"]=="6c47009b3484a814f5884baa89cabd26749310e7" and prior["pass"]=="beauty","prior native beauty")
    need(m["engine"]["hash"]==a.engine_sha and m["native"] and m["renderer"]=="forward_plus" and m["driver"]=="vulkan" and m["display"].lower()!="headless" and m["dimensions"]==[960,540] and len(m["records"])==40,"actual new native manifest")
    for k,ident in m["identities"].items():
        old=prior["identities"][k]
        for field in ("seed","species","nominal_height","ordinary_geometry","local_shader_center","local_aabb"):need(ident[field]==old[field],"prior exact geometry "+k+" "+field)
        for i,mat in enumerate(ident["materials"]):
            need(mat["arrays"]==ident["ordinary_geometry"] and mat["mode"]==MODES[i+1],"same material geometry")
            need(mat["wood_shader_sha256"]==(OLD if i==0 else NEW),"pinned material shader")
            need(mat["leaf_shader_sha256"]==("" if k=="5" else OLD),"exact old leaf shader")
    groups={};prior_records={r["filename"]:r for r in prior["records"]}
    records={r["filename"]:r for r in m["records"]}
    expected={f"{v}_{l}_{mode}.png" for v in VIEWS for l in ("noon","low_sun") for mode in MODES}
    need(set(records)==expected and {p.name for p in a.captures.glob("*.png")}==expected,"actual image set")
    meta_fields=("view","lighting","target","distance_to_target","extended_ground","camera_position","camera_basis","camera_fov","hero_position","sun_shadow_enabled","sun_shadow_max_distance","sun_rotation","sun_energy","ambient_energy","background_mode")
    base_tree_fields=("species","kind","native_class","seed","nominal_height","position","transform","visible","picture_enabled","tree_range_end","card_exists","card_visible_node","card_range_begin","card_shadow_setting","center","camera_center_distance","camera_local_direction","projected_aabb_pixels","wind_strength","leaf_loss")
    prior_exact_count=0
    for v in VIEWS:
        for l in ("noon","low_sun"):
            key=v+"_"+l;data={};meta={}
            for i,mode in enumerate(MODES):
                name=key+"_"+mode+".png";path=a.captures/name;r=records[name];meta[mode]=r
                need(sha(path)==r["sha256"] and r["mode"]==mode,"actual image hash/mode")
                with Image.open(path) as im:
                    need(im.format=="PNG" and im.size==(960,540),"image dimensions");data[mode]=np.asarray(im.convert("RGB")).copy()
                for t in r["trees"]:
                    need(t["native_class"]=="MathdotForestTree3D" and not t["picture_enabled"] and not t["card_exists"] and t["tree_range_end"]==0 and t["wind_strength"]==0 and t["leaf_loss"]==0 and t["bark_detail"]==max(i-1,0),"native tree selection")
                if i<2:
                    p0=prior_records[name]
                    need(r["sha256"]==p0["sha256"],"legacy/control raw PNG no longer exact: "+name)
                    prior_exact_count+=1
                    need(all(r[x]==p0[x] for x in meta_fields),"legacy metadata changed")
                    for t,p in zip(r["trees"],p0["trees"]):
                        need(all(t[x]==p[x] for x in base_tree_fields),"prior tree metadata changed")
                if i>=2:
                    b=meta["ordinary_geometry"]
                    need(all(r[x]==b[x] for x in meta_fields),"matched camera/light")
                    need(len(r["trees"])==len(b["trees"]),"matched tree count")
                    for t,p in zip(r["trees"],b["trees"]):
                        need(all(t[x]==p[x] for x in base_tree_fields),"same tree geometry/transform")
            row={"legacy_vs_colour":delta(data["ordinary_geometry"],data["colour_only"]),"legacy_vs_relief":delta(data["ordinary_geometry"],data["bark_relief"]),"colour_vs_relief":delta(data["colour_only"],data["bark_relief"])}
            if v=="oak_root3p2m":
                row["fixed_oak_interior_roi"]={mode:texture_roi(data[mode],(395,185,445,290)) for mode in MODES[1:]}
            groups[key]=row
    result={"scope":"actual native matched images; strict archived default pixel parity, colour vs relief descriptive not quality/performance","engine":a.engine_sha,"prior_manifest_sha256":PRIOR,"legacy_and_control_exact_images":prior_exact_count,"groups":groups}
    need(prior_exact_count==20,"all archived legacy/no-tree parity")
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print("FOREST_BARK_AUDIT 40 actual images, 20 archived controls byte exact; inspect visual result")
if __name__=="__main__":main()
