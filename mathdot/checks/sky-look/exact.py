"""Checks the sky's colors against a random walk of light through the same air, with every bounce.
Usage: exact.py RAW.f32 SUN_ELEVATION TURN   RAW comes from:
shot.sh ENGINE RAW.f32 cam=up empty=1 linear=1 energy=0.31831 cloud_coverage=0 sky=atmo sun=.. turn=.."""
import sys, numpy as np
W, H = 640, 360
R, TOP = 6360.0, 6460.0
ray = np.array([.005802, .013558, .0331]); aer_s, aer_e, haze = .003996, .00444, .03
def lin(c): return ((c + .055) / 1.055) ** 2.4
hz = np.array([lin(.97), lin(.98), 1.0]) * haze
oz = np.array([.00065, .001881, .000085]); alb = np.array([lin(.42), lin(.4), lin(.36)])
rng = np.random.default_rng(1)
def media(h, c):
    dr, da, dh = np.exp(-h / 8), np.exp(-h / 1.2), np.exp(-h / .3)
    o = oz[c] * np.maximum(0, 1 - abs(h - 25) / 15)
    sr, sa, sh = ray[c] * dr, aer_s * da, hz[c] * dh
    return sr, sa, sh, sr + aer_e * da + haze * dh + o
def height(p): return np.linalg.norm(p, axis=1) - R
def to_top(p, d):
    b = (p * d).sum(1); return -b + np.sqrt(np.maximum(b * b - (p * p).sum(1) + TOP ** 2, 0))
def to_ground(p, d):
    b = (p * d).sum(1); k = b * b - (p * p).sum(1) + R * R
    t = -b - np.sqrt(np.maximum(k, 0)); return np.where((k > 0) & (t > 0), t, np.inf)
def sun_t(p, s, c):
    S = np.broadcast_to(s, p.shape); L = to_top(p, S); tau = 0; n = 40; last = 0
    for i in range(1, n + 1):
        t = (i / n) ** 2 * L; m = (t + last) / 2
        tau = tau + media(np.maximum(height(p + S * m[:, None]), 0), c)[3] * (t - last); last = t
    return np.where(np.isinf(to_ground(p, S)), np.exp(-tau), 0)
def hg(c, g): return (1 - g * g) / (4 * np.pi * (1 + g * g - 2 * g * c) ** 1.5)
def rayl(c): return 3 / (16 * np.pi) * (1 + c * c)
def turn_to(d, cos, phi):
    sin = np.sqrt(np.maximum(1 - cos * cos, 0)); a = np.where(abs(d[:, :1]) > .9, [[0, 1., 0]], [[1., 0, 0]])
    u = np.cross(a, d); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(d, u)
    return u * (sin * np.cos(phi))[:, None] + v * (sin * np.sin(phi))[:, None] + d * cos[:, None]
def walk(view, s, c, n):
    p = np.tile([0, R + .002, 0.], (n, 1)); d = np.tile(view, (n, 1)); w = np.ones(n); out = np.zeros(n); idx = np.arange(n)
    big = media(np.array([0.]), c)[3][0]
    for step in range(20000):
        if len(idx) == 0: break
        # A bound that falls with height keeps the steps long in thin air.
        h = np.maximum(height(p), 0); mu = (p * d).sum(1) / (R + h)
        reach = np.maximum(h * .5, .4); low = np.maximum(h - reach, 0)
        maj = media(low, c)[3] + oz[c]
        t = -np.log(1 - rng.random(len(p))) / maj; tg = to_ground(p, d); tt = to_top(p, d)
        lim = np.minimum(np.minimum(tg, tt), reach); hit = t < lim
        t = np.minimum(t, lim); p = p + d * t[:, None]
        esc = ~hit & (lim == tt); gnd = ~hit & (lim == tg)
        if gnd.any():
            q = p[gnd]; nrm = q / np.linalg.norm(q, axis=1)[:, None]; q = nrm * (R + 1e-6); ms = nrm @ s
            w[gnd] *= alb[c]; out[idx[gnd]] += w[gnd] * sun_t(q, s, c) * np.maximum(ms, 0) / np.pi
            r = rng.random(gnd.sum()); d[gnd] = turn_to(nrm, np.sqrt(r), rng.random(len(r)) * 2 * np.pi); p[gnd] = q
        if hit.any():
            q = p[hit]; sr, sa, sh, e = media(np.maximum(height(q), 0), c); real = rng.random(len(q)) < e / maj[hit]
            k = np.flatnonzero(hit)[real]
            if len(k):
                sr, sa, sh, e = sr[real], sa[real], sh[real], e[real]; st = sr + sa + sh; w[k] *= st / e
                cs = d[k] @ s; f = (sr * rayl(cs) + sa * hg(cs, .8) + sh * hg(cs, .6)) / st
                out[idx[k]] += w[k] * f * sun_t(p[k], s, c)
                r = rng.random(len(k)) * st; x = rng.random(len(k)); g = np.where(r < sa, .8, .6)
                ch = (1 + g * g - ((1 - g * g) / (1 - g + 2 * g * x)) ** 2) / (2 * g)
                z = 2 * (2 * x - 1); u = np.cbrt(z + np.sqrt(z * z + 1)); cr = u - 1 / u
                d[k] = turn_to(d[k], np.where(r < sa + sh, ch, cr), rng.random(len(k)) * 2 * np.pi)
        w_low = w < .02; die = w_low & (rng.random(len(w)) > .2); w[w_low & ~die] *= 5
        keep = ~(esc | die); p, d, w, idx = p[keep], d[keep], w[keep], idx[keep]
    return out.mean(), out.std() / np.sqrt(n)
if __name__ == "__main__":
    img = np.fromfile(sys.argv[1], np.float32).reshape(H, W, 3); el, tu = np.radians(float(sys.argv[2])), np.radians(float(sys.argv[3]))
    s = np.array([np.cos(el) * np.sin(tu), np.sin(el), np.cos(el) * np.cos(tu)])
    f = np.array([30., 30, -60]); f /= np.linalg.norm(f); r = np.cross(f, [0, 1., 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    k = np.tan(np.radians(75) / 2); errs = []
    print("  height  from sun |  engine r g b          |  random walk r g b     | worst difference")
    for px, py in [(320, 20), (320, 150), (60, 100), (600, 100), (320, 250), (60, 260), (600, 262)]:
        d = f + r * ((px + .5) / W * 2 - 1) * k * W / H + u * (1 - (py + .5) / H * 2) * k; d /= np.linalg.norm(d)
        if d[1] < 0: continue
        e = img[py-6:py+7, px-6:px+7].mean((0, 1)); m =  np.array([walk(d, s, c, 6000) for c in range(3)]); rel = e / m[:, 0] - 1; errs.append(rel)
        print(f"  {np.degrees(np.arcsin(d[1])):5.1f}  {np.degrees(np.arccos(d @ s)):7.1f}  | {e[0]:.4f} {e[1]:.4f} {e[2]:.4f} | {m[0,0]:.4f} {m[1,0]:.4f} {m[2,0]:.4f} | {rel[np.argmax(abs(rel))]*100:+.1f}% (noise {100*(m[:,1]/m[:,0]).max():.1f}%)")
    print(f"mean absolute difference {np.abs(errs).mean()*100:.1f}%")
