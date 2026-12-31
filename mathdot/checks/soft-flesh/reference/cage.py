"""python cage.py woman.glb WORK [clips]    how close the live cage comes to real tissue physics"""
import subprocess, sys, time
from pathlib import Path
import numpy as np
from compare import CELL, CLIPS, FPS, Glb, bones, fill, four, skinning, tets, tissue
from live import weights_at
from modes import DENSITY, HOLD, LAG, SQUEEZE


def make(g, cell):
	body = fill(g, cell_size=cell / 2)
	core, stiff = bones(g, body)
	big, size = body["where"] // 2, body["size"] // 2
	flat = lambda c, s: (c[:, 0] * s[1] + c[:, 1]) * s[2] + c[:, 2]
	cells, which = np.unique(flat(big, size), return_inverse=True)
	part = np.where(body["shell"], 0.5, 1.0)
	full = np.bincount(which, part) / 8
	shear = np.bincount(which, stiff * part) / 8
	held = np.bincount(which, core * stiff * part) / 8
	bw = np.stack([np.bincount(which, w) for w in body["weights"].T], 1)
	bw /= bw.sum(1, keepdims=True)
	c = np.stack([cells // (size[1] * size[2]), cells // size[2] % size[1], cells % size[2]], 1)
	ns = size + 1
	corner = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
	node = np.stack([flat(c + k, ns) for k in corner], 1)
	ids, local = np.unique(node, return_inverse=True)
	local = local.reshape(node.shape)
	n = len(ids)
	add = lambda a: np.bincount(local.ravel(), np.repeat(a, 8), n)
	mass = add(full * DENSITY * cell**3 / 8)
	hold = add(HOLD * held * cell / 8) / mass
	w = np.stack([add(bw[:, i] * full) for i in range(bw.shape[1])], 1)
	w /= w.sum(1, keepdims=True)
	at = (np.stack([ids // (ns[1] * ns[2]), ids // ns[2] % ns[1], ids % ns[2]], 1) + body["low"] // 2) * cell
	return dict(at=at, cell=local, mass=mass, hold=hold, stiff=shear, weights=w, node_ids=ids, node_size=ns, low=body["low"] // 2, h=cell)


def run(m, skin, work, subs, dt=2 / FPS, squeeze=SQUEEZE):
	i, w = four(m["weights"])
	name = Path(work) / "cage.in"
	with open(name, "wb") as f:
		np.array([len(m["at"]), len(m["cell"]), skin.shape[1], len(skin), subs, 0], "<i4").tofile(f)
		np.array([dt, squeeze, LAG, m["h"]], "<f4").tofile(f)
		for a, k in ((m["at"], "<f4"), (i, "<i4"), (m["cell"], "<i4"), (w, "<f4"), (m["mass"], "<f4"), (m["hold"], "<f4"), (m["stiff"], "<f4"), (skin, "<f4")):
			np.ascontiguousarray(a, k).tofile(f)
	subprocess.run([Path(work) / "cage", name, Path(work) / "cage.out"], check=True)
	return np.fromfile(Path(work) / "cage.out", "<f4").reshape(len(skin), -1, 3)


if __name__ == "__main__":
	g = Glb(sys.argv[1])
	fine = fill(g, cell_size=CELL)
	n = tets(fine, *bones(g, fine))
	size = n["size"]
	shell = fine["where"][fine["shell"]]
	ids = np.unique(np.concatenate([((shell[:, 0] + i) * size[1] + shell[:, 1] + j) * size[2] + shell[:, 2] + k for i in (0, 1) for j in (0, 1) for k in (0, 1)]))
	show = np.searchsorted(n["ids"], ids)
	show = show[~n["fixed"][show]]
	far = lambda a: np.sqrt((a**2).sum(2).mean())
	for clip in sys.argv[3:] or CLIPS:
		t, skin = skinning(g, clip)
		truth = tissue(g, n, clip, sys.argv[2])[:, show]
		skin = skin[::2]
		truth = np.concatenate([np.zeros_like(truth[:1]), truth])[:len(skin)]
		truth = np.einsum("tnji,tnj->tni", np.einsum("nb,tbij->tnij", n["weights"][show], skin[:, :, :, :3], optimize=True), truth)
		for cell, subs, squeeze in ((0.025, 24, 15), (0.025, 16, 8), (0.035, 12, 8), (0.05, 8, 8)):
			m = make(g, cell)
			s = time.time()
			u = run(m, skin, sys.argv[2], subs, squeeze=squeeze)
			s = time.time() - s
			which, share = weights_at(m, n["at"][show])
			u = np.einsum("tnia,ni->tna", u[:, which], share)
			print("%-8s cell %.0f mm, %5d cells, %2d steps, squeeze %2d: left over %3.0f %%, size %.2f, alike %.2f, most %.0f of %.0f mm, %.1f s" % (clip, cell * 1000, len(m["cell"]), subs, squeeze, 100 * far(u - truth) / far(truth),
				far(u) / far(truth), (u * truth).sum() / np.sqrt((u**2).sum() * (truth**2).sum()), np.linalg.norm(u, axis=2).max() * 1000, np.linalg.norm(truth, axis=2).max() * 1000, s))
