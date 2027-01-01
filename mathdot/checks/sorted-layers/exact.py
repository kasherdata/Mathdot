"""The right answer, worked out for each pixel without the engine: python exact.py OUT.bin [res=960x540] [bent=1] [only=smoke+panes]
[move=40] the moment of that frame, as main.gd moves things. [ss=3] the mean of 3x3 places in each pixel.
Every pixel finds all cards on its line of sight, sorts them by depth and lays them over each other, back to front."""
import json, math, os, sys
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(here + "/project/layout.json"))
a = dict(x.split("=", 1) for x in sys.argv[2:])
W, H = map(int, a.get("res", "960x540").split("x")); SS = int(a.get("ss", 1))
W *= SS; H *= SS
if "move" in a:
    now = int(a["move"]) / 60
    for k in ("at", "look"): L["camera"][k][0] += now * 1.2
    for i, c in enumerate([c for c in L["cards"] if c["group"] in ("smoke", "smoke2", "spell", "hairlight")]):
        c["at"][0] += math.sin(now * 3) * .8; c["at"][1] += .25 * (math.sin(now * 2.3 + .2 * i) - math.sin(.2 * i))
cam = np.array(L["camera"]["at"], float); f = np.array(L["camera"]["look"], float) - cam; f /= np.linalg.norm(f)
r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f); k = math.tan(math.radians(L["camera"]["fov"]) / 2)
def rays(px, py):
    x = (px / W * 2 - 1) * k * W / H; y = (1 - py / H * 2) * k
    return f + x[..., None] * r + y[..., None] * u   # depth along f is 1, so t is the depth
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
only = a["only"].split("+") if "only" in a else None
cards = [c for c in L["cards"] if not only or c["group"] in only]
def hit(c, d):
    R, U = np.array(c["right"]), np.array(c["up"]); n = np.cross(R, U); at = np.array(c["at"])
    t = np.dot(at - cam, n) / (d @ n); p = cam + d * t[..., None] - at
    x = p @ R / (R @ R); y = p @ U / (U @ U); return t, x, y, (np.abs(x) <= 1) & (np.abs(y) <= 1) & (t > 0.05)
def look(d, beyond):
    """What one sees along d, only things farther than `beyond`."""
    t = -cam[1] / np.minimum(d[..., 1], -1e-6); p = cam + d * t[..., None]; ground = (d[..., 1] < 0) & (np.abs(p[..., 0]) < 40) & (np.abs(p[..., 2]) < 40)
    c = np.mod(np.floor(p[..., 0] * 4 + 1e-4) + np.floor(p[..., 2] * 4 + 1e-4), 2)[..., None]
    out = np.where(ground[..., None], np.array([.10, .085, .07]) * (1 - c) + np.array([.42, .37, .30]) * c, 0.0)
    gt = np.where(ground, t, 1e9); T = []; C = []; A = []
    def put(t, color, alpha, add): T.append(t); C.append(color); A.append((alpha, add))
    for c in cards:
        t, x, y, ok = hit(c, d); ok &= (t < gt) & (t > beyond); q = np.clip(1 - x * x - y * y, 0, 1); al = np.full(t.shape, c["alpha"]); col = np.broadcast_to(np.array(c["color"]), t.shape + (3,))
        if c["kind"] == "puff": al = al * q * q * (3 - 2 * q)
        if c["kind"] == "strand":
            ux = (x + 1) / 2; s = np.mod(ux * 5, 1) * 2 - 1; al = al * (1 - smooth(.35, .75, np.abs(s))) * (1 - np.abs(y) ** 4); col = col * (.55 + .45 * np.sin(ux * 31))[..., None]
        if c["kind"] == "glow": al = al * q * q
        put(np.where(ok, t, 1e9), col, np.where(ok, al, 0), c["blend"] == "add")
    if not only or "ball" in only:   # Even smoke, cut into thin slices wherever something else stands in it.
        B = L["ball"]; o = cam - np.array(B["at"]); dd = (d * d).sum(-1); b = (d @ o) / dd; h = b * b - (o @ o - B["radius"] ** 2) / dd; ok = h > 0; h = np.sqrt(np.maximum(h, 0)); n = 96
        for i in range(n):
            t = -b - h + 2 * h * (i + .5) / n; al = 1 - np.exp(-B["density"] * 2 * h / n * np.sqrt(dd)); use = ok & (t < gt) & (t > beyond)
            put(np.where(use, t, 1e9), np.broadcast_to(np.array(B["color"]), t.shape + (3,)), np.where(use, al, 0), False)
    if T:
        order = np.argsort(-np.stack(T), 0, kind="stable"); S = np.stack([x[0] for x in A]); Cc = np.stack(C); add = np.array([x[1] for x in A])
        for i in range(len(T)):
            j = order[i][None]; al = np.take_along_axis(S, j, 0)[0][..., None]; col = np.take_along_axis(Cc, j[..., None], 0)[0]; ad = add[order[i]][..., None]
            out = out * np.where(ad, 1, 1 - al) + col * al
    return out
py, px = np.mgrid[0:H, 0:W].astype(np.float32) + .5
out = np.zeros((H, W, 3), np.float32); step = 60
for y0 in range(0, H, step):
    X, Y = px[y0:y0 + step].astype(float), py[y0:y0 + step].astype(float); d = rays(X, Y); res = look(d, np.full(X.shape, -1.0))
    if a.get("bent", "1") == "1" and (not only or "bent" in only):
        B = L["bent"]; t, x, y, ok = hit(B, d)
        if ok.any():
            i = np.nonzero(ok); ux, uy = (x[i] + 1) / 2, (1 - y[i]) / 2; w = B["waves"] * math.tau
            mx = X[i] + np.sin(uy * w) * B["strength"] * W; my = Y[i] + np.sin(ux * w) * B["strength"] * H
            behind = look(rays(mx, my)[None], t[i][None])[0] * np.array(B["tint"])
            # In front of the pane: what look() adds to black and to white tells its color and how much it hides.
            dd = d[i][None]; far = np.full(dd.shape[:2], -1.0)
            def front(base):
                T = []; 
                o = np.array(base); lst = []
                for c in cards:
                    tt, xx, yy, k2 = hit(c, dd); k2 = (k2 & (tt < t[i][None]))[0]
                    if not k2.any(): continue
                    q = np.clip(1 - xx * xx - yy * yy, 0, 1)[0]; al = np.full(q.shape, c["alpha"]); col = np.broadcast_to(np.array(c["color"]), q.shape + (3,))
                    if c["kind"] == "puff": al = al * q * q * (3 - 2 * q)
                    if c["kind"] == "strand":
                        ux2 = (xx[0] + 1) / 2; s = np.mod(ux2 * 5, 1) * 2 - 1; al = al * (1 - smooth(.35, .75, np.abs(s))) * (1 - np.abs(yy[0]) ** 4); col = col * (.55 + .45 * np.sin(ux2 * 31))[..., None]
                    if c["kind"] == "glow": al = al * q * q
                    lst.append((np.where(k2, tt[0], 1e9), col, np.where(k2, al, 0), c["blend"] == "add"))
                if not lst: return o
                od = np.argsort(-np.stack([l[0] for l in lst]), 0)
                S = np.stack([l[2] for l in lst]); Cc = np.stack([l[1] for l in lst]); ad = np.array([l[3] for l in lst])
                for m in range(len(lst)):
                    j = od[m][None]; al = np.take_along_axis(S, j, 0)[0][..., None]; cc = np.take_along_axis(Cc, j[..., None], 0)[0]
                    o = o * np.where(ad[od[m]][..., None], 1, 1 - al) + cc * al
                return o
            res[i] = front(behind)
    out[y0:y0 + step] = res
if SS > 1: out = out.reshape(H // SS, SS, W // SS, SS, 3).mean((1, 3)).astype(np.float32)
out.tofile(sys.argv[1])
