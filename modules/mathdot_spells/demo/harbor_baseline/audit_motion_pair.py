#!/usr/bin/env python3
"""Validate actual native raw frame pairs, then encode without frame synthesis."""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path
import shutil

import numpy as np
from PIL import Image

FRAME_COUNT=91
KEY_FRAMES={0,12,21,28,33,38,43,60,87,90}
TINTS={3:[1,.36,.08],8:[.55,.9,1],10:[1,.87,.54],0:[.55,.86,1]}
OLD_TINTS={3:[.3,.7,1],8:[.55,.9,1],10:[1,1,1],0:[.55,.86,1]}

def need(ok,msg):
    if not ok: raise ValueError(msg)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pixels(p):
    with Image.open(p) as im:
        need(im.format=="PNG" and im.size==(960,540),"non-native PNG "+str(p))
        return np.asarray(im.convert("RGB")).copy()
def delta(a,b):
    d=np.abs(a.astype(np.int16)-b.astype(np.int16))
    return dict(mean_rgb_codes=float(d.mean()),fraction_max_channel_gt5=float((d.max(2)>5).mean()))

def finite_tree(value):
    if isinstance(value,list):return all(finite_tree(v) for v in value)
    if isinstance(value,dict):return all(finite_tree(v) for v in value.values())
    if isinstance(value,(int,float)):return math.isfinite(value)
    return True

def verify(folder,variant,engine):
    m=json.loads((folder/"motion.json").read_text())
    need(m["variant"]==variant and m["native"] and m["engine"]["hash"]==engine and m["renderer"]=="forward_plus" and m["driver"]=="vulkan" and m["display"].lower()!="headless","wrong actual native engine/mode")
    need(m["fps"]==60 and m["dimensions"]==[960,540] and len(m["frames"])==FRAME_COUNT and m["quality"]==2 and m["glow_enabled"],"motion config")
    ordinary=folder/"ordinary.png"
    need(digest(ordinary)==m["ordinary_sha256"],"ordinary digest")
    base=pixels(ordinary)
    expected={"ordinary.png"}
    expected_tint=(OLD_TINTS if variant=="original" else TINTS)[m["kind"]]
    for i,f in enumerate(m["frames"]):
        name=f"frame_{i:04d}.png"
        expected.add(name)
        need(f["frame"]==i and f["filename"]==name and math.isclose(f["requested_time"],i/60,rel_tol=0,abs_tol=1e-7),"frame identity/time")
        path=folder/name
        need(digest(path)==f["sha256"],"actual frame hash "+name)
        pixels(path)
        d=f["state"]
        need(d["native_class"]=="MathdotSpellFX3D" and d["shadows"] is False,"actual light class/state")
        if i/60<1.46:
            need(d["native_active"] and abs(d["elapsed"]-i/60)<1e-6 and abs(d["light_radius"]-3.8)<1e-5 and np.allclose(d["light_color"],expected_tint,rtol=0,atol=1e-6),"actual manual time/tint")
            need(d["body_visible"]==(variant=="original") and d["authored_visible"]==(variant!="original"),"actual visual selection")
            need(d["overlay_visible"]==(variant=="original" and m["kind"]==0),"legacy overlay should be original shock only")
            # Independently derive phase progression from declared durations.
            t=i/60
            edges=(0,.35,.55,.71,1.46)
            expected_phase=next(j for j in range(4) if edges[j]<=t<edges[j+1])
            boundary=(abs(t-.35)<1e-8 or abs(t-.55)<1e-8)
            need(d["phase"]==expected_phase or (boundary and d["phase"]==expected_phase-1 and d["progress"]>.999999),"external native phase progression")
            ph=d["phase"]
            expected_progress=(t-edges[ph])/(edges[ph+1]-edges[ph])
            need(abs(d["progress"]-expected_progress)<1e-6,"external phase progress")
        else:
            need(not any(d[k] for k in ("native_active","light_visible","body_visible","overlay_visible","authored_visible")),"native stop incomplete")
        g=f["geometry"]
        need(finite_tree(g),"nonfinite actual geometry")
        need(g["legacy_body_visible"]==d["body_visible"] and g["legacy_overlay_visible"]==d["overlay_visible"],"actual visible legacy geometry")
        if variant=="original":
            need(g["batches"]==[] and g["crystals"]==[] and g["authored_world_bbox"]==[],"original contains new geometry")
        else:
            need([b["count"] for b in g["batches"]]==[28,16,6 if m["kind"]==3 else 2,2],"actual batch allocations")
            need(len(g["crystals"])==(11 if m["kind"]==8 else 0),"actual crystal count")
            for b in g["batches"]:
                need(0<=b["nonzero_visible_alpha"]<=b["count"] and b["node_visible"]==d["authored_visible"],"actual batch visible alpha/count")
                need([v["index"] for v in b["samples"]]==sorted({0,b["count"]//2,b["count"]-1}),"actual batch sample identities")
                for sample in b["samples"]:
                    need(len(sample["transform"])==4 and len(sample["custom_rgba"])==4 and 0<=sample["custom_rgba"][3]<=1,"actual sample data")
            for j,c in enumerate(g["crystals"]):
                need(c["index"]==j and len(c["transform"])==4 and c["visible"]==d["authored_visible"] and 0<=c["alpha"]<=1,"visible crystal state")
            if .10<=i/60<=1.20:
                need(g["batches"][0]["nonzero_visible_alpha"]>0 and g["batches"][1]["nonzero_visible_alpha"]>0,"active actual visual opacity")
                need(len(g["authored_world_bbox"])==2 and all(lo<=hi for lo,hi in zip(*g["authored_world_bbox"])),"active actual finite conservative bbox")
            if i/60>=1.46:
                need(g["authored_world_bbox"]==[] and all(b["nonzero_visible_alpha"]==0 for b in g["batches"]),"post-stop visible authored mesh data")
    need({x.name for x in folder.glob("*.png")}==expected,"unexpected PNG set")
    end=delta(base,pixels(folder/f"frame_{FRAME_COUNT-1:04d}.png"))
    need(end["mean_rgb_codes"]<.2 and end["fraction_max_channel_gt5"]<.001,"actual stopped frame differs from ordinary")
    if variant!="original":
        active_samples=[json.dumps(x["geometry"],sort_keys=True) for x in m["frames"][1:88]]
        need(len(set(active_samples))>80,"actual authored geometry failed to animate")
    return m,base,end

def main():
    p=argparse.ArgumentParser()
    p.add_argument("original",type=Path);p.add_argument("polish",type=Path)
    p.add_argument("--engine-sha",required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    m1,base1,end1=verify(a.original,"original",a.engine_sha)
    m2,base2,end2=verify(a.polish,"polish",a.engine_sha)
    for k in ("fps","label","kind","seed","quality","view","lighting","camera_position","camera_target","camera_fov","hero_position","spell_origin","glow_enabled"):
        need(m1[k]==m2[k],"matched ordinary metadata "+k)
    ord_diff=delta(base1,base2)
    need(ord_diff["mean_rgb_codes"]<.2 and ord_diff["fraction_max_channel_gt5"]<.001,"ordinary baseline changed")
    rows=[]
    for i,(f1,f2) in enumerate(zip(m1["frames"],m2["frames"])):
        for k in ("native_class","native_active","elapsed","phase","progress","alpha","scale","light_visible","light_energy","light_radius","light_position","shadows"):
            need(f1["state"][k]==f2["state"][k],"native timing/geometry/light changed "+str(i)+" "+k)
        before=pixels(a.original/f1["filename"]);after=pixels(a.polish/f2["filename"])
        rows.append(dict(frame=i,seconds=i/60,old_vs_polish=delta(before,after),old_vs_ordinary=delta(before,base1),polish_vs_ordinary=delta(after,base2)))
    # Encode only actual, audited input frame images, no interpolation.
    video=a.output/"original_left_polish_right.mp4"
    subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y",
                    "-framerate","60","-i",str(a.original/"frame_%04d.png"),
                    "-framerate","60","-i",str(a.polish/"frame_%04d.png"),
                    "-filter_complex","[0:v][1:v]hstack=inputs=2[v]","-map","[v]",
                    "-frames:v",str(FRAME_COUNT),"-c:v","libx264","-preset","fast","-crf","16","-pix_fmt","yuv420p","-movflags","+faststart",str(video)],check=True)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0","-show_entries","stream=width,height,avg_frame_rate,nb_read_frames","-of","json",str(video)],text=True))["streams"][0]
    need(probe["width"]==1920 and probe["height"]==540 and probe["avg_frame_rate"]=="60/1" and int(probe["nb_read_frames"])==FRAME_COUNT,"encoded frame count/dimensions/rate")
    for src,side in ((a.original,"original"),(a.polish,"polish")):
        d=a.output/side;d.mkdir()
        for name in ["motion.json","ordinary.png"]+[f"frame_{i:04d}.png" for i in sorted(KEY_FRAMES)]:
            shutil.copy2(src/name,d/name)
    summary={"scope":"software Vulkan actual viewport sequences, frames manually timed 60Hz, not measured real-time performance; encoded lossy side-by-side, no generated/interpolated frames","engine":a.engine_sha,"label":m1["label"],"view":m1["view"],"lighting":m1["lighting"],"original_left_polish_right":True,"frames_per_side":FRAME_COUNT,"ordinary_delta":ord_diff,"original_stop_delta":end1,"polish_stop_delta":end2,"video_sha256":digest(video),"video_probe":probe,"retained_exact_frames":sorted(KEY_FRAMES),"all_raw_frame_hashes":"both motion.json files; raw nonselected frames verified before bounded retention","comparisons":rows}
    (a.output/"motion-pair-audit.json").write_text(json.dumps(summary,indent=2)+"\n")
    print("SPELL_MOTION_PAIR",m1["label"],m1["view"],m1["lighting"],"actual 91 frames per side audit OK")
if __name__=="__main__":main()
