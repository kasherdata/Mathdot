#!/usr/bin/env python3
"""Times sorted layers on a real graphics card and takes one picture of each case.

python run.py --engine path/to/godot [--drivers vulkan,d3d12] [--out results]
About 10 seconds for each of 12 rows and driver. On Linux without a screen, start it with xvfb-run.
"""
import argparse, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ON = "mathdot/sorted_layers/enabled=true\n"
STILL = ON + "mathdot/sorted_layers/own_motion=false\n"
# Name, extra project settings, scene, arguments.
ROWS = [
    ("1 smoke and glass, off", "", "room", "part=smoke aa=taa move=1"),
    ("2 smoke and glass, on", ON, "room", "part=smoke aa=taa move=1"),
    ("3 fire and glass, off", "", "room", "part=fire aa=taa move=1"),
    ("4 fire and glass, on", ON, "room", "part=fire aa=taa move=1"),
    ("5 hair and spells, off", "", "room", "part=hair aa=taa move=1"),
    ("6 hair and spells, on", ON, "room", "part=hair aa=taa move=1"),
    ("7 hair and spells, on, own_motion off", STILL, "room", "part=hair aa=taa move=1"),
    ("8 all from above, off", "", "room", "part=all cam=above aa=taa move=1"),
    ("9 all from above, on", ON, "room", "part=all cam=above aa=taa move=1"),
    ("A all from above, on, FSR 2", ON, "room", "part=all cam=above aa=fsr2 move=1"),
    ("B many flat layers, off", "", "main", "aa=taa move=1"),
    ("C many flat layers, on", ON, "main", "aa=taa move=1"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True)
    ap.add_argument("--drivers", default="vulkan,d3d12" if sys.platform == "win32" else "vulkan")
    ap.add_argument("--out", default=str(HERE / "work"))
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--rows", default="", help="for example 12, for the first two")
    a = ap.parse_args()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    lines = ["| Driver | Case | GPU ms | Trouble |", "| --- | --- | --- | --- |"]
    for driver in a.drivers.split(","):
        for name, settings, scene, extra in ROWS:
            if a.rows and name[0] not in a.rows:
                continue
            with tempfile.TemporaryDirectory() as tmp:
                project = pathlib.Path(tmp) / "project"
                shutil.copytree(HERE / "project", project)
                with open(project / "project.godot", "a") as f:
                    f.write(settings)
                start = [a.engine, "--path", str(project), f"res://{scene}.tscn", "--rendering-driver", driver, "--resolution", a.size, "--disable-vsync", "--audio-driver", "Dummy"]
                picture = out / f"{driver}-{name[0]}.png"
                log = ""
                for more in (["--"] + extra.split() + ["time=1", "frames=300", f"out={picture}"], ["--fixed-fps", "60", "--"] + extra.split() + ["frames=90", f"out={picture}"]):
                    log += subprocess.run(start + more, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace").stdout
            ms = re.search(r"^ms ([0-9.]+)", log, re.M)
            trouble = [x for x in log.splitlines() if "ERROR" in x or "VUID" in x]
            if trouble:
                (out / f"{driver}-{name[0]}.log").write_text(log)
            lines.append(f"| {driver} | {name} | {float(ms.group(1)):.2f} | {trouble[0][:90] if trouble else ''} |" if ms else f"| {driver} | {name} | - | {trouble[0][:90] if trouble else ''} |")
            print(lines[-1], flush=True)
            (out / "results.md").write_text("\n".join(lines) + "\n")


main()
