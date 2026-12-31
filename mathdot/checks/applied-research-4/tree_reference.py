#!/usr/bin/env python3
"""Checks MathdotTreeSway against a full simulation of all angles, 24 times finer in time.

  python tree_reference.py path/to/engine      needs numpy and scipy

The first tree is the one of checks/bosun-lifting/sway3d.py. The others are random, with side branches that grow
from the middle of others. The reference integrates every angle with a matrix exponential and shares no code with the engine."""
import subprocess, sys
from pathlib import Path
import numpy as np
from scipy.linalg import eigh, expm, solve
from scipy.spatial.transform import Rotation
HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
FPS, SUB, SECONDS = 60, 24, 12
MODES = [3, 4, 6, 12, 20, 256]


def bosun_tree():
    parents, starts, ends, radii, leaves = [], [], [], [], []
    def add(parent, d, l, r, leaf=0.0):
        d = np.array(d, float); d /= np.linalg.norm(d)
        s = ends[parent] if parent >= 0 else np.zeros(3)
        parents.append(parent); starts.append(s); ends.append(s + d * l); radii.append(r); leaves.append(leaf)
        return len(parents) - 1
    for i in range(10):
        add(i - 1, [.018 * np.sin(i * .9), .022 * np.cos(i * .7), 1], .55, .16 - .0075 * i)
    for j, base in enumerate([3, 4, 5, 6, 7, 8]):
        a = j * 2.399963229728653; d = np.array([np.cos(a), np.sin(a), .62]); last = base; first = []
        for i in range(3):
            d[2] += .17
            last = add(last, d, .43 - .04 * i, .065 - .013 * i, .15 if i == 2 else .025); first.append(last)
        a += .72 if j % 2 else -.72; last = first[1]
        for i in range(2):
            last = add(last, [np.cos(a), np.sin(a), .94], .28 - .035 * i, .026 - .009 * i, .11 if i == 1 else .025)
    return parents, starts, ends, radii, leaves


def random_tree(rng):
    parents, starts, ends, radii, leaves = [], [], [], [], []
    def limb(parent, start, d, length, radius, parts, level):
        ids = []
        for i in range(parts):
            d = d + rng.normal(size=3) * .12; d /= np.linalg.norm(d)
            r = radius * (1 - .6 * i / parts)
            parents.append(parent); starts.append(start); ends.append(start + d * length / parts); radii.append(r)
            leaves.append(0.0 if level == 0 else rng.uniform(.02, .2) * length)
            parent = len(parents) - 1; start = ends[-1]; ids.append(parent)
        if level < 2:
            for _ in range(rng.integers(3, 6) if level == 0 else rng.integers(0, 3)):
                if len(parents) > 90: break
                k = ids[rng.integers(max(1, parts // 3), parts)]; t = rng.uniform(.2, 1)
                way = ends[k] - starts[k]; side = np.cross(way, rng.normal(size=3)); side /= np.linalg.norm(side)
                limb(k, starts[k] + way * t, side + .8 * way / np.linalg.norm(way), length * rng.uniform(.35, .6), radii[k] * rng.uniform(.35, .6), int(rng.integers(2, 5)), level + 1)
    limb(-1, np.zeros(3), np.array([0., 1, 0]), rng.uniform(3, 9), rng.uniform(.08, .3), int(rng.integers(5, 9)), 0)
    return parents, starts, ends, radii, leaves


def wind(kind, rng):
    t = (np.arange(SECONDS * FPS * SUB) + .5) / FPS / SUB
    if kind == 0:  # A gust from a turning direction.
        a = np.clip(t / .8, 0, 1) * (.7 + 1.9 * np.exp(-((t - 3.2) / .42) ** 2) + .22 * np.sin(3.77 * t)); th = .25 + 1.2 * t
        return np.stack([a * np.cos(th), a * .2 * np.sin(1.1 * t), a * np.sin(th)], 1)
    a = np.zeros((len(t), 3))  # Random gusts of many lengths.
    for f in np.geomspace(.1, 4, 24):
        a += (rng.normal(size=3) * f ** -.4 * .3)[None] * np.sin(2 * np.pi * (f * t[:, None] + rng.uniform(size=3)))
    return np.clip(t / .8, 0, 1)[:, None] * (a + [1, 0, .3])


class Reference:
    def __init__(self, tree, bend=.05, frequency=.45, damping=.06):
        self.p, s, e, r, leaf = tree
        self.s, self.e = np.array(s), np.array(e); r, leaf = np.array(r), np.array(leaf)
        n = len(self.p); w = self.e - self.s; l = np.linalg.norm(w, axis=1); d = w / l[:, None]
        self.n = n; self.ax = np.zeros((n, 2, 3))
        for i in range(n):
            a = np.cross(d[i], [.3, .5, .81]); a /= np.linalg.norm(a); self.ax[i] = a, np.cross(d[i], a)
        J = np.zeros((3 * n, 2 * n))
        for i in range(n):
            p = i
            while p >= 0:
                for k in range(2): J[3 * i:3 * i + 3, 2 * p + k] = np.cross(self.ax[p, k], self.e[i] - self.s[p])
                p = self.p[p]
        m = np.pi * r ** 2 * l + .075 * leaf
        M = J.T @ np.diag(np.repeat(m, 3)) @ J + np.diag(np.repeat(.05 * m * l ** 2, 2))
        K = np.diag(np.repeat(np.pi * r ** 4 / (4 * l), 2))
        K *= (2 * np.pi * frequency) ** 2 / eigh(K, M, eigvals_only=True)[0]
        w2, V = eigh(K, M)
        G = J.T @ np.concatenate([(2 * r[i] * l[i] + leaf[i]) * (np.eye(3) - np.outer(d[i], d[i])) for i in range(n)])
        S = solve(K, G); c = bend / max(np.linalg.norm(S[2 * i:2 * i + 2], 2) for i in range(n)); G *= c; S *= c
        C = M @ V @ np.diag(2 * damping * np.sqrt(w2)) @ V.T @ M
        self.M, self.K, self.C, self.G, self.S, self.w2, self.V, self.z = M, K, C, G, S, w2, V, damping

    def full(self, winds):
        n = 2 * self.n; h = 1 / FPS / SUB
        A = np.zeros((2 * n + 3, 2 * n + 3)); A[:n, n:2 * n] = np.eye(n)
        A[n:2 * n, :n] = -solve(self.M, self.K); A[n:2 * n, n:2 * n] = -solve(self.M, self.C); A[n:2 * n, 2 * n:] = solve(self.M, self.G)
        E = expm(A * h); x = np.zeros(2 * n); out = []
        for i, v in enumerate(winds):
            x = E[:2 * n, :2 * n] @ x + E[:2 * n, 2 * n:] @ v
            if (i + 1) % SUB == 0: out.append(x[:n].copy())
        return np.array(out)

    def leading(self, winds, k):  # Only the slowest vibrations, the rest left out.
        w = np.sqrt(self.w2[:k]); wd = w * np.sqrt(1 - self.z ** 2); h = 1 / FPS
        e = np.exp(-self.z * w * h); c, s = np.cos(wd * h), np.sin(wd * h) / wd
        F = self.V[:, :k].T @ self.G / self.w2[:k, None]; y = np.zeros(k); v = np.zeros(k); out = []
        for u in winds:
            g = F @ u; q = y - g
            y, v = g + e * (q * (c + self.z * w * s) + v * s), e * (v * (c - self.z * w * s) - q * w * w * s); out.append(self.V[:, :k] @ y)
        return np.array(out)

    def pose(self, q):
        q = q.reshape(-1, self.n, 2); turn = Rotation.from_rotvec(np.einsum('tna,nad->tnd', q, self.ax).reshape(-1, 3)).as_matrix().reshape(len(q), self.n, 3, 3)
        SR = np.empty_like(turn); SO = np.empty((len(q), self.n, 3)); R = np.empty_like(turn); O = np.empty_like(SO); out = np.empty_like(SO)
        ap = lambda A, b, x: np.einsum('tij,j->ti', A, x) + b
        for i, p in enumerate(self.p):
            if p < 0: SR[:, i] = np.eye(3); SO[:, i] = 0
            else:
                w = self.e[p] - self.s[p]; a = np.clip((self.s[i] - self.s[p]) @ w / (w @ w), 0, 1); a = a * (2 - a)
                at = (1 - a) * ap(SR[:, p], SO[:, p], self.s[i]) + a * ap(R[:, p], O[:, p], self.s[i])
                step = Rotation.from_matrix(np.swapaxes(SR[:, p], 1, 2) @ R[:, p]).as_rotvec() * a
                SR[:, i] = SR[:, p] @ Rotation.from_rotvec(step).as_matrix(); SO[:, i] = at - np.einsum('tij,j->ti', SR[:, i], self.s[i])
            R[:, i] = SR[:, i] @ turn[:, i]
            O[:, i] = ap(SR[:, i], SO[:, i], self.s[i]) - np.einsum('tij,j->ti', R[:, i], self.s[i])
            out[:, i] = ap(R[:, i], O[:, i], self.e[i])
        return out


rng = np.random.default_rng(20261230)
trees = [bosun_tree(), bosun_tree()] + [random_tree(rng) for _ in range(12)]
winds = [wind(i % 2, rng) for i in range(len(trees))]
OUT.mkdir(exist_ok=True); (OUT / '.gdignore').touch()
with open(OUT / 'trees.bin', 'wb') as f:
    f.write(np.int32(len(trees)).tobytes())
    for (p, s, e, r, l), w in zip(trees, winds):
        w = w.reshape(-1, SUB, 3).mean(1)
        f.write(np.array([len(p), len(w)], np.int32).tobytes())
        for a, kind in ((p, np.int32), (s, np.float32), (e, np.float32), (r, np.float32), (l, np.float32), (w, np.float32)): f.write(np.array(a, kind).tobytes())
done = subprocess.run([sys.argv[1], '--headless', '--path', str(HERE), '-s', 'res://trees_move.gd'], capture_output=True, text=True)
print('\n'.join(x for x in (done.stdout + done.stderr).splitlines() if 'vibrations' in x or 'ERROR' in x or ' at:' in x))
data = np.fromfile(OUT / 'moved.bin', np.float32); at = 0
print('Error of all branch ends, in percent of how far they really move (root mean square). Engine / the same number of vibrations without the rest.')
print('tree branches  ' + '  '.join(f'{m:>13}' for m in MODES)); table = []
for i, (tree, w) in enumerate(zip(trees, winds)):
    ref = Reference(tree); truth = ref.pose(ref.full(w)); size = truth.size; row = []
    rms = lambda x: 100 * np.sqrt(np.mean((x - truth) ** 2) / np.mean((truth - ref.e) ** 2))
    coarse = w.reshape(-1, SUB, 3).mean(1)
    for m in MODES:
        got = data[at:at + size].reshape(truth.shape); at += size
        row.append((rms(got), rms(ref.pose(ref.leading(coarse, min(m, 2 * ref.n))))))
    table.append(row); print(f'{i:4} {ref.n:8}  ' + '  '.join(f'{a:6.2f}/{b:6.2f}' for a, b in row))
table = np.array(table)
print('median         ' + '  '.join(f'{a:6.2f}/{b:6.2f}' for a, b in np.median(table, 0)))
print('worst          ' + '  '.join(f'{a:6.2f}/{b:6.2f}' for a, b in table.max(0)))
