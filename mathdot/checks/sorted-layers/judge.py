"""python judge.py RES TRUTH.bin A.bin [B.bin ...]   mean difference in display steps (0 to 255), and the share of pixels off by more than 20.
Only pixels with something see-through in front of them count: those where TRUTH and the bare floor differ. Writes A.png next to each."""
import sys
import numpy as np
from PIL import Image
W, H = map(int, sys.argv[1].split("x"))
def load(p): return np.fromfile(p, np.float32).reshape(H, W, 3)
def show(x):
    x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055) * 255
t = show(load(sys.argv[2])); Image.fromarray(t.round().astype("u1")).save(sys.argv[2][:-4] + ".png")
parts = {"all": (0, 1), "left": (0, .36), "middle": (.36, .64), "right": (.64, 1)}
for p in sys.argv[3:]:
    x = show(load(p)); Image.fromarray(x.round().astype("u1")).save(p[:-4] + ".png"); e = np.abs(x - t).mean(2)
    print(p.split("/")[-1].ljust(22), "  ".join(f"{k} {e[:, int(a*W):int(b*W)].mean():5.2f} ({(e[:, int(a*W):int(b*W)] > 20).mean()*100:4.1f} %)" for k, (a, b) in parts.items()))
