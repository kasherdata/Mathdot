"""python gap.py woman.glb press MOVES    how deep the pressing hand sits in the forearm, stiff and with the flesh of the engine

MOVES is written by the project: shot.sh ENGINE show=soft clip=press moves=FILE"""
import sys
import numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent.parent / "figure"))
from glb import Glb
from motions import bake, FPS


def cage(name):
	raw = open(name, "rb").read()
	n = int(np.frombuffer(raw[:4], "<u4")[0])
	return np.frombuffer(raw[4:4 + n * 12], "<f4").reshape(-1, 3), np.frombuffer(raw[4 + n * 12:], "<f4").reshape(-1, n, 3)


def follow(at, points):
	"""The same quadratic shares as MathdotFleshBody::follow()."""
	x = np.unique(points[:, 1].round(5))
	h = np.median(np.diff(x))
	low = points.min(0)
	key = lambda c: (c[..., 0] * 512 + c[..., 1]) * 512 + c[..., 2]
	ids = np.rint((points - low) / h).astype(int)
	table = np.full(512**3 // 4, -1, np.int32)
	table[key(ids)] = np.arange(len(points))
	a = (at - low) / h
	base = np.rint(a).astype(int)
	f = a - base
	s = np.stack([0.5 * (0.5 - f) ** 2, 0.75 - f * f, 0.5 * (0.5 + f) ** 2], 1)
	which, share = [], []
	for i in range(27):
		o = np.array([i // 9, i // 3 % 3, i % 3])
		c = base + o - 1
		k = np.where((c >= 0).all(1), table[key(np.maximum(c, 0))], -1)
		which.append(np.maximum(k, 0))
		share.append(np.where(k >= 0, s[:, o[0], 0] * s[:, o[1], 1] * s[:, o[2], 2], 0))
	share = np.stack(share, 1)
	total = share.sum(1, keepdims=True)
	return np.stack(which, 1), np.where(total > 0.05, share / np.maximum(total, 1e-9), 0)


class Figure:
	def __init__(self, glb, clip):
		g = Glb(glb)
		self.t, turn, place = bake(clip, g.names, g.parents, g.heads, g.surfaces()["Skin"])
		self.turn, self.place, self.heads, self.names = turn, place, g.heads, g.names
		self.at, _, self.tri, self.bones, w = g.surfaces()["Skin"]
		self.w = w / w.sum(1, keepdims=True)
		self.tri = self.tri.reshape(-1, 3)

	def share(self, test):
		return (self.w * np.isin(self.bones, [i for i, n in enumerate(self.names) if test(n)])).sum(1)

	def pose(self, k, moved=0):
		p = self.at + moved
		out = np.zeros_like(p)
		for b in range(4):
			i = self.bones[:, b]
			out += self.w[:, b, None] * (np.einsum("nij,nj->ni", self.turn[k][i], p - self.heads[i]) + self.place[k][i])
		return out

	def normals(self, p):
		c = np.cross(p[self.tri[:, 1]] - p[self.tri[:, 0]], p[self.tri[:, 2]] - p[self.tri[:, 0]])
		n = np.zeros_like(p)
		for i in range(3):
			np.add.at(n, self.tri[:, i], c)
		return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def depth(f, p, hand, arm):
	"""Positive: that far inside the forearm."""
	n = f.normals(p)
	_, near = cKDTree(p[arm]).query(p[hand], 4)
	away = p[hand][:, None] - p[arm][near]
	return -np.einsum("nki,nki->nk", away, n[arm][near]).mean(1) * (np.linalg.norm(away, axis=2).min(1) < 0.035)


if __name__ == "__main__":
	f = Figure(sys.argv[1], sys.argv[2])
	hand = f.share(lambda n: n.startswith("Right") and ("Hand" in n or n.endswith(("Proximal", "Intermediate", "Distal", "Metacarpal")))) > 0.9
	arm = f.share(lambda n: n in ("LeftLowerArm", "LeftUpperArm")) > 0.6
	points, moves = cage(sys.argv[3])
	which, share = follow(f.at.astype(float), points)
	for t in [float(x) for x in sys.argv[4:]] or np.arange(1.0, 2.9, 0.15):
		stiff = depth(f, f.pose(round(t * FPS)), hand, arm) * 1000
		# Saved moves start at the fourth frame and come two frames late.
		u = moves[min(round(t * 60) - 1, len(moves) - 1)]
		p = f.pose(round(t * FPS), np.einsum("nk,nki->ni", share, u[which]))
		soft = depth(f, p, hand, arm) * 1000
		dent = np.linalg.norm(p - f.pose(round(t * FPS)), axis=1)[arm].max() * 1000
		print("%.2f s: deepest %5.1f mm stiff, %5.1f mm soft. Points deeper than 2 mm: %3d and %3d of %d. Skin moves up to %.0f mm" % (t, stiff.max(), soft.max(), (stiff > 2).sum(), (soft > 2).sum(), hand.sum(), dent))
