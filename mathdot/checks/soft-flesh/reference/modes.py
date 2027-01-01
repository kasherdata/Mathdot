"""The natural vibrations of a body's flesh around its bones, and how the bones' movements set them off."""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from anatomy import FINE

DENSITY = 1000.0
SQUEEZE = 15.0  # Resistance against a change of volume, compared with shear (Poisson ratio 0.47).
HOLD = 60.0  # How firmly bone holds flesh, compared with its shear stiffness over one coarse cell.
LAG = 0.012  # Seconds. Flesh is a Kelvin-Voigt solid: damping ratio = pi * frequency * LAG.


def cube(h):
	"""Stiffness of a cube with unit shear stiffness: shear part at 2x2x2 points, volume part at the middle, so that it can't lock."""
	corner = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)

	def slopes(p):
		out = np.zeros((8, 3))
		for a in range(8):
			f = [p[d] if corner[a, d] else 1 - p[d] for d in range(3)]
			s = [1 if corner[a, d] else -1 for d in range(3)]
			out[a] = [s[0] * f[1] * f[2], f[0] * s[1] * f[2], f[0] * f[1] * s[2]]
		return out / h
	shear, volume = np.zeros((24, 24)), np.zeros((24, 24))
	q = 0.5 - 0.5 / np.sqrt(3), 0.5 + 0.5 / np.sqrt(3)
	for x in q:
		for y in q:
			for z in q:
				g = slopes((x, y, z))
				gg = g @ g.T
				for a in range(3):
					shear[a::3, a::3] += gg * h**3 / 8  # |grad u|^2
					for b in range(3):
						shear[a::3, b::3] += np.outer(g[:, b], g[:, a]) * h**3 / 8  # grad u : grad u^T
						shear[a::3, b::3] -= 2 / 3 * np.outer(g[:, a], g[:, b]) * h**3 / 8
	g = slopes((0.5, 0.5, 0.5)).ravel()
	volume = np.outer(g, g) * h**3
	return shear, volume, corner.astype(int)


def assemble(body, core, stiff):
	h = 2 * FINE
	big = (body["where"]) // 2
	size = body["size"] // 2
	flat = lambda c, s: (c[:, 0] * s[1] + c[:, 1]) * s[2] + c[:, 2]
	cells, which = np.unique(flat(big, size), return_inverse=True)
	filled = np.bincount(which) / 8
	# A cell whose surface runs through it is about half full.
	filled = np.bincount(which, np.where(body["shell"], 0.5, 1.0)) / 8
	shear = np.bincount(which, stiff * np.where(body["shell"], 0.5, 1.0)) / 8 
	held = np.bincount(which, core * stiff * np.where(body["shell"], 0.5, 1.0)) / 8
	bone_w = np.stack([np.bincount(which, w) for w in body["weights"].T], 1)
	bone_w /= bone_w.sum(1, keepdims=True)
	c = np.stack([cells // (size[1] * size[2]), cells // size[2] % size[1], cells % size[2]], 1)
	unit_shear, unit_volume, corner = cube(h)
	ns = size + 1
	node = np.stack([flat(c + k, ns) for k in corner], 1)
	ids, local = np.unique(node, return_inverse=True)
	local = local.reshape(node.shape)
	n = len(ids)
	at = (np.stack([ids // (ns[1] * ns[2]), ids // ns[2] % ns[1], ids % ns[2]], 1) + body["low"] // 2) * h
	dof = (local[:, :, None] * 3 + np.arange(3)).reshape(len(c), 24)
	tie = np.zeros((24, 24))
	shape = np.zeros((8, 8))
	q = 0.5 - 0.5 / np.sqrt(3), 0.5 + 0.5 / np.sqrt(3)
	for x in q:
		for y in q:
			for z in q:
				f = np.array([np.prod([p if k else 1 - p for p, k in zip((x, y, z), cc)]) for cc in corner])
				shape += np.outer(f, f) / 8
	for a in range(3):
		tie[a::3, a::3] = shape
	ke = shear[:, None, None] * (unit_shear + SQUEEZE * unit_volume) + (HOLD * held / h**2 * h**3)[:, None, None] * tie
	i, j = np.repeat(dof, 24, 1).ravel(), np.tile(dof, (1, 24)).ravel()
	K = sp.csc_matrix((ke.ravel(), (i, j)), shape=(3 * n, 3 * n))
	mass = np.zeros(n)
	np.add.at(mass, local, (filled * DENSITY * h**3 / 8)[:, None])
	nw = np.zeros((n, bone_w.shape[1]))
	for k in range(8):
		np.add.at(nw, local[:, k], bone_w * filled[:, None])
	nw /= nw.sum(1, keepdims=True)
	return dict(K=K, mass=mass, at=at, weights=nw, node_ids=ids, node_size=ns, low=body["low"] // 2, h=h)


def solve(m, count):
	M = sp.diags(np.repeat(m["mass"], 3)).tocsc()
	value, vector = spl.eigsh(m["K"], count, M, sigma=0, which="LM")
	return np.sqrt(value), vector.T.reshape(count, -1, 3)


def drive(m, shape):
	"""push[mode, bone, 4, 3]: what the mode feels = - sum over bones of (bone's acceleration, turned into its rest space) : push"""
	p = np.concatenate([m["at"], np.ones((len(m["at"]), 1))], 1)
	return np.einsum("n,nb,ni,knj->kbij", m["mass"], m["weights"], p, shape, optimize=True)


if __name__ == "__main__":
	import sys, time
	from anatomy import Glb, fill, bones
	t = time.time()
	g = Glb(sys.argv[1])
	body = fill(g)
	core, stiff = bones(g, body)
	m = assemble(body, core, stiff)
	print("nodes", len(m["at"]), "setup %.1f s" % (time.time() - t))
	w, shape = solve(m, 60)
	print("solved %.1f s" % (time.time() - t))
	for k in range(60):
		e = (shape[k] ** 2).sum(1) * m["mass"]
		share = {}
		for i, n in enumerate(g.names):
			share[n] = (e * m["weights"][:, i]).sum()
		top = sorted(share, key=share.get)[::-1][:3]
		print("%2d %5.2f Hz" % (k, w[k] / 2 / np.pi), ", ".join("%s %.2f" % (n, share[n]) for n in top))
	np.savez("/home/user/w/modes.npz", w=w, shape=shape, push=drive(m, shape), at=m["at"], weights=m["weights"], mass=m["mass"], node_ids=m["node_ids"], node_size=m["node_size"], low=m["low"], h=m["h"])
