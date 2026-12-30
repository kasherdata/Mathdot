"""Adds up the 64 pictures of mode=truth, as light adds up on film. Needs numpy and pillow.

python reference.py folder out.png
"""
import pathlib, sys
import numpy as np
from PIL import Image

files = sorted(pathlib.Path(sys.argv[1]).glob("*.png"))
total = 0.0
for f in files:
    v = np.asarray(Image.open(f).convert("RGB")).astype(np.float64) / 255
    total = total + np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
v = total / len(files)
v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
Image.fromarray((v * 255).round().astype(np.uint8)).save(sys.argv[2])
