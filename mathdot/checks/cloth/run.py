#!/usr/bin/env python3
"""Times the cloth on a real computer and takes one picture of each case.

python run.py --engine path/to/godot [--drivers vulkan,d3d12] [--out results] [--seconds 5]
"""
import argparse, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
# Name, arguments.
ROWS = [
    ("1 bones only, 1 figure", ["mode=bones"]),
    ("2 cloth, 1 figure", ["mode=cloth"]),
    ("3 bones only, 6 figures", ["mode=bones", "people=6"]),
    ("4 cloth, 6 figures", ["mode=cloth", "people=6"]),
    ("5 cloth, running", ["mode=cloth", "move=run"]),
    ("6 cloth, from high above", ["mode=cloth", "people=6", "cam=game"]),
    ("7 cloth, 700 points each", ["mode=cloth", "people=6", "cam=game", "cloth_most_points=700"]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True)
    ap.add_argument("--drivers", default="vulkan,d3d12" if sys.platform == "win32" else "vulkan")
    ap.add_argument("--out", default=str(HERE / "work"))
    ap.add_argument("--seconds", default="5")
    ap.add_argument("--size", default="1920x1080")
    a = ap.parse_args()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    lines = ["| Driver | Case | CPU ms | GPU ms | Cloth, waited for, ms | Trouble |", "| --- | --- | --- | --- | --- | --- |"]
    for driver in a.drivers.split(","):
        for name, extra in ROWS:
            with tempfile.TemporaryDirectory() as tmp:
                project = pathlib.Path(tmp) / "project"
                shutil.copytree(HERE / "project", project)
                picture = out / f"{driver}-{name[0]}.png"
                cmd = [a.engine, "--path", str(project), "--rendering-driver", driver, "--fixed-fps", "60", "--resolution", a.size, "--", "frames=90", "seconds=" + a.seconds, "out=" + str(picture)] + extra
                log = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace").stdout
            ms = re.search(r"GPU ms per frame: ([0-9.]+), CPU ms: ([0-9.]+)", log)
            wait = re.search(r"waits for: ([0-9.]+)", log)
            trouble = [l for l in log.splitlines() if "ERROR" in l or "VUID" in l]
            if trouble:
                (out / f"{driver}-{name[0]}.log").write_text(log)
            lines.append(f"| {driver} | {name} | {ms.group(2) if ms else '-'} | {ms.group(1) if ms else '-'} | {wait.group(1) if wait else '-'} | {trouble[0][:90] if trouble else ''} |")
            print(lines[-1], flush=True)
    (out / "results.md").write_text("\n".join(lines) + "\n")


main()
