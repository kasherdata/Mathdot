#!/usr/bin/env python3
"""Compares reflections of an area light with an exact reference.

  python run.py path/to/engine          the driver of this computer
  python run.py path/to/engine d3d12    another driver
Needs pillow and numpy. Pictures go to out/.
"""
import os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SWITCH = "mathdot/correct_area_light_angles"
SAME_LAMP = "energy=%f" % (1.5 / np.pi)  # Godot's lamp gives 2 pi times its energy, the reference 3.


def picture(name, on, *extra):
    path = os.path.join(OUT, name + ".png")
    override = os.path.join(HERE, "override.cfg")
    with open(override, "w") as f:
        f.write("[rendering]\n\n" + (SWITCH + "=true\n" if on else ""))
    try:
        done = subprocess.run([sys.argv[1], "--path", HERE, "--audio-driver", "Dummy"] + (["--rendering-driver", sys.argv[2]] if len(sys.argv) > 2 else []) + ["--", "out=" + path] + list(extra), capture_output=True, text=True, timeout=600)
    finally:
        os.remove(override)
    if "ERROR" in done.stdout + done.stderr:
        print((done.stdout + done.stderr)[-2000:])
    return np.asarray(Image.open(path).convert("RGB")).astype(float)


os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, ".gdignore"), "w").close()
linear = lambda c: np.where(c / 255 <= 0.04045, c / 255 / 12.92, ((c / 255 + 0.055) / 1.055) ** 2.4)[300:, :, 0]
off, on, truth = linear(picture("strips_off", False, SAME_LAMP)), linear(picture("strips_on", True, SAME_LAMP)), linear(picture("strips_truth", False, "mode=truth", "frames=2"))
seen = (truth > 0.01) & (truth < 0.95) & (off < 0.95) & (on < 0.95)
for name, image in (("off", off), ("on", on)):
    print("switch %s: %.0f %% away from the reference on average" % (name, 100 * np.abs(image - truth)[seen].sum() / truth[seen].sum()))
    print("    brightness against the reference: %.2f near the lamp, %.2f far from it" % tuple(image[rows][seen[rows]].sum() / truth[rows][seen[rows]].sum() for rows in (slice(0, 30), slice(120, None))))
for on in (False, True):
    picture("hall_" + ("on" if on else "off"), on, "case=hall", "energy=2")
