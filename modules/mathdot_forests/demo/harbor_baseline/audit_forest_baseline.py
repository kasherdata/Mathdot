#!/usr/bin/env python3
"""Actual native original forest captures: integrity and descriptive differences only."""
import argparse,hashlib,json,math
from pathlib import Path
from PIL import Image
import numpy as np

MODES=("no_tree_control","ordinary_geometry","old_picture")
KINDS={0:"oak",2:"palm",4:"pine",5:"dead",6:"bush"}
HEIGHTS={0:7,2:7,4:8,5:6,6:2}
DISTS=[88,90.25,100,109.75,112]
ANGLES=[[0,35],[22.5,52.5]]
BEAUTY=[("hero14m",14),("street14m",14),("oak_root3p2m",3.2),("pine_crown3p2m",3.2),("distant_hero14m",14)]
COMMON=("view","lighting","target","distance_to_target","extended_ground","camera_position","camera_basis","camera_fov","hero_position","sun_shadow_enabled","sun_shadow_max_distance","sun_rotation","sun_energy","ambient_energy","background_mode")
TREE_COMMON=("species","kind","native_class","seed","nominal_height","position","transform","center","camera_center_distance","camera_local_direction","projected_aabb_pixels","wind_strength","leaf_loss")

def require(v,msg):
    if not v:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def image(path):
    with Image.open(path) as im:
        require(im.format=="PNG" and im.size==(960,540),"actual native 960x540 PNG "+str(path))
        return np.array(im.convert("RGB"))
def dcode(a,b):return np.max(np.abs(a.astype(np.int16)-b.astype(np.int16)),axis=2)
def rgbdelta(a,b):
    d=np.abs(a.astype(np.int16)-b.astype(np.int16))
    return {"mean_rgb_codes":float(d.mean()),"p95_rgb_codes":float(np.percentile(d,95)),"fraction_maxchannel_gt5":float((d.max(2)>5).mean())}
def maskstats(m):
    y,x=np.nonzero(m)
    return {"pixels":int(len(x)),"bbox":[int(x.min()),int(y.min()),int(x.max()),int(y.max())] if len(x) else None,"centroid":[float(x.mean()),float(y.mean())] if len(x) else None}
def dilate(mask):
    p=np.pad(mask,1,mode="constant")
    return np.logical_or.reduce([p[j:j+mask.shape[0],i:i+mask.shape[1]] for j in range(3) for i in range(3)])
def compare_mask(a,b,bg):
    da,db=dcode(a,bg),dcode(b,bg)
    rows=[]
    for th in (2,5,10):
        A=da>th;B=db>th
        union=np.count_nonzero(A|B);intersection=np.count_nonzero(A&B)
        na=np.count_nonzero(A);nb=np.count_nonzero(B)
        require(na>0,"ordinary geometry diagnostic mask empty at threshold "+str(th))
        # Empty old card is an observed failure, not an invalid baseline.
        rows.append({"threshold":th,"ordinary":maskstats(A),"old_picture":maskstats(B),"iou":float(intersection/union) if union else None,"ordinary_covered_within_1px":float(np.count_nonzero(A&dilate(B))/na),"card_covered_within_1px":float(np.count_nonzero(B&dilate(A))/nb) if nb else 0.0})
    return rows

def check_trees(record,mode,identities,allowed):
    require([x["kind"] for x in record["trees"]]==allowed,"unexpected native tree identities")
    for t in record["trees"]:
        k=t["kind"]
        require(t["species"]==KINDS[k] and t["native_class"]=="MathdotForestTree3D" and t["seed"]==1234 and t["nominal_height"]==HEIGHTS[k],"native class/seed/height")
        require(t["wind_strength"]==0 and t["leaf_loss"]==0,"nonstatic baseline")
        require(t["visible"]==(mode!="no_tree_control"),"native tree node visibility")
        require(t["picture_enabled"]==(mode=="old_picture"),"native mode mismatch")
        require(t["card_exists"]==(mode=="old_picture") and t["card_visible_node"]==(mode=="old_picture"),"old card child visibility")
        require(abs(t["tree_range_end"]-(110 if mode=="old_picture" else 0))<1e-6,"tree visibility range")
        require(abs(t["card_range_begin"]-(90 if mode=="old_picture" else 0))<1e-6,"card visibility range")
        if mode=="old_picture":require(t["card_shadow_setting"]==0,"old card shadows must be disabled")
        center=np.array(t["center"]);cam=np.array(record["camera_position"])
        require(abs(np.linalg.norm(center-cam)-t["camera_center_distance"])<2e-5,"distance metadata")
        require(abs(np.linalg.norm(t["camera_local_direction"])-1)<1e-5,"tree local view direction")
        require(str(k) in identities,"missing baked mesh identity")

def main():
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path)
    p.add_argument("--engine-sha",required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();root=a.folder
    m=json.loads((root/"forest_baseline.json").read_text())
    require(m["engine"]["hash"]==a.engine_sha and m["native"] and m["renderer"]=="forward_plus" and m["driver"]=="vulkan" and m["display"].lower()!="headless","actual linked Forward+ required")
    require(m["dimensions"]==[960,540] and m["checks"]>0,"actual dimensions/checks")
    beauty=m["pass"]=="beauty";require(beauty or m["pass"]=="diagnostic","pass")
    identities=m["identities"]
    require(set(identities)==({"0","2","4","5","6"} if beauty else {"0","2","4","5"}),"source tree coverage")
    for key,x in identities.items():
        require(x["ordinary_geometry"]==x["old_picture_geometry"],"different actual mesh geometry/ordinary indexed LOD")
        require(x["atlas"]==[768,288] and x["tile"]==96 and x["seed"]==1234,"old native atlas/seed")
        require(len(x["ordinary_geometry"])==(1 if key=="5" else 2),"actual surfaces")
        for y in x["ordinary_geometry"]:
            require(y["indices"]>0 and y["vertices"]>0 and len(y["arrays_sha256"])==64 and len(y["lods_sha256"])==64,"native surface hashes")
    records={x["filename"]:x for x in m["records"]}
    require(len(records)==len(m["records"])==(30 if beauty else 120),"actual image count")
    require(set(records)=={x.name for x in root.glob("*.png")},"native image set")
    for name,r in records.items():
        require(sha(root/name)==r["sha256"],"actual PNG digest "+name)
        require(r["camera_fov"]==50,"fixed project FOV")
        require(abs(np.linalg.norm(np.array(r["target"])-np.array(r["camera_position"]))-r["distance_to_target"])<2e-5,"fixed camera target/distance")
    groups=[]
    if beauty:
        for view,d in BEAUTY:
            for light in ("noon","low_sun"):
                groups.append((view+"_"+light,[0,2,4,5] if view=="distant_hero14m" else [0,4,6],d,view,light,None))
    else:
        for k in (0,2,4,5):
            for i,d in enumerate(DISTS):
                for j,angle in enumerate(ANGLES):
                    groups.append((KINDS[k]+f"_d{i}_a{j}",[k],d,"isolated_distance_diagnostic","constant_no_shadow",angle))
    results=[];expected=set()
    for tag,kinds,d,view,light,angle in groups:
        names=[tag+"_"+mode+".png" for mode in MODES];expected.update(names)
        C,A,B=[records[n] for n in names]
        for record,mode in zip((C,A,B),MODES):
            require(record["mode"]==mode and record["view"]==view and record["lighting"]==light and record["distance_to_target"]==d,"mode/view/lighting")
            check_trees(record,mode,identities,kinds)
            if not beauty:
                require(record["angles_degrees"]==angle and record["species"]==KINDS[kinds[0]] and not record["sun_shadow_enabled"],"isolated angles/shadows")
                t=record["trees"][0]
                require(abs(t["camera_center_distance"]-d)<2e-5,"actual diagnostic distance")
                az,el=np.deg2rad(angle)
                direction=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)])
                require(np.allclose(t["camera_local_direction"],direction,atol=1e-5,rtol=0),"held-out actual local view angle")
                b=t["projected_aabb_pixels"]
                require(len(b)==2 and all(np.array(b[0])>=0) and all(np.array(b[1])<=[960,540]),"diagnostic bounds clipped")
            elif view=="distant_hero14m":
                require(record["extended_ground"] and all(abs(t["camera_center_distance"]-100)<2e-5 for t in record["trees"]),"14m-from-hero distant context fixed")
            else:
                require(not record["extended_ground"] and record["sun_shadow_enabled"],"ordinary harbor beauty setup")
        for f in COMMON:require(C[f]==A[f]==B[f],"unmatched camera/light/context "+f+" "+tag)
        for c,x,y in zip(C["trees"],A["trees"],B["trees"]):
            for f in TREE_COMMON:require(c[f]==x[f]==y[f],"unmatched native tree data "+f+" "+tag)
        bg,old,card=[image(root/n) for n in names]
        row={"group":tag,"mode_old_vs_ordinary":rgbdelta(card,old),"ordinary_vs_no_tree":rgbdelta(old,bg),"old_picture_vs_no_tree":rgbdelta(card,bg)}
        if beauty:
            # Ordinary view may be occluded by props/camera. Report all actual
            # observed pixels; don't falsely score a background-only frame.
            row["old_vs_ordinary_exact_pixels"]=bool(np.array_equal(old,card))
            row["ordinary_visible_difference_pixels"]=int((dcode(old,bg)>5).sum())
            row["near_control_expected_parity"]=(view!="distant_hero14m" and all(t["camera_center_distance"]<90 for t in A["trees"]))
            row["near_control_parity_observed"]=(row["mode_old_vs_ordinary"]["mean_rgb_codes"]<.2 and row["mode_old_vs_ordinary"]["fraction_maxchannel_gt5"]<.001)
        else:
            row["image_derived_mask_threshold_sensitivity"]=compare_mask(old,card,bg)
            row["near_control_expected_parity"]=d<90
            row["near_control_parity_observed"]=(row["mode_old_vs_ordinary"]["mean_rgb_codes"]<.2 and row["mode_old_vs_ordinary"]["fraction_maxchannel_gt5"]<.001)
        results.append(row)
    require(set(records)==expected,"unexpected captures")
    report={"scope":"actual linked original tree geometry/card screenshot integrity, descriptive image-derived masks; not exact geometric coverage, new quality or performance claim","engine":a.engine_sha,"pass":m["pass"],"passed_integrity":True,"groups":len(results),"images":len(records),"near_expected_parity_failures":[r["group"] for r in results if r["near_control_expected_parity"] and not r["near_control_parity_observed"]],"comparisons":results}
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print("FOREST_BASELINE_AUDIT",m["pass"],"groups",len(results),"image integrity OK, near parity failures",len(report["near_expected_parity_failures"]))
if __name__=="__main__":main()
