#!/usr/bin/env python3
"""Compares rows of pictures (raw RGB from shot.sh) with the true picture.

  judge.py truth FOLDER N 1920 1080            adds up the parts of a truth folder, writes truth.npy
  judge.py look TRUTH MASK 1920 1080 ROW...    prints the table

All numbers are steps of 255 as the screen shows them:
  off       root mean square distance from the true picture
  flicker   the same for the change from one picture to the next (only meaningful with a camera that stands still)
  sharp     strength of fine detail compared with the true picture, 1.00 is right. Dots and stairs raise it too
  bad       percent of pixels that are more than 24 steps off
"""
import sys, glob, os
import numpy as np
from PIL import Image

KINDS = ["floor", "thin", "plants", "hero", "hair", "shiny", "embers"]


def linear(v):
    v = v.astype(np.float32) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def shown(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055) * 255


def read(f, w, h):
    return np.fromfile(f, np.uint8).reshape(h, w, 3)


def truth(folder, n, w, h):
    table = linear(np.arange(256))
    moments = sorted({os.path.basename(f)[:3] for f in glob.glob(folder + "/???_???.rgb")})
    out = []
    for m in moments:
        total = np.zeros((h, w, 3), np.float32)
        for k in range(n * n):
            one = table[read(f"{folder}/{m}_{k:03d}.rgb", w, h)]
            # The picture moved left and down (the eye's window moved right and up): take it back.
            total += np.roll(one, (-(k * 3 % 13), k * 5 % 17), (0, 1))
        out.append(shown(total / (n * n)))
    np.save(folder + "/truth.npy", np.stack(out).astype(np.float32))
    for f in glob.glob(folder + "/???_???.rgb"):
        os.remove(f)


def detail(p):
    g = p.mean(-1)
    return (np.abs(np.diff(g, axis=-1))[..., :-1, :] + np.abs(np.diff(g, axis=-2))[..., :, :-1])


def grow(m, r):
    for axis in (0, 1):
        m = np.any([np.roll(m, i, axis) for i in range(-r, r + 1)], axis=0)
    return m


def masks(folder, w, h, count):
    """What kind of thing each pixel shows, with a small border, for each moment."""
    out = []
    for i in range(count):
        kind = np.round(read(f"{folder}/{i:03d}.rgb", w, h)[..., 0].astype(float))
        kind = np.round((linear(kind) - 0.1) * 10).astype(int)
        one = {}
        taken = np.zeros((h, w), bool)
        for k in range(len(KINDS) - 1, 0, -1):
            one[KINDS[k]] = grow(kind == k, 2) & ~taken
            taken |= one[KINDS[k]]
        one["floor"] = ~taken
        out.append(one)
    return out


def main():
    if sys.argv[1] == "truth":
        return truth(sys.argv[2], *map(int, sys.argv[3:6]))
    t = np.load(sys.argv[2] + "/truth.npy")
    w, h = int(sys.argv[4]), int(sys.argv[5])
    border = np.zeros((h, w), bool)
    border[20:-20, 20:-20] = True
    kinds = masks(sys.argv[3], w, h, len(t))
    names = ["all"] + KINDS
    print(f"{'':26s}" + "".join(f"{n:>26s}" for n in names))
    print(f"{'':26s}" + "".join(f"{'off  flick sharp   bad':>26s}" for n in names))
    dt = np.stack([detail(x) for x in t])
    for row in sys.argv[6:]:
        p = np.stack([read(f"{row}/{i:03d}.rgb", w, h) for i in range(len(t))]).astype(np.float32)
        d = p - t
        line = f"{os.path.basename(row):26s}"
        dp = np.stack([detail(x) for x in p])
        for n in names:
            m = np.stack([(kinds[i][n] if n != "all" else np.ones((h, w), bool)) & border for i in range(len(t))])
            if m.sum() < 500:
                line += " " * 26
                continue
            off = np.sqrt((d[m] ** 2).mean())
            mm = m[1:] & m[:-1]
            flick = np.sqrt(((d[1:] - d[:-1])[mm] ** 2).mean())
            sharp = dp[m[:, :-1, :-1]].mean() / dt[m[:, :-1, :-1]].mean()
            bad = (np.abs(d).max(-1)[m] > 24).mean() * 100
            line += f"{off:8.2f}{flick:6.2f}{sharp:6.2f}{bad:6.2f}"
        print(line)


main()
