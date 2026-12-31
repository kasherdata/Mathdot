#!/usr/bin/env python3
"""Times the lamp shadows on a real graphics card and takes one picture of each case.

python run.py --engine path/to/godot [--drivers vulkan,d3d12] [--out results] [--seconds 6]
"""
import argparse, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ON = "mathdot/lamp_shadows/enabled=true\n"
# Name, mode, extra project settings, arguments.
ROWS = [
    ("1 no shadows, 11 lamps", "none", "", []),
    ("2 new, 11 lamps", "new", ON, []),
    ("3 shadow maps, 11 lamps", "maps", "", []),
    ("4 no shadows, 20 lamps", "none", "", ["all=1"]),
    ("5 new, 20 lamps", "new", ON, ["all=1"]),
    ("6 shadow maps, 20 lamps", "maps", "", ["all=1"]),
    ("7 new, two rays, 20 lamps", "new", ON + "mathdot/lamp_shadows/rays_per_pixel=1\n", ["all=1"]),
    ("8 new, 48 steps, 20 lamps", "new", ON + "mathdot/lamp_shadows/steps=48\n", ["all=1"]),
    ("9 new without small maps, 20 lamps", "new", ON + "mathdot/lamp_shadows/small_maps_per_frame=0\n", ["all=1"]),
    ("0 new, fog, 11 lamps", "new", ON, ["cam=eye", "fog=0.08"]),
    ("A new, half size only, 20 lamps", "new", ON + "mathdot/lamp_shadows/full_maps=0\n", ["all=1"]),
    ("B new, full maps only, 20 lamps", "new", ON + "mathdot/lamp_shadows/full_maps=32\n", ["all=1"]),
    ("C full size, no full maps, 20 lamps", "new", ON + "mathdot/lamp_shadows/full_maps=0\nmathdot/lamp_shadows/half_size=false\n", ["all=1"]),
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
    for driver in a.drivers.split(","):
        for name, mode, settings, extra in ROWS:
            with tempfile.TemporaryDirectory() as tmp:
                project = pathlib.Path(tmp) / "project"
                shutil.copytree(HERE / "project", project)
                with open(project / "project.godot", "a") as f:
                    f.write(settings)
                picture = out / f"{driver}-{name[0]}.png"
                cmd = [a.engine, "--path", str(project), "--rendering-driver", driver, "--resolution", a.size, "--", "mode=" + mode, "frames=60", "seconds=" + a.seconds, "out=" + str(picture)] + extra
                log = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace").stdout
            ms = re.search(r"GPU ms per frame: ([0-9.]+)", log)
            trouble = [l for l in log.splitlines() if "ERROR" in l or "VUID" in l]
            if trouble:
                (out / f"{driver}-{name[0]}.log").write_text(log)
            lines.append(f"| {driver} | {name} | {ms.group(1) if ms else '-'} | {trouble[0][:90] if trouble else ''} |")
            print(lines[-1], flush=True)
    (out / "results.md").write_text("\n".join(lines) + "\n")


main()
