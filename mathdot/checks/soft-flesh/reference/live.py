"""What the game does each frame, in Python: the few vibrations of each part, set off by the bones. And how close that comes to real tissue physics.

python live.py woman.glb WORK [clips]
"""
import sys
from pathlib import Path
import numpy as np
from compare import CELL, Glb, bones, fill, skinning, tets, tissue, CLIPS, FPS
from modes import LAG
from ritz import PARTS, load, part_modes

G0 = np.array([0, -9.81, 0])


def weights_at(m, points):
	"""The eight coarse nodes around each point and their shares."""
	size, low, h = m["node_size"], m["low"], m["h"]
	c = points / h - low
	b = np.clip(np.floor(c).astype(int), 0, size - 2)
	f = c - b
	which, share = np.zeros((len(points), 8), int), np.zeros((len(points), 8))
	flat = {v: i for i, v in enumerate(m["node_ids"])}
	for k in range(8):
		d = np.array([k >> 2 & 1, k >> 1 & 1, k & 1])
		n = b + d
		ids = (n[:, 0] * size[1] + n[:, 1]) * size[2] + n[:, 2]
		at = np.searchsorted(m["node_ids"], ids).clip(0, len(m["node_ids"]) - 1)
		there = m["node_ids"][at] == ids
		which[:, k] = at
		share[:, k] = np.prod(np.where(d, f, 1 - f), 1) * there
	return which, share / np.maximum(share.sum(1, keepdims=True), 1e-9)


def play(w, push, skin, dt):
	"""Amounts of the vibrations over time. skin[frame, bone, 3, 4] are the bones' matrices, dt the time between frames."""
	n = len(w)
	q, v = np.zeros(n), np.zeros(n)
	damp = np.minimum(w * LAG / 2, 0.95)
	wd = w * np.sqrt(1 - damp**2)
	e, c, s = np.exp(-damp * w * dt), np.cos(wd * dt), np.sin(wd * dt)
	speed = np.zeros_like(skin[0])
	out = [q]
	rest = np.einsum("kbij->kbj", push[:, :, 3:4])  # Straight pushes only: gravity.
	for f in range(1, len(skin)):
		new = (skin[f] - skin[f - 1]) / dt
		turn = skin[f][:, :, :3]
		kick = np.einsum("bji,bjk->bik", turn, new - speed)  # In the rest space of each bone.
		speed = new
		v = v - np.einsum("kbij,bji->k", push, kick)
		pull = np.einsum("bji,j->bi", turn, G0) - G0
		still = np.einsum("kbj,bj->k", rest, pull) / w**2
		x = q - still
		q = still + e * (x * (c + damp * w / wd * s) + v * s / wd)
		v = e * (v * (c - damp * w / wd * s) - x * w**2 / wd * s)
		out.append(q)
	return np.array(out)


if __name__ == "__main__":
	keep = 8
	g, body, core, stiff, m = load(sys.argv[1])
	cache = Path(sys.argv[2]) / "ritz.npz"
	if cache.exists():
		z = np.load(cache)
		w, shape, push, score, part = [z[k] for k in ("w", "shape", "push", "score", "part")]
	else:
		w, shape, push, score, part = part_modes(m, g.names, g.heads, 16)
		np.savez(cache, w=w, shape=shape, push=push, score=score, part=part)
	fine = fill(g, cell_size=CELL)
	n = tets(fine, *bones(g, fine))
	size = n["size"]
	# Points on the surface: corners of cells in the shell that move.
	shell = fine["where"][fine["shell"]]
	ids = np.unique(np.concatenate([((shell[:, 0] + i) * size[1] + shell[:, 1] + j) * size[2] + shell[:, 2] + k for i in (0, 1) for j in (0, 1) for k in (0, 1)]))
	show = np.searchsorted(n["ids"], ids)
	show = show[~n["fixed"][show]]
	which, share = weights_at(m, n["at"][show])
	local = np.einsum("knia,ni->kna", shape[:, which], share)
	where = np.array([next((i for i, p in enumerate(PARTS) if g.names[b] in p), -1) for b in n["weights"][show].argmax(1)])
	for clip in sys.argv[3:] or CLIPS:
		if not (Path(sys.argv[2]) / ("tissue_%s.bin" % clip)).exists():
			continue
		t, skin = skinning(g, clip)
		truth = tissue(g, n, clip, sys.argv[2])[:, show]
		skin = skin[::2]
		truth = np.concatenate([np.zeros_like(truth[:1]), truth])[:len(skin)]
		turned = np.einsum("nb,tbij->tnij", n["weights"][show], skin[:len(truth), :, :, :3], optimize=True)
		truth = np.einsum("tnji,tnj->tni", turned, truth)  # Into the rest space.
		for keep in (3, 5, 8, 16):
			use = np.concatenate([np.flatnonzero(part == p)[np.sort(np.argsort(-score[part == p])[:keep])] for p in range(len(PARTS))])
			q = play(w[use], push[use], skin, 2 / FPS)[:len(truth)]
			u = np.einsum("tk,kna->tna", q, local[use], optimize=True)
			far = lambda a: np.sqrt((a**2).sum(2).mean())
			fit = (u * truth).sum() / (u * u).sum()
			print("%-8s %2d a part: real %.2f mm on average, most %.0f. Left over %.0f %%. Live/real size %.2f, alike %.2f, best scale %.2f" % (clip, keep, far(truth) * 1000, np.linalg.norm(truth, axis=2).max() * 1000,
				100 * far(u - truth) / far(truth), far(u) / far(truth), (u * truth).sum() / np.sqrt((u**2).sum() * (truth**2).sum()), fit))
		for p, names in enumerate(PARTS):
			i = where == p
			if i.any() and far(truth[:, i]) > 0.0005:
				print("   %-14s real %.2f mm, most %3.0f, left over %3.0f %%, size %.2f, alike %.2f" % (names[0], far(truth[:, i]) * 1000, np.linalg.norm(truth[:, i], axis=2).max() * 1000, 100 * far((u - truth)[:, i]) / far(truth[:, i]),
					far(u[:, i]) / far(truth[:, i]), (u[:, i] * truth[:, i]).sum() / np.sqrt((u[:, i]**2).sum() * (truth[:, i]**2).sum())))
