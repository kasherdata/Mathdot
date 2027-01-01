"""Fills a figure with flesh and bones: a grid of small cells, each with its stiffness and whether bone holds it."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent.parent / "figure"))
from glb import Glb

FINE = 0.0125
# Shear stiffness of the soft parts, in pascals: muscle at rest, and fat.
STIFF = {"UpperArm": 1300, "LowerArm": 2400, "UpperLeg": 2800, "LowerLeg": 2600, "Hips": 2400, "Spine": 2600, "Chest": 3500,
	"UpperChest": 1800, "Shoulder": 2800, "Neck": 4000, "Head": 2000}


def part_of(name):
	return name.replace("Left", "").replace("Right", "")


def fill(g, leave_out=("Eyes", "Iris"), cell_size=FINE):
	points, weights = [], []
	for name, (p, n, tri, joints, w) in g.surfaces().items():
		if name in leave_out:
			continue
		full = np.zeros((len(p), len(g.names)))
		np.add.at(full, (np.arange(len(p))[:, None], joints), w)
		# Points all over each triangle, closer together than the cells.
		t = tri.reshape(-1, 3)
		a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
		size = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)))
		for steps in range(1, 9):
			which = (np.ceil(size / (cell_size * 0.45)).clip(1, 8) == steps)
			if not which.any():
				continue
			for i in range(steps + 1):
				for j in range(steps + 1 - i):
					u, v = i / steps, j / steps
					points.append(a[which] * (1 - u - v) + b[which] * u + c[which] * v)
					weights.append(full[t[which, 0]] * (1 - u - v) + full[t[which, 1]] * u + full[t[which, 2]] * v)
	points, weights = np.vstack(points).astype(float), np.vstack(weights)
	low = np.floor(points.min(0) / cell_size).astype(int) - 4
	low -= low % 2
	size = np.ceil(points.max(0) / cell_size).astype(int) + 5 - low
	size += size % 2
	shell = np.zeros(size, bool)
	cell = np.floor(points / cell_size).astype(int) - low
	shell[tuple(cell.T)] = True
	# Air flows in from outside, but not through gaps such as between a shirt and the neck. Then it returns to the surface.
	ball = ndimage.generate_binary_structure(3, 1)
	outside = ndimage.label(~ndimage.binary_dilation(shell, ball, 2))[0]
	air = ndimage.binary_dilation(outside == outside[0, 0, 0], ball, 2, mask=~shell)
	solid = ~air
	depth = ndimage.distance_transform_edt(solid) * cell_size - cell_size * 0.5
	where = np.argwhere(solid)
	at = (where + low + 0.5) * cell_size
	near = cKDTree(points).query(at)[1]
	w = weights[near]
	return dict(low=low, size=size, solid=solid, where=where, at=at, weights=w, depth=depth[solid], shell=shell[solid], cell=cell_size)


def bones(g, body):
	"""Which cells are bone, or lie so close under the skin that they can't move, and how stiff the others are."""
	at, w, depth = body["at"], body["weights"], body["depth"]
	names, head = g.names, {n: g.heads[i] for i, n in enumerate(g.names)}
	total = np.zeros(len(at))
	stiff = np.zeros(len(at))
	for i, n in enumerate(names):
		s = STIFF.get(part_of(n), 20000)
		stiff += w[:, i] * s
		total += w[:, i]
	stiff /= total
	main = np.array([part_of(n) for n in names])[w.argmax(1)]
	core = np.zeros(len(at), bool)

	def segment(a, b):
		t = ((at - a) @ (b - a) / ((b - a) @ (b - a)))
		return t, np.linalg.norm(at - a - np.clip(t, 0, 1)[:, None] * (b - a), axis=1)

	soft_parts = set(STIFF)
	core |= ~np.isin(main, list(soft_parts))
	for s in ("Left", "Right"):
		side = at[:, 0] * head[s + "UpperArm"][0] > 0
		for a, b, radius in (("UpperArm", "LowerArm", 0.016), ("LowerArm", "Hand", 0.02), ("UpperLeg", "LowerLeg", 0.022), ("LowerLeg", "Foot", 0.022)):
			t, r = segment(head[s + a], head[s + b])
			mine = side & (main == a)
			core |= side & np.isin(main, [a, b, "Shoulder", "Hips"]) & (r < radius)
			if a == "LowerArm":
				core |= mine & (t > 0.8) & (depth > 0.004)
			if a == "LowerLeg":
				z = head[s + a][2] + np.clip(t, 0, 1) * (head[s + b][2] - head[s + a][2])
				core |= mine & (((at[:, 2] > z + 0.008) & (depth > 0.004)) | ((t > 0.8) & (depth > 0.004)))
		for joint, radius in (("UpperArm", 0.04), ("LowerArm", 0.032), ("LowerLeg", 0.052)):
			core |= side & (depth > 0.004) & (np.linalg.norm(at - head[s + joint], axis=1) < radius)
	core |= (main == "Shoulder") & (depth > 0.015)
	core |= (main == "Neck") & (segment(head["Neck"], head["Head"])[1] < 0.035)
	# Ribs, spine and hip bones, as ovals that follow the outline of the trunk.
	trunk = np.isin(main, ["Hips", "Spine", "Chest", "UpperChest"])
	row = np.floor(at[:, 1] / 0.025).astype(int)
	for y in np.unique(row[trunk]):
		here = trunk & (row == y)
		p = at[here]
		half, back = (p[:, 0].max() - p[:, 0].min()) / 2, p[:, 2].min()
		height = (y + 0.5) * 0.025
		if height > head["Chest"][1] + 0.05:
			a, b, z = 0.82 * half, 0.56 * half, back + 0.015 + 0.56 * half
		elif height > head["Hips"][1] + 0.06:
			a, b, z = 0.035, 0.03, back + 0.045
		else:
			a, b, z = 0.62 * half, 0.32 * half, back + 0.045 + 0.32 * half
		core[here] |= (p[:, 0] / a) ** 2 + ((p[:, 2] - z) / b) ** 2 < 1
	# The skull lies right under the skin, except in the cheeks and under the chin.
	x = np.abs(at[:, 0])
	top = at[main == "Head"][:, 1].max()
	up = (at[:, 1] - head["Head"][1]) / (top - head["Head"][1])
	cheek = (up > -0.1) & (up < 0.42) & (x > 0.02) & (at[:, 2] > head["Head"][2])
	core |= (main == "Head") & (depth > np.where(cheek, 0.024, 0.008))
	core |= (main == "Head") & (x < 0.02) & (depth > 0.004)
	return core, stiff


if __name__ == "__main__":
	import matplotlib
	matplotlib.use("Agg")
	import matplotlib.pyplot as plt
	g = Glb(sys.argv[1])
	b = fill(g)
	core, stiff = bones(g, b)
	print("cells", len(core), "liters %.1f" % (len(core) * FINE**3 * 1000), "bone %.2f" % core.mean())
	fig, axes = plt.subplots(1, 6, figsize=(20, 8))
	cuts = [("front", 2, 0.03), ("side", 0, 0.07), ("middle", 0, 0.0), ("high", 1, 1.2), ("belly", 1, 1.0), ("thigh", 1, 0.62)]
	for ax, (title, axis, place) in zip(axes, cuts):
		c = np.abs(b["at"][:, axis] - place) < FINE / 2 + 1e-6
		k = [i for i in range(3) if i != axis]
		if axis == 0:
			k = [2, 1]
		ax.scatter(b["at"][c][:, k[0]], b["at"][c][:, k[1]], c=np.where(core[c], 0, stiff[c]), s=5, cmap="nipy_spectral", vmin=0, vmax=9000)
		ax.set_aspect("equal"); ax.set_title(title)
	plt.savefig(sys.argv[2], dpi=60)
