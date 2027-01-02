#!/usr/bin/env python3
"""Encode exact actual official Godot viewport comparison, no interpolation."""
from pathlib import Path
import argparse, hashlib, json, subprocess
import numpy as np
from PIL import Image
CASES=("nh_lean","linear_lean","nh_inverted","linear_inverted")
STOCK="6b1d9928daae3867beddb1110a99468b4b09cf34"
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
    if not ok: raise ValueError(msg)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("project",type=Path);p.add_argument("renders",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    meta=json.loads((a.project/"trace.json").read_text()); manifests={}
    for key in CASES:
        src=a.project/(key+".bin");case=meta["cases"][key]
        need(sha(src)==case["packed_sha256"],"pinned packed SHA")
        rows=np.fromfile(src,dtype="<f8").reshape(120,1217)
        folder=a.renders/key; m=json.loads((folder/"motion.json").read_text());manifests[key]=m
        need(m["scope"].startswith("official stock Godot 4.8 actual CPU FEM") and m["case"]==key and m["engine"]["hash"]==STOCK and m["engine"]["build"]=="official","exact source/engine/case")
        actual_case=m["case_metadata"]
        for field in ("model","load","packed_sha256","source_to_world_rows","mount_normal_world"):
            need(actual_case[field]==case[field],"case metadata "+field)
        for field in ("gravity_local_m_s2","max_f32_coordinate_error_m","source_max_displacement_m","source_max_volume_error"):
            need(np.allclose(actual_case[field],case[field],rtol=1e-10,atol=1e-14),"case numeric metadata "+field)
        need(m["renderer"]=="forward_plus" and m["driver"]=="vulkan" and m["display"].lower()!="headless","actual displayed renderer")
        need(m["fps"]==60 and m["frame_count"]==120 and m["dimensions"]==[960,540] and len(m["frames"])==120 and m["max_upload_error_m"]<=1e-8 and m["max_cap_delta_m"]==0 and m["min_local_z_m"]>=0,"frame/mesh checks")
        expected=set()
        for i,f in enumerate(m["frames"]):
            name=f"frame_{i:04d}.png";expected.add(name);path=folder/name
            need(f["filename"]==name and f["source_step"]==i+1 and abs(f["time_s"]-rows[i,1])<1e-12 and sha(path)==f["sha256"],"frame source/time/PNG SHA")
            with Image.open(path) as im: need(im.format=="PNG" and im.size==(960,540),"PNG shape")
        need({x.name for x in folder.glob("*.png")}==expected,"PNG set")
    first=manifests[CASES[0]]
    for m in manifests.values():
        for k in ("camera_position","camera_size","camera_target"):need(m[k]==first[k],"camera changed")
    reports={}
    for load in ("lean","inverted"):
        left=a.renders/("nh_"+load);right=a.renders/("linear_"+load)
        video=a.out/(load+"_nonlinear_left_linear_right.mp4")
        subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-framerate","60","-i",str(left/"frame_%04d.png"),"-framerate","60","-i",str(right/"frame_%04d.png"),"-filter_complex","[0:v][1:v]hstack=inputs=2[v]","-map","[v]","-frames:v","120","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",str(video)],check=True)
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0","-show_entries","stream=width,height,avg_frame_rate,nb_read_frames","-of","json",str(video)],text=True))["streams"][0]
        need(probe["width"]==1920 and probe["height"]==540 and probe["avg_frame_rate"]=="60/1" and int(probe["nb_read_frames"])==120,"film frame count/rate/size")
        reports[load]={"sha256":sha(video),"probe":probe}
    (a.out/"film-audit.json").write_text(json.dumps(dict(scope="official Godot actual displayed CPU FEM playback; no native Mathdot solver, interpolation or real-time FPS",manifests_sha256={k:sha(a.renders/k/"motion.json") for k in CASES},films=reports),indent=2)+"\n")
if __name__=="__main__":main()
