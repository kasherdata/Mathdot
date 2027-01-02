#!/usr/bin/env python3
"""Audit actual rendered CPU-trace playback frames, encode without interpolation."""
import argparse, hashlib, json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
    if not ok: raise ValueError(msg)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("project",type=Path);p.add_argument("side",type=Path);p.add_argument("close",type=Path)
    p.add_argument("out",type=Path);p.add_argument("--engine-sha",required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    packed=a.project/"trace_f64.bin"
    meta=json.loads((a.project/"trace.json").read_text())
    need(sha(packed)==meta["packed_sha256"]=="0e37006cb20d173a93c6b091848c49799043a3f100c266b2e2c9ad3d29c44584","packed identity")
    rows=np.fromfile(packed,dtype="<f8").reshape(252,1218)
    hashes=[]
    for view,d in (("side",a.side),("close",a.close)):
        m=json.loads((d/"motion.json").read_text())
        need(m["scope"].startswith("CPU FEM recorded position playback") and m["camera_mode"]==view and m["engine"]["hash"]==a.engine_sha and m["engine"]["build"]=="official" and m["renderer"]=="forward_plus" and m["driver"]=="vulkan" and m["display"].lower()!="headless","native viewport identity")
        need(m["packed_sha256"]==meta["packed_sha256"] and m["frame_count"]==252 and m["fps"]==60 and m["dimensions"]==[960,540],"motion metadata")
        need(m["max_coordinate_upload_error_m"]<=1e-8 and m["max_cap_delta_m"]==0 and m["max_wrong_side_m"]<=1e-12,"geometry identity")
        need(len(m["frames"])==252,"frame count")
        expected=set()
        for i,f in enumerate(m["frames"]):
            name=f"frame_{i:04d}.png"; expected.add(name);path=d/name
            need(f["filename"]==name and f["source_step"]==i+1 and abs(f["time_s"]-rows[i,1])<1e-12 and abs(f["plate_bottom_m"]-rows[i,2])<1e-12,"frame source/time")
            need(sha(path)==f["sha256"],"PNG digest")
            with Image.open(path) as im: need(im.format=="PNG" and im.size==(960,540),"PNG identity")
        need({x.name for x in d.glob("*.png")}==expected,"PNG coverage")
        hashes.append(sha(d/"motion.json"))
    movie=a.out/"side_left_close_right_cpu_fem_playback.mp4"
    subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-framerate","60","-i",str(a.side/"frame_%04d.png"),"-framerate","60","-i",str(a.close/"frame_%04d.png"),"-filter_complex","[0:v][1:v]hstack=inputs=2[v]","-map","[v]","-frames:v","252","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(movie)],check=True)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0","-show_entries","stream=width,height,avg_frame_rate,nb_read_frames","-of","json",str(movie)],text=True))["streams"][0]
    need(probe["width"]==1920 and probe["height"]==540 and probe["avg_frame_rate"]=="60/1" and int(probe["nb_read_frames"])==252,"film timing")
    report=dict(scope="actual official stock Godot 4.8 viewport CPU FEM playback not Mathdot-native physics or real-time performance; no interpolated frames",source_trace_sha256=meta["packed_sha256"],engine=a.engine_sha,manifest_sha256=hashes,video_sha256=sha(movie),probe=probe)
    (a.out/"film-audit.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
