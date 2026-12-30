#!/usr/bin/env python3
"""Times the skin on a real graphics card and takes one picture of each case.

python run.py --engine path/to/godot [--drivers vulkan,d3d12] [--out results] [--seconds 6]
"""
import argparse, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
# Name, mode, arguments.
ROWS = [
    ("1 hard surface, face", "none", []),
    ("2 Godot's skin, face", "godot", []),
    ("3 new skin, face", "new", []),
    ("4 Godot's skin, talking distance", "godot", ["cam=talk"]),
    ("5 new skin, talking distance", "new", ["cam=talk"]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True)
    ap.add_argument("--drivers", default="vulkan,d3d12" if sys.platform == "win32" else "vulkan")
    ap.add_argument("--out", default=str(HERE / "work"))
    ap.add_argument("--seconds", default="6")
    ap.add_argument("--size", default="1920x1080")
    a = ap.parse_args()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    lines = ["| Driver | Case | GPU ms | Trouble |", "| --- | --- | --- | --- |"]
    cache = tempfile.TemporaryDirectory()
    for driver in a.drivers.split(","):
        for name, mode, extra in ROWS:
            with tempfile.TemporaryDirectory() as tmp:
                project = pathlib.Path(tmp) / "project"
                shutil.copytree(HERE / "project", project)
                if mode == "new":
                    with open(project / "project.godot", "a") as f:
                        f.write("mathdot/skin/real_size=true\n")
                picture = out / f"{driver}-{name[0]}.png"
                cmd = [a.engine, "--path", str(project), "--rendering-driver", driver, "--resolution", a.size, "--", "mode=" + mode, "frames=60", "seconds=" + a.seconds, "cache=" + cache.name, "out=" + str(picture)] + extra
                log = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace").stdout
            ms = re.search(r"GPU ms per frame: ([0-9.]+)", log)
            trouble = [l for l in log.splitlines() if "ERROR" in l or "VUID" in l]
            if trouble:
                (out / f"{driver}-{name[0]}.log").write_text(log)
            lines.append(f"| {driver} | {name} | {ms.group(1) if ms else '-'} | {trouble[0][:90] if trouble else ''} |")
            print(lines[-1], flush=True)
    (out / "results.md").write_text("\n".join(lines) + "\n")


main()
