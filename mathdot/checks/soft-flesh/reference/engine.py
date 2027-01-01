"""python engine.py woman.glb WORK CLIP MOVES...    how close the engine itself comes to real tissue physics

MOVES are written by the project: shot.sh ENGINE show=soft gravity=1 touch=0 clip=CLIP moves=FILE"""
import sys
import numpy as np
from scipy.spatial import cKDTree
from compare import CELL, Glb, bones, fill, skinning, tets, tissue

g = Glb(sys.argv[1])
fine = fill(g, cell_size=CELL)
n = tets(fine, *bones(g, fine))
size = n["size"]
shell = fine["where"][fine["shell"]]
ids = np.unique(np.concatenate([((shell[:, 0] + i) * size[1] + shell[:, 1] + j) * size[2] + shell[:, 2] + k for i in (0, 1) for j in (0, 1) for k in (0, 1)]))
show = np.searchsorted(n["ids"], ids)
show = show[~n["fixed"][show]]
t, skin = skinning(g, sys.argv[3])
truth = tissue(g, n, sys.argv[3], sys.argv[2])[:, show]
skin = skin[::2]
truth = np.concatenate([np.zeros_like(truth[:1]), truth])[:len(skin)]
truth = np.einsum("tnji,tnj->tni", np.einsum("nb,tbij->tnij", n["weights"][show], skin[:, :, :, :3], optimize=True), truth)
far = lambda a: np.sqrt((a**2).sum(2).mean())
for name in sys.argv[4:]:
	raw = open(name, "rb").read()
	count = int(np.frombuffer(raw[:4], "<u4")[0])
	at = np.frombuffer(raw[4:4 + count * 12], "<f4").reshape(-1, 3)
	u = np.frombuffer(raw[4 + count * 12:], "<f4").reshape(-1, count, 3)
	# Between the cage's points: weights of the eight around, as good as the skin sees it.
	near, which = cKDTree(at).query(n["at"][show], 8)
	h = np.sort(near[:, 0])[len(near) // 2] * 2
	share = 1 / np.maximum(near, 1e-4) ** 2
	share /= share.sum(1, keepdims=True)
	u = np.einsum("tnia,ni->tna", u[:, which], share)
	best = None
	for late in range(-6, 7):
		a = truth[max(0, late):][:len(u) - max(0, -late)]
		b = u[max(0, -late):][:len(a)]
		a = a[:len(b)]
		alike = (a * b).sum() / np.sqrt((a**2).sum() * (b**2).sum())
		if best is None or alike > best[0]:
			best = alike, 100 * far(b - a) / far(a), far(b) / far(a), late
	print("%-20s alike %.2f, left over %3.0f %%, size %.2f, frames apart %d, most %.0f of %.0f mm" % (name.split("/")[-1], *best, np.linalg.norm(u, axis=2).max() * 1000, np.linalg.norm(truth, axis=2).max() * 1000))
