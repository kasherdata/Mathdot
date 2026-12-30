#!/usr/bin/env python3
"""Times the hair on a real graphics card and takes one picture of each case.

python run.py --engine path/to/godot [--drivers vulkan,d3d12] [--out results] [--seconds 6]
"""
import argparse, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
# Name, mode, arguments.
ROWS = [
    ("1 Godot's highlight, near", "godot", []),
    ("2 usual hair shader, near", "kajiya", []),
    ("3 Mathdot's hair, near", "new", []),
    ("4 Mathdot's hair, light behind", "new", ["light=back"]),
    ("5 Godot's highlight, talking", "godot", ["cam=talk"]),
    ("6 usual hair shader, talking", "kajiya", ["cam=talk"]),
    ("7 Mathdot's hair, talking", "new", ["cam=talk"]),
    ("8 Mathdot's hair, StandardMaterial3D", "material", []),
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
        for name, mode, extra in ROWS:
            with tempfile.TemporaryDirectory() as tmp:
                project = pathlib.Path(tmp) / "project"
                shutil.copytree(HERE / "project", project)
                picture = out / f"{driver}-{name[0]}.png"
                cmd = [a.engine, "--path", str(project), "--rendering-driver", driver, "--resolution", a.size, "--", "mode=" + mode, "frames=60", "seconds=" + a.seconds, "out=" + str(picture), "cache=" + out.as_posix()] + extra
                log = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace").stdout
            ms = re.search(r"GPU ms per frame: ([0-9.]+)", log)
            trouble = [l for l in log.splitlines() if "ERROR" in l or "VUID" in l]
            if trouble:
                (out / f"{driver}-{name[0]}.log").write_text(log)
            lines.append(f"| {driver} | {name} | {ms.group(1) if ms else '-'} | {trouble[0][:90] if trouble else ''} |")
            print(lines[-1], flush=True)
    (out / "results.md").write_text("\n".join(lines) + "\n")


main()
