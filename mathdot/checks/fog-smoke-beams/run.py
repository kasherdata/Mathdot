#!/usr/bin/env python3
"""Times light in fog and smoke on a real graphics card and takes one picture of each case.

python run.py --engine path/to/godot [--drivers vulkan,d3d12] [--out results]
About 10 seconds for each of 11 rows and driver.
"""
import argparse, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ON = "mathdot/smoke_light/enabled=true\n"
LAMPS = "mathdot/lamp_shadows/enabled=true\n"
# Name, extra project settings, arguments.
ROWS = [
    ("1 thick fog, off", "", "air=fog+cloud cam=side"),
    ("2 thick fog, on", ON, "air=fog+cloud cam=side"),
    ("3 thick fog, on, fog_steps 0", ON + "mathdot/smoke_light/fog_steps=0\n", "air=fog+cloud cam=side"),
    ("4 smoke, off", "", "air=gas cam=side"),
    ("5 smoke, on", ON, "air=gas cam=side"),
    ("6 smoke and fog from above, off", "", "air=fog+gas cam=above"),
    ("7 smoke and fog from above, on", ON, "air=fog+gas cam=above"),
    ("8 spell, lamp shadows, off", LAMPS, "air=fog+gas cam=side spell=1 lamp=plain"),
    ("9 spell, lamp shadows, on", LAMPS + ON, "air=fog+gas cam=side spell=1 lamp=plain"),
    ("A flat smoke, off", "", "air=cards cam=side"),
    ("B flat smoke with shadows, on", ON, "air=cards cam=side cast=1"),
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
        for name, settings, extra in ROWS:
            if a.rows and name[0] not in a.rows:
                continue
            with tempfile.TemporaryDirectory() as tmp:
                project = pathlib.Path(tmp) / "project"
                shutil.copytree(HERE / "project", project)
                with open(project / "project.godot", "a") as f:
                    f.write(settings)
                start = [a.engine, "--path", str(project), "--rendering-driver", driver, "--resolution", a.size]
                log = ""
                for more in (["--"] + extra.split() + ["time=1"], ["--fixed-fps", "60", "--"] + extra.split() + ["frames=60", "out=" + str(out / f"{driver}-{name[0]}.png")]):
                    log += subprocess.run(start + more, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace").stdout
            ms = re.search(r"GPU ms ([0-9.]+)", log)
            trouble = [x for x in log.splitlines() if "ERROR" in x or "VUID" in x]
            if trouble:
                (out / f"{driver}-{name[0]}.log").write_text(log)
            lines.append(f"| {driver} | {name} | {ms.group(1) if ms else '-'} | {trouble[0][:90] if trouble else ''} |")
            print(lines[-1], flush=True)
            (out / "results.md").write_text("\n".join(lines) + "\n")


main()
