#!/usr/bin/env python3
"""Reproducible CPU quality benchmark (optional real game albedo inputs)."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

import fit_texture as ft

ROOT = Path(__file__).resolve().parent

def read_rgba(raw, h, w):
    levels = []
    offset = 0
    while True:
        length = h*w*4
        rgba = np.frombuffer(raw[offset:offset+length], dtype=np.uint8).reshape(h,w,4)
        levels.append(ft.srgb_to_linear(rgba[...,:3] / 255.0))
        offset += length
        if h == 1 and w == 1:
            assert offset == len(raw)
            break
        h,w = max(1,h//2),max(1,w//2)
    return levels


def read_bilinear(tex, px, py, master_w, master_h, boundary):
    """Independent direct 4-texel bilinear evaluation at arbitrary master coordinates."""
    h,w = tex.shape[:2]
    x,y = px*w/master_w-.5, py*h/master_h-.5
    ix,iy = np.floor(x).astype(int),np.floor(y).astype(int)
    a,b = (x-ix)[...,None], (y-iy)[...,None]
    def get(dx,dy):
        xx,yy = ix+dx,iy+dy
        if boundary == "wrap":
            xx,yy = xx%w,yy%h
        else:
            xx,yy = np.clip(xx,0,w-1),np.clip(yy,0,h-1)
        return tex[yy,xx]
    return (1-a)*(1-b)*get(0,0) + a*(1-b)*get(1,0) + (1-a)*b*get(0,1) + a*b*get(1,1)


def true_pixel(master, x, y, footprint, boundary):
    h,w = master.shape[:2]
    # Rotated square footprint; independent quadrature of the master bilinear function.
    # Sample at least two points per master texel plus a minimum of four per axis.
    n = max(4, int(np.ceil(footprint*2)))
    u = ((np.arange(n)+.5)/n-.5)*footprint
    c,s = np.cos(.31), np.sin(.31)
    total = np.zeros((len(x),3))
    for i in u:
        for j in u:
            total += read_bilinear(master, x+c*i-s*j,y+s*i+c*j,w,h,boundary)
    return total/n**2


def sampled_metrics(master, pairs, scale, boundary):
    h,w = master.shape[:2]
    rng = np.random.default_rng(135)
    x,y = rng.uniform(0,w,256),rng.uniform(0,h,256)
    result = {}
    # Magnification: display at master pixel centers. Minification: arbitrary rotated screen footprints
    # and trilinear filtering using the ideal fractional mip LOD.
    xx,yy = np.meshgrid(np.arange(w)+.5,np.arange(h)+.5)
    for label,(baseline,fitted) in pairs.items():
        value = []
        for levels in (baseline,fitted):
            predicted = read_bilinear(levels[0],xx,yy,w,h,boundary)
            value.append(np.mean((ft.linear_to_srgb(predicted)-ft.linear_to_srgb(master))**2))
        result[label] = {"magnification_gain_db": ft.psnr_gain(*value), "minification_gain_db": {}}
    for lod in (.5,1,2,3):
        truth = ft.linear_to_srgb(true_pixel(master,x,y,scale*2**lod,boundary))
        i = int(lod)
        a = lod-i
        for label,(baseline,fitted) in pairs.items():
            value = []
            for levels in (baseline,fitted):
                pred = (1-a)*read_bilinear(levels[i],x,y,w,h,boundary) + a*read_bilinear(levels[i+1],x,y,w,h,boundary)
                value.append(np.mean((ft.linear_to_srgb(pred)-truth)**2))
            result[label]["minification_gain_db"][str(lod)] = ft.psnr_gain(*value)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("masters", type=Path, nargs="+")
    p.add_argument("--out-dir", required=True, type=Path)
    p.add_argument("--godot", default="godot")
    p.add_argument("--downscale", default=4, type=int)
    p.add_argument("--boundary", default="wrap", choices=("wrap","clamp"))
    p.add_argument("--skip-bc7", action="store_true")
    args = p.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for n,src in enumerate(args.masters):
        stem = f"{n}-{src.stem}"
        fit,box = [args.out_dir / f"{stem}_{s}.dds" for s in ("fit","box")]
        t0 = time.perf_counter()
        r = subprocess.run([sys.executable,str(ROOT/"fit_texture.py"),str(src),str(fit),
            "--downscale",str(args.downscale),"--boundary",args.boundary,"--baseline-out",str(box)],
            check=True,capture_output=True,text=True)
        wall_seconds = time.perf_counter()-t0
        report = json.loads(r.stdout)
        master_bytes = ft.load_master(src)
        mh,mw = master_bytes.shape[:2]
        h,w = mh//args.downscale,mw//args.downscale
        if min(h,w) < 16:
            raise ValueError("Benchmark requires top-level dimensions at least 16x16 for its tested LODs")
        pairs = {"rgba8": tuple(read_rgba(p.read_bytes()[128:],h,w) for p in (box,fit))}
        if not args.skip_bc7:
            decoded = []
            for path in (box,fit):
                raw = path.with_suffix(".bin")
                subprocess.run([args.godot,"--headless","--path",str(ROOT),"--script",
                    str(ROOT/"verify_bc7.gd"),"--",str(path.resolve()),str(raw.resolve())], check=True,
                    stdout=sys.stderr)
                decoded.append(read_rgba(raw.read_bytes(),h,w))
            pairs["native_bc7"] = tuple(decoded)
        result = sampled_metrics(ft.srgb_to_linear(master_bytes/255.0),pairs,args.downscale,args.boundary)
        print(json.dumps({"texture":src.name,"bake_and_write_seconds":wall_seconds,
            "level_choices":[row["selected"] for row in report["levels"]], **result},allow_nan=False),flush=True)


if __name__ == "__main__":
    main()
