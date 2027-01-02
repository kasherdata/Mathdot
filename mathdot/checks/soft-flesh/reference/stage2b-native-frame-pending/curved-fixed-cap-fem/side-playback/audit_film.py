#!/usr/bin/env python3
"""Audit each actual stock Godot viewport frame; compare matched 252 and full weak trace."""
import argparse, hashlib, json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
STOCK="6b1d9928daae3867beddb1110a99468b4b09cf34"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def main():
    p=argparse.ArgumentParser()
    for k in ("project","renders","out"):p.add_argument(k,type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);meta=json.loads((a.project/"trace.json").read_text());ms={};rows={}
    for key,count in (("strong",252),("weak",960)):
        case=meta["cases"][key];src=a.project/(key+".bin")
        need(sha(src)==case["packed_sha256"],"packed SHA");rows[key]=np.fromfile(src,dtype="<f8").reshape(count,1218)
        folder=a.renders/key; m=json.loads((folder/"motion.json").read_text());ms[key]=m
        need(m["scope"].startswith("official stock Godot 4.8 actual CPU FEM mirrored replay") and m["engine"]["hash"]==STOCK and m["engine"]["build"]=="official" and m["case"]==key and m["packed_sha256"]==case["packed_sha256"] and m["renderer"]=="forward_plus" and m["driver"]=="vulkan" and m["display"].lower()!="headless","source/engine/display")
        need(m["fps"]==60 and m["frame_count"]==count and m["dimensions"]==[960,540] and len(m["frames"])==count and abs(m["anchor"]-case["anchor"])<1e-12 and abs(m["slip_per_axis_m"]-case["cap_slip_per_axis_m"])<1e-12,"capture identity")
        need(m["max_upload_error_m"]<=1e-8 and m["max_mirror_normal_readback_error"]<2e-4 and m["max_cap_plane_m"]==0 and m["max_wrong_side_m"]<=1e-12,"geometry identity")
        names=set()
        for i,f in enumerate(m["frames"]):
            name=f"frame_{i:04d}.png";names.add(name);path=folder/name
            need(f["filename"]==name and f["source_step"]==i+1 and abs(f["time_s"]-rows[key][i,1])<1e-12 and abs(f["plate_side_m"]-rows[key][i,2])<1e-12 and sha(path)==f["sha256"],"source frame/plate/PNG SHA")
            with Image.open(path) as im: need(im.format=="PNG" and im.size==(960,540),"PNG shape")
        need({x.name for x in folder.glob("*.png")}==names,"PNG set")
    need(np.array_equal(rows["strong"][:,:3],rows["weak"][:252,:3]),"matched source plate/time")
    for k in ("camera_position","camera_size","camera_target"):need(ms["strong"][k]==ms["weak"][k],"camera mismatch")
    reports={}
    for tag,count,width,inputs,stack in (
        ("matched_strong_left_weak_right",252,1920,["strong","weak"],True),
        ("weak_full_16s",960,960,["weak"],False)):
        video=a.out/(tag+".mp4")
        cmd=["ffmpeg","-nostdin","-hide_banner","-loglevel","error"]
        for key in inputs:cmd+=["-framerate","60","-i",str(a.renders/key/"frame_%04d.png")]
        if stack:cmd+=["-filter_complex","[0:v][1:v]hstack=inputs=2[v]","-map","[v]"]
        cmd+=["-frames:v",str(count),"-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(video)]
        subprocess.run(cmd,check=True)
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0","-show_entries","stream=width,height,avg_frame_rate,nb_read_frames","-of","json",str(video)],text=True))["streams"][0]
        need(probe["width"]==width and probe["height"]==540 and probe["avg_frame_rate"]=="60/1" and int(probe["nb_read_frames"])==count,"film count/rate")
        reports[tag]={"probe":probe,"sha256":sha(video)}
    (a.out/"film-audit.json").write_text(json.dumps(dict(scope="actual official stock viewport CPU FEM mirrored replay only; neither engine physics nor measured speed, no interpolation",source_manifest_sha256={k:sha(a.renders/k/"motion.json") for k in ms},films=reports),indent=2)+"\n")
if __name__=="__main__":main()
