"""Judges the mipmaps that cutouts.gd wrote. The reference is worked out here and shares no code with the engine:
the exact part of every bilinear cell that passes the cutoff, by Gauss-Legendre quadrature between its break points."""
import json, sys, numpy as np
from pathlib import Path
OUT = Path(__file__).parent / 'out'
NODES, WEIGHTS = np.polynomial.legendre.leggauss(8)
T = 0.5

def cell(a, b, c, d):
    # Alpha at (x, y): the part of each vertical line that passes, integrated over x.
    if min(a, b, c, d) >= T: return 1.0
    if max(a, b, c, d) < T: return 0.0
    cuts = {0.0, 1.0}
    for p, q in ((a, b), (c, d)):
        if p != q and 0 < (T - p) / (q - p) < 1: cuts.add((T - p) / (q - p))
    slope = (c - a) - (d - b)
    if slope and 0 < (c - a) / slope < 1: cuts.add((c - a) / slope)
    cuts = sorted(cuts); total = 0.0
    for lo, hi in zip(cuts, cuts[1:]):
        x = lo + (hi - lo) * (NODES + 1) / 2
        top, bottom = a + (b - a) * x, c + (d - c) * x
        with np.errstate(divide='ignore', invalid='ignore'):
            cross = (T - top) / (bottom - top)
        part = np.where((top >= T) & (bottom >= T), 1.0, np.where(top >= T, cross, np.where(bottom >= T, 1 - cross, 0.0)))
        total += (hi - lo) / 2 * float(WEIGHTS @ part)
    return total

def area(im):
    right = np.roll(im, -1, 1); down = np.roll(im, -1, 0); both = np.roll(down, -1, 1)
    return float(np.mean([cell(*v) for v in zip(im.ravel(), right.ravel(), down.ravel(), both.ravel())]))

def levels(name):
    data = np.frombuffer((OUT / name).read_bytes(), np.uint8).reshape(-1, 4)[:, 3] / 255.0
    at, size, result = 0, 256, []
    while size:
        result.append(data[at:at + size * size].reshape(size, size)); at += size * size; size //= 2
    return result

def sample(im, n=512):
    h = len(im); u = (np.arange(n) + .5) / n * h - .5; i = np.floor(u).astype(int); f = u - i
    g = lambda y, x: im[np.ix_(y % h, x % h)]
    fx, fy = f[None, :], f[:, None]
    return ((g(i, i) * (1 - fx) + g(i, i + 1) * fx) * (1 - fy) + (g(i + 1, i) * (1 - fx) + g(i + 1, i + 1) * fx) * fy) >= T

rows = {}
ways = ['plain', 'godot', 'rows', 'area', 'plain_bc3', 'area_bc3']
for kind in ['grass', 'leaves', 'wire', 'twigs', 'holes', 'soft']:
    base = levels(kind + '_plain.raw')[0]; want = area(base); shape = sample(base)
    print(f'\n{kind}: {want*100:.1f} % visible. Error in points at 128, 64, 32, 16, 8, 4, 2, 1 texels; then overlap with the full shape at 32')
    for way in ways:
        ls = levels(f'{kind}_{way}.raw'); e = [(area(l) - want) * 100 for l in ls[1:]]
        s = sample(ls[3]); iou = (s & shape).sum() / max((s | shape).sum(), 1)
        rows[kind, way] = e, iou
        print(f'{way:10}', ' '.join(f'{x:7.2f}' for x in e), f'  {iou:.3f}')
print('\nmean absolute error at 128 to 8, largest, mean at 4 to 1, mean overlap at 32')
summary = {}
for way in ways:
    big = np.abs([rows[k, w][0][:5] for k, w in rows if w == way]); tiny = np.abs([rows[k, w][0][5:] for k, w in rows if w == way])
    summary[way] = [round(float(v), 3) for v in (big.mean(), big.max(), tiny.mean(), np.mean([rows[k, w][1] for k, w in rows if w == way]))]
    print(f'{way:10}', summary[way])
(OUT / 'cutouts.json').write_text(json.dumps(summary, indent=1))
