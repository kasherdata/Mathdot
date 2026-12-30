#!/usr/bin/env python3
"""Frame times of MathdotFire3D on a real graphics card. Needs only Python.

    python measure.py PATH_TO_ENGINE [vulkan d3d12] > results.md

Takes about three minutes for each driver. Close other programs that use the card.
"""

import re
import subprocess
import sys
from pathlib import Path

ROWS = [
    ("empty scene", "fx=none"),
    ("one small fire", "fx=brazier"),
    ("eight small fires (shared gas)", "fx=brazier many=8"),
    ("eight small fires, each with its own gas", "fx=brazier many=8 set=share_gas:0"),
    ("the same fire as flat cards", "fx=brazier look=cards"),
    ("burning ground", "fx=ground"),
    ("fire whirl", "fx=pillar"),
    ("fire whirl, camera 7 m away", "fx=pillar near=7"),
    ("flying fire", "fx=fireball"),
    ("explosion", "fx=explosion"),
    ("four explosions at once", "fx=explosion many=4"),
    ("explosion beside a wall, flowing through it", "fx=explosion block=wall"),
    ("the same, stopped by wall, pillar and people", "fx=explosion block=wall set=collision_mask:1"),
    ("ring stopped by walls made of triangles", "fx=ring block=wall shapes=mesh set=collision_mask:1"),
    ("campfire", "fx=campfire"),
    ("campfire with shimmering air", "fx=campfire set=heat_haze:1"),
    ("explosion as flat cards", "fx=explosion look=cards"),
    ("ring over the ground", "fx=ring"),
    ("smoke in the sun", "fx=smoke day=1"),
    ("smoke in the sun without its shadow", "fx=smoke day=1 set=smoke_shadow:0"),
]


def run(engine, driver, args):
    here = str(Path(__file__).resolve().parent)
    command = [engine, "--path", here, "--rendering-driver", driver, "--resolution", "1920x1080", "--disable-vsync", "--"]
    try:
        out = subprocess.run(command + args.split() + ["time=1"], capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return None, ["ERROR: no answer after 120 seconds"]
    text = out.stdout + out.stderr
    found = re.search(r"GPU ms ([\d.]+)", text)
    errors = [line for line in text.splitlines() if "ERROR" in line]
    return float(found.group(1)) if found else None, errors


def main():
    engine = sys.argv[1]
    drivers = sys.argv[2:] or ["vulkan", "d3d12"]
    subprocess.run([engine, "--headless", "--path", str(Path(__file__).resolve().parent), "--import"], capture_output=True, timeout=300)
    for driver in drivers:
        print(f"\n## {driver}, 1920x1080\n\n| Scene | GPU ms | over empty |\n| --- | --- | --- |")
        empty = None
        problems = []
        for name, args in ROWS:
            ms, errors = run(engine, driver, args)
            if empty is None:
                empty = ms or 0.0
            print(f"| {name} | {ms if ms is not None else 'no answer'} | {ms - empty:.2f} |" if ms is not None else f"| {name} | no answer | |", flush=True)
            problems += [f"- {name}: `{line.strip()}`" for line in errors[:3]]
        print("\n" + ("\n".join(problems) if problems else "No errors."), flush=True)


if __name__ == "__main__":
    main()
