"""Checks the closed form of mathdot_lamp_ggx: numpy only, a few seconds."""
import numpy as np
rng = np.random.default_rng(1)
n = 400000

# 1. A circle under the GGX slope distribution is a cap on a sphere: compare its area with random points.
worst = 0
for a in (.0144, .05, .2):
    for s in (.012, .06, .2):
        for c in (0, .5 * s, s, 1.5 * s, 3 * s):
            r = s * np.sqrt(rng.random(n)); t = 2 * np.pi * rng.random(n)
            x2 = (c + r * np.cos(t))**2 + (r * np.sin(t))**2
            brute = (a * a / np.pi / (x2 + a * a)**2).mean() * np.pi * s * s
            q = a * a + c * c - s * s
            form = .5 * (1 - q / np.sqrt(q * q + 4 * a * a * s * s))
            worst = max(worst, abs(brute - form))
print("circle under the lobe, largest difference of the share: %.4f" % worst)


# 2. The whole thing on tilted surfaces: average D over the lamp's directions, against the closed form and Godot's way.
def unit(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)
def ggx(c, a): return a * a / np.pi / (c * c * (a * a - 1) + 1)**2


def form(N, L, V, alpha, size):
    H = unit(L + V); ch = N @ H; x = np.cross(N, H); tilt2 = x @ x / ch**2; vh = V @ H; a2 = alpha**2
    s2 = 1 / (1 - size)**2 - 1; R = 2 * (N @ V) * N - V; cr = max(R @ L, .01); y = np.cross(R, L)
    k = np.clip(y @ y / (cr * cr * max(tilt2, 1e-9)), 4 * vh * vh, 4); w = tilt2 / (tilt2 + a2); k = 4 * vh * (1 - w) + k * w
    lobe = k * a2; q = lobe + k * tilt2 - s2; r = np.sqrt(q * q + 4 * lobe * s2)
    share = 2 * lobe / (r * (r + q)) if q > 0 else .5 * (1 - q / r) / s2
    w = lobe / (lobe + s2)
    return share * (4 * vh * (1 - w) + k * w) / (np.pi * ch**4)


N = np.array([0, 0, 1.])
print("view down  rough  lamp  | middle: form/true  godot/true | all directions: light of form/true, godot/true, mean error of form")
for down in (40, 65):
    p = np.radians(down); V = np.array([np.cos(p), 0, np.sin(p)])
    R = np.array([-V[0], 0, V[2]])
    for rough in (.12, .25, .5):
        for ang in (.02, .1, .3):
            size = 1 - np.cos(ang); T = []; F = []; G = []
            spread = 2.5 * (ang + 2 * rough**2)
            u = unit(np.cross(R, [0, 1., 0])); v = np.cross(R, u)
            pts = [(0, 0)] + [tuple(spread * q) for q in rng.uniform(-1, 1, (150, 2))]
            for i, j in pts:
                L = unit(R + i * u + j * v)
                if L[2] < .05: continue
                b1 = unit(np.cross(L, [0, 1., 0])); b2 = np.cross(L, b1)
                z = 1 - rng.random(20000) * size; f = 2 * np.pi * rng.random(20000); s = np.sqrt(1 - z * z)
                Ls = z[:, None] * L + s[:, None] * (np.cos(f)[:, None] * b1 + np.sin(f)[:, None] * b2)
                T.append(ggx(np.clip(unit(Ls + V) @ N, 0, 1), rough**2).mean()); F.append(form(N, L, V, rough**2, size))
                G.append(ggx(min(size + unit(L + V) @ N, 1), rough**2))
            T, F, G = map(np.array, (T, F, G))
            print("%5d %9.2f %6.2f  | %8.2f %11.2f       | %8.2f %8.2f %8.2f" % (down, rough, ang, F[0] / T[0], G[0] / T[0], F.sum() / T.sum(), G.sum() / T.sum(), abs(F - T).sum() / T.sum()))
