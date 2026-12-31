#!/usr/bin/env python3
"""Times the ways of smoothing on a real graphics card and takes one picture of each.

python run.py --engine path/to/godot [--drivers d3d12,vulkan] [--out results] [--seconds 6]
"""
import argparse, os, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
NEW = ["aa=taa", "set:rendering/mathdot/clean_edges/enabled=true"]
SIZES = {"1080p": "1920x1080", "1440p": "2560x1440"}
# Name, size, arguments.
ROWS = [
    ("1-none", "1080p", ["cam=above", "aa=none"]),
    ("2-taa", "1080p", ["cam=above", "aa=taa"]),
    ("3-new", "1080p", ["cam=above"] + NEW),
    ("4-new-no-sharpening", "1080p", ["cam=above", "set:rendering/mathdot/clean_edges/sharpness=0.0"] + NEW),
    ("5-fsr2", "1080p", ["cam=above", "aa=fsr2"]),
    ("6-fsr2-moving-dots", "1080p", ["cam=above", "aa=fsr2", NEW[1]]),
    ("7-none", "1440p", ["cam=above", "aa=none"]),
    ("8-taa", "1440p", ["cam=above", "aa=taa"]),
    ("9-new", "1440p", ["cam=above"] + NEW),
    ("10-talk-taa", "1080p", ["cam=talk", "aa=taa"]),
    ("11-talk-new", "1080p", ["cam=talk"] + NEW),
    ("12-talk-fsr2", "1080p", ["cam=talk", "aa=fsr2"]),
    ("13-talk-fsr2-moving-dots", "1080p", ["cam=talk", "aa=fsr2", NEW[1]]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True)
    ap.add_argument("--drivers", default="d3d12,vulkan" if sys.platform == "win32" else "vulkan")
    ap.add_argument("--out", default=str(HERE / "work"))
    ap.add_argument("--seconds", default="6")
    a = ap.parse_args()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    lines = ["| Driver | Case | Size | GPU ms | Trouble |", "| --- | --- | --- | --- | --- |"]
    for driver in a.drivers.split(","):
        for name, size, extra in ROWS:
            with tempfile.TemporaryDirectory() as tmp:
                project = pathlib.Path(tmp) / "project"
                shutil.copytree(HERE / "project", project)
                shutil.copy(HERE.parent / "hair" / "project" / "main.gd", project / "hair.gd")
                cmd = [a.engine, "--fixed-fps", "60", "--path", str(project), "--rendering-driver", driver, "--audio-driver", "Dummy", "--", "size=" + SIZES[size],
                       "warm=40", "frames=0", "seconds=" + a.seconds, "cache=" + str(out), "shot=" + str(out / f"{driver}-{name}.png")] + extra
                log = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env=dict(os.environ)).stdout
            ms = re.search(r"GPU ms per frame: ([0-9.]+)", log)
            trouble = [l for l in log.splitlines() if "ERROR" in l or "VUID" in l]
            if trouble:
                (out / f"{driver}-{name}.log").write_text(log)
            lines.append(f"| {driver} | {name} | {size} | {ms.group(1) if ms else '-'} | {trouble[0][:90] if trouble else ''} |")
            print(lines[-1], flush=True)
            (out / "results.md").write_text("\n".join(lines) + "\n")


main()
