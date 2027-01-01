"""python chest.py woman_fitted.glb BODY.npz WORK CLIP [MOVES...]    the chest by itself: real tissue physics beside the flesh of the engine

BODY.npz comes from build_figure.py. It is the surface under the shirt, as numbers. With - the flesh fills the shirt, as it does in the engine. MOVES are written by the project:
shot.sh ENGINE figure=woman_fitted show=soft soft=1 clip=CLIP moves=FILE
SHEAR=700 sets the shear stiffness of the soft tissue in pascals, TOUCH=0 leaves the arms out."""
import os, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from compare import Glb, bones, fill, skinning, tets, tissue

CELL = 0.0125
SHEAR = float(os.environ.get("SHEAR", 700))


class Body:
	"""The body under the shirt, in place of the figure's surfaces."""
	def __init__(self, g, path):
		d = np.load(path)
		order = [list(d["names"]).index(n) for n in g.names]
		w = d["weights"][:, order]
		top = np.argsort(-w, axis=1)[:, :8]
		used = np.unique(d["triangles"])
		new = np.zeros(len(w), int)
		new[used] = np.arange(len(used))
		self.names, self.heads, self.parents = g.names, g.heads, g.parents
		self.data = {"Body": (d["points"][used], None, new[d["triangles"]].ravel(), top[used], np.take_along_axis(w, top, 1)[used])}

	def surfaces(self):
		return self.data


def over_ribs(at, head, main):
	"""How far each place lies in front of the ribs, and whether it is at the front. The ribs are the ovals of anatomy.py."""
	trunk = np.isin(main, ["Hips", "Spine", "Chest", "UpperChest"])
	out, front = np.zeros(len(at)), np.zeros(len(at), bool)
	row = np.floor(at[:, 1] / 0.025).astype(int)
	for y in np.unique(row[trunk]):
		here = trunk & (row == y)
		p = at[here]
		half, back = (p[:, 0].max() - p[:, 0].min()) / 2, p[:, 2].min()
		a, b = 0.82 * half, 0.56 * half
		z = back + 0.015 + b
		x, d = p[:, 0], p[:, 2] - z
		r = np.sqrt((x / a) ** 2 + (d / b) ** 2)
		slope = np.sqrt((x / a**2) ** 2 + (d / b**2) ** 2) / np.maximum(r, 1e-6)
		out[here] = (r - 1) / np.maximum(slope, 1e-6)
		front[here] = d > 0
	return out, front


def soft_share(body, g):
	"""1 in glands and fat in front of the ribs, 0 in muscle."""
	names = np.array([n.replace("Left", "").replace("Right", "") for n in g.names])
	main = names[body["weights"].argmax(1)]
	out, front = over_ribs(body["at"], {n: g.heads[i] for i, n in enumerate(g.names)}, main)
	thick = np.maximum(out, 0) + body["depth"]
	s = np.clip((thick - 0.025) / 0.02, 0, 1)
	return s * s * (3 - 2 * s) * front * (main == "UpperChest")


def prepare(path, body_path):
	g = Glb(path)
	g2 = g if body_path == "-" else Body(g, body_path)
	b = fill(g2, cell_size=CELL)
	core, stiff = bones(g2, b)
	share = soft_share(b, g)
	stiff = stiff * (1 - share) + SHEAR * share
	if body_path == "-":
		# The shirt spans the hollow in the middle. The body below is tied to the breastbone.
		out, front = over_ribs(b["at"], None, np.array([n.replace("Left", "").replace("Right", "") for n in g.names])[b["weights"].argmax(1)])
		core |= front & (share > -1) & (abs(b["at"][:, 0]) < 0.013) & (b["at"][:, 1] > 1.06) & (b["at"][:, 1] < 1.3) & (b["depth"] > 0.02)
	keep = (b["at"][:, 1] > 0.92) & (abs(b["at"][:, 0]) < 0.21)  # Only the trunk.
	n = {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == len(keep) else v) for k, v in b.items()}
	return g, n, core[keep], stiff[keep], share[keep]


def surface(g):
	"""Points all over the skin and clothes, and which way is out."""
	out, ways = [], []
	for name, (p, _, tri, _, _) in g.surfaces().items():
		if name in ("Body", "Shirt", "Skin", "Shorts"):
			t = p[tri.reshape(-1, 3)].astype(float)
			c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
			c /= np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-12)
			for a, b in ((1 / 3, 1 / 3), (0.1, 0.1), (0.8, 0.1), (0.1, 0.8), (0.45, 0.45), (0.1, 0.45), (0.45, 0.1)):
				out.append(t[:, 0] * (1 - a - b) + t[:, 1] * a + t[:, 2] * b)
				ways.append(c)
	return np.vstack(out), np.vstack(ways)


def signed(at, skin):
	away, which = cKDTree(skin[0]).query(at)
	return away * np.sign(np.einsum("ij,ij->i", at - skin[0][which], skin[1][which]))


def watch(at, share_points):
	"""The places that are watched: the front of each side."""
	out = []
	for side in (1, -1):
		k = np.where((at[:, 0] * side > 0.055) & (at[:, 0] * side < 0.105) & (at[:, 1] > 1.10) & (at[:, 1] < 1.18))[0]
		out.append(k[np.argsort(-at[k, 2])[:6]])
	return out


def posed(at, weights, skin):
	"""Points of the figure in the world: for each, its turn and where the bones put it."""
	m = np.einsum("nb,bij->nij", weights, skin)
	x = m[:, :, 0] / np.linalg.norm(m[:, :, 0], axis=1, keepdims=True)
	y = m[:, :, 1] - x * np.einsum("ni,ni->n", x, m[:, :, 1])[:, None]
	y /= np.linalg.norm(y, axis=1, keepdims=True)
	return np.stack([x, y, np.cross(x, y)], 2), np.einsum("nij,nj->ni", m[:, :, :3], at) + m[:, :, 3]


def volume(at, u, corners, h):
	"""Of each small cell of the reference grid, after the movement u of its corners, against before."""
	s = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])
	return np.linalg.det(np.eye(3) + np.einsum("cni,nj->cij", u[corners], s) / (4 * h))


def show(argv, g, b, share, clip, skin, at, u):
	"""The same numbers for the reference and for each file of moves."""
	shirt, _, tri, joints, w = g.surfaces()["Shirt"]
	shirt, tri = shirt.astype(float), tri.reshape(-1, 3)
	full = np.zeros((len(shirt), len(g.names)))
	np.add.at(full, (np.arange(len(shirt))[:, None], joints), w)
	full /= full.sum(1, keepdims=True)
	front = (shirt[:, 1] > 1.03) & (shirt[:, 1] < 1.25) & (shirt[:, 2] > 0.05) & (np.abs(shirt[:, 0]) < 0.16)
	chest = b["at"][(b["at"][:, 1] > 1.05) & (b["at"][:, 1] < 1.24) & (b["at"][:, 2] > 0.06) & (share > 0.3) & (b["depth"] > 0.013)]
	corner = (np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) * CELL / 2)
	spots = [np.where((shirt[:, 0] * s > 0.055) & (shirt[:, 0] * s < 0.105) & (shirt[:, 1] > 1.10) & (shirt[:, 1] < 1.18) & (shirt[:, 2] > 0.12))[0] for s in (1, -1)]
	from gap import cage, follow
	first = None
	for name in ["reference"] + argv[5:]:
		points, moves = (at, u) if name == "reference" else cage(name)
		def sample(x):
			if name != "reference":
				return follow(x, points)
			a = (x - points.min(0)) / CELL
			low = np.floor(a + 1e-6)
			which, s = [], []
			tree = cKDTree(points)
			for k in range(8):
				o = np.array([k >> 2 & 1, k >> 1 & 1, k & 1])
				near, i = tree.query(points.min(0) + (low + o) * CELL)
				which.append(i)
				s.append(np.prod(np.where(o, a - low, 1 - a + low), 1) * (near < 1e-3))
			s = np.maximum(np.stack(s, 1), 0) + 1e-9
			return np.stack(which, 1), s / s.sum(1, keepdims=True)
		late = 0 if name == "reference" else -1
		get = lambda ws, t: np.einsum("nk,nki->ni", ws[1], moves[np.clip(round(t * 60) + late, 0, len(moves) - 1)][ws[0]])
		on_shirt, on_cells = sample(shirt), sample((chest[:, None] + corner).reshape(-1, 3))
		tag = name.split("/")[-1][:12]
		def kept(t):
			d = get(on_cells, t).reshape(-1, 8, 3)
			s = np.sign(corner)
			return 100 * np.linalg.det(np.eye(3) + np.einsum("cni,nj->cij", d, s) / (4 * CELL)).mean()
		if clip == "rest":
			from motions import DESK
			for t in (1.6, 2.0, 3.3, 4.9):
				turn, place = posed(shirt, full, skin[min(round(t * 60), len(skin) - 1)])
				stiff = place.copy()
				p = place + np.einsum("nij,nj->ni", turn, get(on_shirt, t))
				over = p[:, 2] > 0.13
				c = tri[(front & over)[tri].all(1)]
				lies = (p[c][:, :, 1] < DESK + 0.003).all(1)
				patch = np.linalg.norm(np.cross(p[c[:, 1]] - p[c[:, 0]], p[c[:, 2]] - p[c[:, 0]]), axis=1)[lies].sum() / 2
				k = front & over
				print("%-12s %.1f s: bones would put it %3.0f mm deep, in the table %4.1f mm, lies on %4.0f cm2, wider by %4.1f mm, volume %5.1f %%" % (tag, t, (DESK - stiff[k, 1]).max() * 1000, max((DESK - p[k, 1]).max(), 0) * 1000, patch * 1e4,
					(np.abs(p[k, 0]).max() - np.abs(stiff[k, 0]).max()) * 1000, kept(t)))
			continue
		track = np.stack([np.stack([get((on_shirt[0][k], on_shirt[1][k]), f / 60).mean(0) for f in range(len(skin))]) for k in spots], 1) * 1000
		even = track[60:170]
		text = "%-12s up and down %3.0f mm, aside %3.0f, forward %3.0f, volume %.1f to %.1f %%" % (tag, *np.ptp(even, axis=0).mean(0)[[1, 0, 2]], *(f([kept(t) for t in np.arange(0.3, len(skin) / 60 - 0.1, 0.2)]) for f in (min, max)))
		if first is None:
			first = track
		else:
			best = max(((first[max(0, l):][:len(track) - abs(l)] * track[max(0, -l):][:len(track) - abs(l)]).sum() / np.sqrt((first[max(0, l):][:len(track) - abs(l)] ** 2).sum() * (track[max(0, -l):][:len(track) - abs(l)] ** 2).sum()), -l) for l in range(-8, 9))
			text += ", alike %.2f, %+d ms late, size %.2f" % (best[0], best[1] * 1000 / 60, np.sqrt((track**2).mean() / (first**2).mean()))
		print(clip, text)


if __name__ == "__main__":
	g, b, core, stiff, share = prepare(sys.argv[1], sys.argv[2])
	print("soft tissue on both sides together: %.2f liters, shear stiffness %.0f Pa" % ((share > 0.5).sum() * CELL**3 * 1000, SHEAR))
	n = tets(b, core, stiff)
	clip, work = sys.argv[4], Path(sys.argv[3]) / ("chest_%d" % SHEAR)
	work.mkdir(exist_ok=True)
	if not (work / "tissue").exists():
		(work / "tissue").symlink_to(Path(sys.argv[3]).resolve() / "tissue")
	wall = None
	if clip == "rest":
		# The table. Points at the surface of the cells know how far the skin is from them.
		from motions import DESK
		wall = [0, 1, 0, DESK, 0, 0, 1, 0.13]
		skin_points = surface(g if sys.argv[2] == "-" else Body(g, sys.argv[2]))
		n["outside"] = signed(n["at"], skin_points)
	u = tissue(g, n, clip, work, wall=wall)
	t, skin = skinning(g, clip)
	skin = skin[::2]
	u = np.concatenate([np.zeros_like(u[:1]), u])[:len(skin)]
	np.savez_compressed(work / ("%s.npz" % clip), at=n["at"], u=u.astype("f4"), fixed=n["fixed"])
	show(sys.argv, g, b, share, clip, skin, n["at"], u)
