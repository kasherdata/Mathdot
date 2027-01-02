#!/usr/bin/env python3
"""Native root comparison: exact archived controls, descriptive image differences, no quality or GPU claim."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
PRIOR_BLOB="174301159fecb1c0db60d1330bd4ee76a830b4ec"
VIEWS=("hero14m","street14m","oak_root3p2m","oak_low_plane3p2m")
LIGHTS=("noon","low_sun")
MODES=("no_tree_control","ordinary_geometry","buried_base","flared_collar")
MATCH=("camera_position","camera_basis","camera_fov","hero_position","sun_shadow_enabled","sun_shadow_max_distance","sun_rotation","sun_energy","ambient_energy","background_mode","target","distance_to_target","extended_ground")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gitblob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("captures",type=Path);p.add_argument("--prior",type=Path,required=True);p.add_argument("--engine-sha",required=True)
    p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    raw=a.prior.read_bytes();need(gitblob(raw)==PRIOR_BLOB,"exact archived original manifest blob")
    prior=json.loads(raw);prev={r["filename"]:r for r in prior["records"]}
    src=json.loads((a.captures/"forest_root.json").read_text())
    need(src["native"] and src["engine"]["hash"]==a.engine_sha and src["renderer"]=="forward_plus" and src["driver"]=="vulkan" and src["display"].lower()!="headless" and src["dimensions"]==[960,540],"actual native render identity")
    motion=src["pass"]=="motion";need(motion or src["pass"]=="beauty","known capture pass")
    expected={f"oak_motion_{i:02d}_{mode}.png" for i in range(12) for mode in MODES[1:]} if motion else {f"{v}_{l}_{m}.png" for v in VIEWS for l in LIGHTS for m in MODES}
    records={r["filename"]:r for r in src["records"]}
    need(len(src["records"])==len(expected) and set(records)==expected and {f.name for f in a.captures.glob("*.png")}==expected,"exact complete image set")
    for kind,identity in src["identities"].items():
        old=prior["identities"][kind]
        need(identity["ordinary_geometry"]==old["ordinary_geometry"] and identity["local_shader_center"]==old["local_shader_center"] and identity["local_aabb"]==old["local_aabb"],"legacy geometry/metadata exact "+kind)
        modes=identity["materials"];need([m["mode"] for m in modes]==list(MODES[1:]),"identity mode list")
        base=modes[0]["arrays"];need(base==identity["ordinary_geometry"],"native baseline identity")
        for i,m in enumerate(modes[1:],1):
            x=m["arrays"];need(m["shader_sha256"]==modes[0]["shader_sha256"],"unchanged shader")
            if kind=="0":
                need(x[0]["indices"]==base[0]["indices"]+(168 if i==2 else 0) and x[0]["arrays_sha256"]!=base[0]["arrays_sha256"] and x[0]["lods_sha256"]==base[0]["lods_sha256"] and x[1]==base[1],"oak wood budget and exact leaf/LOD")
            else:need(x==base,"nonoak exact")
    need(set(src["identities"])=={"0","4","6"},"fixture identity set")
    data={};exact=0
    for name,r in records.items():
        f=a.captures/name;need(sha(f)==r["sha256"],"PNG hash "+name)
        with Image.open(f) as im:
            need(im.size==(960,540) and im.format=="PNG","native PNG dimensions");data[name]=np.array(im.convert("RGB"),dtype=np.int16)
        m=r["mode"];need(m in MODES and r["lighting"] in LIGHTS,"known mode")
        for t in r["trees"]:
            need(t["native_class"]=="MathdotForestTree3D" and not t["picture_enabled"] and not t["card_exists"] and t["tree_range_end"]==0 and not t["bark_detail"] and not t["pine_fascicles"] and t["wind_strength"]==0 and t["leaf_loss"]==0,"feature isolation")
            need(t["visible"]==(m!="no_tree_control") and t["root_base"]==(0 if t["kind"]!=0 or m=="no_tree_control" else MODES.index(m)-1),"actual mode visibility")
        if not motion and r["view"] in VIEWS[:3] and m in MODES[:2]:
            need(name in prev and r["sha256"]==prev[name]["sha256"],"archived old/no-tree PNG exact "+name)
            need(all(r[k]==prev[name][k] for k in MATCH),"archived camera/light exact");exact+=1
    need(exact==(0 if motion else 12),"archived parity count")
    groups=[]
    def compare(x,y,roi):
        diff=np.abs(x-y)
        out={"mean_rgb_codes":float(diff.mean()),"changed_pixels_gt5":int((diff.max(axis=2)>5).sum())}
        if len(roi)==4:
            x0,y0,x1,y1=roi;need(0<=x0<=x1<=960 and 0<=y0<=y1<=540,"fixed projected ROI bounds")
            sub=diff[y0:y1,x0:x1]
            if sub.size:
                out.update(roi=roi,roi_mean_rgb_codes=float(sub.mean()),roi_pixels_gt5=int((sub.max(axis=2)>5).sum()),roi_pixels=(x1-x0)*(y1-y0))
        return out
    if motion:
        pairset=[(f"oak_motion_{i:02d}",[f"oak_motion_{i:02d}_{m}.png" for m in MODES[1:]]) for i in range(12)]
    else:
        pairset=[(f"{v}_{l}",[f"{v}_{l}_{m}.png" for m in MODES[1:]]) for v in VIEWS for l in LIGHTS]
    for group,names in pairset:
        baseline,buried,collar=[records[n] for n in names]
        for r in (buried,collar):
            need(all(r[k]==baseline[k] for k in MATCH) and r["root_roi"]==baseline["root_roi"],"matched camera/light/ROI "+group)
            need([t["transform"] for t in r["trees"]]==[t["transform"] for t in baseline["trees"]],"matched transforms")
            if motion:need(r["frame"]==baseline["frame"] and r["camera_angle"]==baseline["camera_angle"],"matched camera sample")
        roi=baseline["root_roi"]
        if motion or "root3p2m" in group or "plane3p2m" in group:need(len(roi)==4 and roi[2]>roi[0] and roi[3]>roi[1],"nonempty close root ROI")
        groups.append({"group":group,"legacy_vs_buried":compare(data[names[0]],data[names[1]],roi),"buried_vs_collar":compare(data[names[1]],data[names[2]],roi)})
    summary={"scope":"actual native ordinary oak root comparison, descriptive pixel changes only; independent visual acceptance remains required","engine":a.engine_sha,"pass":src["pass"],"images":len(records),"legacy_and_control_exact_images":exact,"groups":groups}
    a.output.write_text(json.dumps(summary,indent=2)+"\n")
    print("FOREST_ROOT_AUDIT",len(records),"actual images,",exact,"archived exact controls; visual review still required")
if __name__=="__main__":main()
