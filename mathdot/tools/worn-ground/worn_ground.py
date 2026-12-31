"""Works out where the ground of a level is worn by people walking.

python worn_ground.py level.json out_folder        needs numpy, scipy, pillow

Reads the doors, wells and roads of a level and its obstacles, and writes wear.png
(white = bare, black = untouched), wear_check.png to look at, and placement.txt.
See README.md.
"""
import json, os, sys, time
import numpy as np
import scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.ndimage import distance_transform_edt, label
from PIL import Image, ImageDraw


def solve(cost, eps, h, ids, m, src):
    """(cost^2 - eps^2 Laplacian) G = 1 at each place. One factorization for all places."""
    n, w = ids.shape
    I, J, V, diag = [], [], [], np.zeros(m)
    for dy, dx, k in [(0, 1, 4 / 6), (1, 0, 4 / 6), (1, 1, 1 / 6), (1, -1, 1 / 6)]:
        a = ids[: n - dy, max(0, -dx) : w - max(0, dx)]
        b = ids[dy:, max(0, dx) : w + min(0, dx)]
        ok = (a >= 0) & (b >= 0)
        a, b, g = a[ok], b[ok], eps * eps * k / h / h
        I += [a, b]; J += [b, a]; V += [np.full(a.size, -g)] * 2
        np.add.at(diag, a, g); np.add.at(diag, b, g)
    r = np.arange(m)
    A = sp.csc_matrix((np.concatenate(V + [diag + cost**2]), (np.concatenate(I + [r]), np.concatenate(J + [r]))), shape=(m, m))
    lu = sl.splu(A, permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True))
    R = np.zeros((m, len(src))); R[src, range(len(src))] = 1
    return np.maximum(lu.solve(R), 0)


def main(path, out):
    L = json.load(open(path, encoding="utf-8")); base = os.path.dirname(os.path.abspath(path))
    ox, oz = L["origin"]; sx, sz = L["size"]
    h = float(L.get("cell", max(0.1, max(sx, sz) / 700)))
    w, n = int(round(sx / h)), int(round(sz / h))
    px = lambda x, z: ((x - ox) / h, (z - oz) / h)
    if "walkable_png" in L:
        im = Image.open(os.path.join(base, L["walkable_png"])).convert("L").resize((w, n), Image.BILINEAR)
        free = np.asarray(im) > 127
    else:
        free = np.ones((n, w), bool)
    im = Image.new("L", (w, n), 0); d = ImageDraw.Draw(im)
    for o in L.get("obstacles", []):
        if "polygon" in o: d.polygon([px(*p) for p in o["polygon"]], fill=1)
        elif "circle" in o:
            x, z, r = o["circle"]; X, Z = px(x, z); d.ellipse([X - r / h, Z - r / h, X + r / h, Z + r / h], fill=1)
        else:
            a, b, c, e = o["box"]; d.rectangle([*px(a, b), *px(c, e)], fill=1)
    free &= np.asarray(im) == 0
    ids = -np.ones((n, w), int); ids[free] = np.arange(free.sum()); m = int(free.sum())
    region = label(free, np.ones((3, 3)))[0]
    zz, xx = np.mgrid[0:n, 0:w]; src, W, names, reg = [], [], [], []
    for p in L["places"]:
        X, Z = px(p["x"], p["z"]); D = np.hypot(xx - X, zz - Z) * h; D[~free] = 1e9
        k = np.unravel_index(np.argmin(D), D.shape)
        if D[k] > 3: print("skipped, no walkable ground within 3 m:", p.get("name", p)); continue
        src.append(ids[k]); reg.append(region[k]); W.append(p.get("weight", 1)); names.append(p.get("name", str(len(src))))
    W, reg = np.array(W, float), np.array(reg)
    O = np.outer(W, W) * (reg[:, None] == reg[None]); np.fill_diagonal(O, 0)
    if not O.any(): sys.exit("No two places can be reached from each other.")
    O /= O.sum()
    eps = float(L.get("wander", max(0.22, np.hypot(sx, sz) / 400)))
    wall = distance_transform_edt(free) * h
    c0 = (1 + 1.5 * np.exp(-wall / 0.35))[free]; wear = np.zeros(m); t = time.time()
    for _ in range(int(L.get("rounds", 5))):
        c = c0 * (1 - 0.45 * wear); G = solve(c, eps, h, ids, m, src); g = G[src]
        lost = (O > 0) & (g < 1e-290)
        if lost.any(): print("too far apart, left out (raise wander):", int(lost.sum()) // 2, "pairs")
        K = np.where((O > 0) & ~lost, O / np.maximum(g, 1e-290), 0)
        T = ((G @ K) * G).sum(1) * c**2
        wear = 0.4 * wear + 0.6 * (1 - np.exp(-1.2 * T / np.quantile(T, 0.97)))
    full = np.zeros((n, w)); full[free] = wear
    # carry the edge values a little way under walls, so that filtering shows no dark seam
    k = distance_transform_edt(~free, return_distances=False, return_indices=True)
    pad = full[k[0], k[1]] * (distance_transform_edt(~free) * h < 0.5) if (~free).any() else full
    os.makedirs(out, exist_ok=True)
    Image.fromarray(np.uint8(np.clip(pad, 0, 1) * 255 + 0.5)).save(os.path.join(out, "wear.png"))
    c = np.stack([full] * 3, -1) * 255; c[~free] = (70, 40, 40); im = Image.fromarray(np.uint8(c)); d = ImageDraw.Draw(im)
    for s, nm in zip(src, names):
        z, x = np.argwhere(ids == s)[0]; d.ellipse([x - 3, z - 3, x + 3, z + 3], outline=(255, 170, 0)); d.text((x + 5, z - 5), nm, fill=(255, 170, 0))
    im.save(os.path.join(out, "wear_check.png"))
    open(os.path.join(out, "placement.txt"), "w").write(f"uv = (world.xz - vec2({ox}, {oz})) / vec2({w*h}, {n*h})\ncell {h} m, wander {eps} m\n")
    print(f"{w} x {n} cells of {h:.3f} m, {len(src)} places, {time.time()-t:.1f} s")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
