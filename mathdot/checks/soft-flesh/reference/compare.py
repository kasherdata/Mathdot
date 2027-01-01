"""python compare.py woman.glb WORK    runs each movement with real tissue physics and with the few vibrations, and says how far apart they are."""
import subprocess, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent.parent / "figure"))
from anatomy import FINE, Glb, fill, bones
from modes import DENSITY, LAG, SQUEEZE
from motions import CLIPS, FPS, bake


CELL = 0.016


def tets(body, core, stiff):
	size = body["size"] + 1
	flat = lambda c: (c[:, 0] * size[1] + c[:, 1]) * size[2] + c[:, 2]
	c = body["where"]
	corner = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
	node = np.stack([flat(c + k) for k in corner], 1)
	ids, local = np.unique(node, return_inverse=True)
	local = local.reshape(node.shape)
	even = np.array([[0, 3, 5, 6], [1, 0, 3, 5], [2, 0, 3, 6], [4, 0, 5, 6], [7, 3, 5, 6]])
	odd = np.array([[1, 2, 4, 7], [0, 1, 2, 4], [3, 1, 2, 7], [5, 1, 4, 7], [6, 2, 4, 7]])
	alive = ~core
	par = c.sum(1) % 2
	t = np.concatenate([local[alive & (par == 0)][:, even].reshape(-1, 4), local[alive & (par == 1)][:, odd].reshape(-1, 4)])
	k = lambda q: np.concatenate([np.repeat(q[alive & (par == p)], 5) for p in (0, 1)])
	fixed = np.zeros(len(ids), bool)
	fixed[local[core].ravel()] = True
	w = np.zeros((len(ids), body["weights"].shape[1]))
	for i in range(8):
		np.add.at(w, local[:, i], body["weights"])
	w /= w.sum(1, keepdims=True)
	at = (np.stack([ids // (size[1] * size[2]), ids // size[2] % size[1], ids % size[2]], 1) + body["low"]) * body["cell"]
	return dict(at=at, tet=t, fixed=fixed, weights=w, stiff=k(stiff), full=k(np.where(body["shell"], 0.5, 1.0)), ids=ids, size=size)


def four(w):
	top = np.argsort(-w, axis=1)[:, :4]
	v = np.take_along_axis(w, top, 1)
	return top, v / v.sum(1, keepdims=True)


def skinning(g, clip):
	t, turn, place = bake(clip, g.names, g.parents, g.heads)
	m = np.concatenate([turn, (place - np.einsum("tbij,bj->tbi", turn, g.heads))[..., None]], 3)
	return t, m


def tissue(g, n, clip, work, per=30, force=False, wall=None):
	name = Path(work) / ("tissue_%s.bin" % clip)
	if force or not name.exists():
		t, m = skinning(g, clip)
		# A quarter of a second of standing still first.
		still = 30
		m = np.concatenate([np.repeat(m[:1], still, 0), m, m[-1:]])
		i, w = four(n["weights"])
		with open(str(name) + ".in", "wb") as f:
			np.array([len(n["at"]), len(n["tet"]), len(g.names), len(m), 2, per * (1 if wall is None else 2), wall is not None, wall is not None], "<i4").tofile(f)
			np.array([1 / FPS, SQUEEZE if wall is None else 50, LAG, DENSITY], "<f4").tofile(f)
			for a, k in ((n["at"], "<f4"), (n["fixed"], "<i4"), (i, "<i4"), (n["tet"], "<i4"), (w, "<f4"), (n["stiff"], "<f4"), (n["full"], "<f4"), (m, "<f4")):
				np.ascontiguousarray(a, k).tofile(f)
			if wall is not None:
				np.tile(np.array(wall, "<f4"), (len(m), 1)).tofile(f)
				n["outside"].astype("<f4").tofile(f)
		subprocess.run([Path(work) / "tissue", str(name) + ".in", name], check=True)
	return np.fromfile(name, "<f4").reshape(-1, len(n["at"]), 3)[15:]


if __name__ == "__main__":
	g = Glb(sys.argv[1])
	body = fill(g, cell_size=CELL)
	core, stiff = bones(g, body)
	n = tets(body, core, stiff)
	print(len(n["at"]), "points", len(n["tet"]), "tetrahedra")
	for clip in sys.argv[3:] or CLIPS:
		s = time.time()
		u = tissue(g, n, clip, sys.argv[2])
		d = np.linalg.norm(u, axis=2)
		print(clip, u.shape, "most %.1f mm, %.0f s" % (d.max() * 1000, time.time() - s))
