# The pictures on the test scene's surfaces, made here. Run: python maketex.py
import os
import numpy as np
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "project", "tex"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5); N = 1024
def noise(octaves, first, keep=.55):
    out = np.zeros((N, N)); a = 1
    for o in range(octaves):
        f = first * 2 ** o
        if f > N // 2: break
        g = rng.random((f, f)); y = np.arange(N) * f / N; i = y.astype(int); t = y - i; t = t * t * (3 - 2 * t); j = (i + 1) % f
        A = g[i][:, i] * (1 - t) + g[i][:, j] * t; B = g[j][:, i] * (1 - t) + g[j][:, j] * t
        out += a * (A * (1 - t[:, None]) + B * t[:, None]); a *= keep
    return (out - out.min()) / (out.max() - out.min())
def slopes(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.dstack([-dx, dy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
def save(a, name): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8")).save(os.path.join(OUT, name))
big, fine = noise(7, 3), noise(6, 24, .7)
# Cobbles: the nearest of scattered points.
C = 9; pts = np.array([(x + .5 + (rng.random() - .5) * .55, y + .5 + (rng.random() - .5) * .55) for y in range(C) for x in range(C)]) / C
yy, xx = np.mgrid[0:N, 0:N] / N; d1 = np.full((N, N), 9.); d2 = d1.copy(); who = np.zeros((N, N), int)
for k, (px, py) in enumerate(pts):
    dx = np.abs(xx - px); dy = np.abs(yy - py); d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy))
    near = d < d1; d2 = np.where(near, d1, np.minimum(d2, d)); who = np.where(near, k, who); d1 = np.where(near, d, d1)
edge = np.clip((d2 - d1) * C / .28, 0, 1); dome = 1 - (1 - edge) ** 2; h = dome * .8 + .12 * fine + .12 * big
tint = rng.random(C * C)[who]
g = (.28 + .2 * (tint - .5) + .12 * (fine - .5)) * (.55 + .45 * dome)
save(np.dstack([g * 1.08, g, g * .9]), "cobble_color.png"); save(slopes(h, 9), "cobble_normal.png")
# Puddles: where the ground lies low, on a large scale and between the stones.
level = noise(3, 2); wet = level + .22 * (1 - dome) - .05 * dome
save(np.clip((wet - .5) * 60 + .5, 0, 1), "puddle.png")
# Rough stone for a ball.
save(np.dstack([.40 + .16 * (big - .5) + .12 * (fine - .5)] * 3) * [1.05, 1, .92], "stone_color.png"); save(slopes(big * .7 + fine * .12, 22), "stone_normal.png")
# Wood: long rings.
ring = np.sin((xx * 1. + .12 * big) * 2 * np.pi * 14 + 3 * big) * .5 + .5; ring = ring * .7 + .3 * np.sin(xx * 2 * np.pi * 97 + 9 * big) * .5 + .15
save(np.dstack([.30 + .16 * ring, .16 + .10 * ring, .08 + .055 * ring]), "wood_color.png"); save(slopes(ring * .25, 5), "wood_normal.png")
# Gold leaf with cracks and lost patches.
lost = noise(6, 7, .62); crack = np.abs(noise(6, 8, .6) - .5)
save(np.clip((.62 - lost) * 25, 0, 1) * np.clip((crack - .006) * 160, 0, 1), "leaf.png")
