"""A few vibrations per body part, found from what the part's own bones can do to it, instead of the body's true natural vibrations.

A part's flesh feels the acceleration of its bone. For each of the 12 ways in which a bone can accelerate (3 pushes, 9 turns and swings)
the flesh takes one shape at rest. Those shapes, and the shapes that these cause in turn, are the best small set to describe its wobble
(load-dependent Ritz vectors, Wilson, Yuan and Dickens 1982). One factorization of the stiffness matrix gives all of them.
"""
import sys, time
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
import scipy.linalg as la
from anatomy import Glb, fill, bones, part_of
from modes import assemble

PARTS = [["LeftUpperArm"], ["RightUpperArm"], ["LeftLowerArm"], ["RightLowerArm"], ["LeftUpperLeg"], ["RightUpperLeg"], ["LeftLowerLeg"],
	["RightLowerLeg"], ["Hips"], ["Spine"], ["Chest", "UpperChest", "LeftShoulder", "RightShoulder"], ["Neck", "Head"]]


def part_modes(m, names, heads, keep=8, levels=2):
	lu = spl.splu(m["K"], permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0, options=dict(SymmetricMode=True))
	mass3 = np.repeat(m["mass"], 3)
	out = []
	for part in PARTS:
		ids = [names.index(b) for b in part]
		w = m["weights"][:, ids].sum(1)
		c = (m["at"] * (w * m["mass"])[:, None]).sum(0) / (w * m["mass"]).sum()
		reach = 0.15
		loads = np.zeros((12, len(w), 3))
		p = np.concatenate([(m["at"] - c) / reach, np.ones((len(w), 1))], 1)
		for i in range(4):
			for a in range(3):
				loads[i * 3 + a, :, a] = w * p[:, i]
		f = loads.reshape(12, -1) * mass3
		x = lu.solve(f.T)
		basis = [x]
		for _ in range(levels - 1):
			x = lu.solve(mass3[:, None] * x)
			basis.append(x)
		b = np.hstack(basis)
		b /= np.sqrt((b * b * mass3[:, None]).sum(0))
		gram = b.T @ (b * mass3[:, None])
		e, v = np.linalg.eigh(gram)
		b = b @ (v[:, e > 1e-7] / np.sqrt(e[e > 1e-7]))
		k = b.T @ (m["K"] @ b)
		lam, v = np.linalg.eigh((k + k.T) / 2)
		b = b @ v
		amount = f @ b / lam  # How far each way of accelerating moves each mode.
		scale = np.abs(b).max(0)
		score = np.sqrt((amount**2 * np.repeat([0.35, 0.35, 0.35, 1], 3)[:, None]).sum(0)) * scale
		best = np.sort(np.argsort(-score)[:keep])
		p1 = np.concatenate([m["at"], np.ones((len(w), 1))], 1)
		shape = b[:, best].T.reshape(len(best), -1, 3)
		pushes = np.einsum("n,nb,ni,knj->kbij", m["mass"], m["weights"][:, ids], p1, shape, optimize=True)
		full = np.zeros((len(best), len(names), 4, 3))
		full[:, ids] = pushes
		out.append((np.sqrt(lam[best]), shape, full, score[best]))
	return [np.concatenate([o[i] for o in out]) for i in range(4)] + [np.repeat(np.arange(len(PARTS)), [len(o[0]) for o in out])]


def load(path):
	g = Glb(path)
	body = fill(g)
	core, stiff = bones(g, body)
	return g, body, core, stiff, assemble(body, core, stiff)


if __name__ == "__main__":
	t = time.time()
	g, body, core, stiff, m = load(sys.argv[1])
	w, shape, push, score, part = part_modes(m, g.names, g.heads)
	print("%.1f s" % (time.time() - t))
	for i, p in enumerate(PARTS):
		print(p[0], (w[part == i] / 2 / np.pi).round(1), (score[part == i] * 9.81 * 1000).round(1), "mm at 1 g")
