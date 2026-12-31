"""compare.py <rays.png> <truth.png> [sheet.png]: the mirror floor against the picture from below, turned over. Needs numpy and Pillow."""
import sys
import numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
b = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(int)[::-1]
plain = np.asarray(Image.open(sys.argv[4]).convert("RGB")).astype(int) if len(sys.argv) > 4 else None
floor = np.abs(a - plain).max(2) > 0 if plain is not None else np.ones(a.shape[:2], bool)
d = np.abs(a - b).max(2)[floor]
print(f"mirror pixels {floor.sum()}, mean difference {d.mean():.2f} of 255, middle {np.median(d):.0f}, over 20: {100 * (d > 20).mean():.2f} %")
if len(sys.argv) > 3:
    Image.fromarray(np.vstack([a, b * floor[..., None]]).astype("uint8")).resize((960, 1080)).save(sys.argv[3])
