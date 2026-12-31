#!/usr/bin/env python3
"""Checks that bright things far in front of a wall don't color it.

  python run.py path/to/engine          the driver of this computer
  python run.py path/to/engine d3d12    another driver
Needs pillow and numpy. Pictures go to out/.
"""
import os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SWITCH = "mathdot/separate_ssil_distances"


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
off, on, none = picture("lamps_off", False, "case=lamps"), picture("lamps_on", True, "case=lamps"), picture("lamps_none", False, "case=lamps", "poles=0")
wall = off[..., 0] <= 200
for i in range(1, 12):
    wall &= (np.roll(off[..., 0], i, 1) <= 200) & (np.roll(off[..., 0], -i, 1) <= 200)
wall[330:] = False  # The floor near the poles gets real light from them.
for name, image in (("off", off), ("on", on)):
    wrong = np.abs(image - none).max(axis=2)[wall]
    print("switch %s: false light on the far wall %.2f of 255 on average, %.0f at most" % (name, wrong.mean(), wrong.max()))
for case in ("close", "plain"):
    print("%s, where the light is real: the switch changes at most %.0f of 255" % (case, np.abs(picture(case + "_off", False, "case=" + case) - picture(case + "_on", True, "case=" + case)).max()))
for on in (False, True):
    picture("cellar_" + ("on" if on else "off"), on, "case=cellar")
