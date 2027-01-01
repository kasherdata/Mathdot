"""Builds woman.glb: a clothed adult with a humanoid skeleton, out of MakeHuman's CC0 data.

python build_figure.py MPFB_FOLDER woman.glb      (github.com/makehumancommunity/mpfb2, only data under CC0 is read)
python build_figure.py MPFB_FOLDER woman_fitted.glb fitted    a shirt that follows the body, for the check of the upper body
python build_figure.py MPFB_FOLDER woman_lean.glb lean    a muscular body. The same with heavy. For the check of body_fat
"""
import gzip, json, struct, sys
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull

DATA = Path(sys.argv[1]) / "src/mpfb/data"
OUT = sys.argv[2]
FITTED = "fitted" in sys.argv[3:]
# An adult of about 40: between MakeHuman's "young" (25) and "old" (90), a little heavier than average.
AGE = {"young": 0.78, "old": 0.22}
WEIGHT = {"averageweight": 0.4, "maxweight": 0.6}
MUSCLE = "averagemuscle"
if "lean" in sys.argv[3:]:
	MUSCLE, WEIGHT = "maxmuscle", {"averageweight": 1.0}
if "heavy" in sys.argv[3:]:
	MUSCLE, WEIGHT = "minmuscle", {"maxweight": 1.0}

NAMES = {
	"Root": "Root", "pelvis": "Hips", "spine_01": "Spine", "spine_02": "Chest", "spine_03": "UpperChest",
	"neck_01": "Neck", "head": "Head",
}
for s, side in (("l", "Left"), ("r", "Right")):
	NAMES.update({f"clavicle_{s}": side + "Shoulder", f"upperarm_{s}": side + "UpperArm", f"lowerarm_{s}": side + "LowerArm",
		f"hand_{s}": side + "Hand", f"thigh_{s}": side + "UpperLeg", f"calf_{s}": side + "LowerLeg", f"foot_{s}": side + "Foot",
		f"ball_{s}": side + "Toes"})
	for f, name in (("index", "Index"), ("middle", "Middle"), ("ring", "Ring"), ("pinky", "Little")):
		for i, part in ((1, "Proximal"), (2, "Intermediate"), (3, "Distal")):
			NAMES[f"{f}_0{i}_{s}"] = side + name + part
	for i, part in ((1, "Metacarpal"), (2, "Proximal"), (3, "Distal")):
		NAMES[f"thumb_0{i}_{s}"] = side + "Thumb" + part

points, uvs, groups, group = [], [], {}, ""
for line in open(DATA / "3dobjs/base.obj"):
	w = line.split()
	if not w:
		continue
	if w[0] == "v":
		points.append([float(x) for x in w[1:4]])
	elif w[0] == "vt":
		uvs.append([float(w[1]), 1 - float(w[2])])
	elif w[0] == "g":
		group = w[1]
	elif w[0] == "f":
		groups.setdefault(group, []).append([tuple(int(i) - 1 for i in c.split("/")[:2]) for c in w[1:]])
points, uvs = np.array(points), np.array(uvs)


def target(path, amount):
	for line in gzip.open(DATA / "targets" / path, "rt"):
		w = line.split()
		if len(w) == 4 and w[0] != "#":
			points[int(w[0])] += amount * np.array([float(x) for x in w[1:]])


for age, a in AGE.items():
	target(f"macrodetails/caucasian-female-{age}.target.gz", a)
	for weight, b in WEIGHT.items():
		target(f"macrodetails/universal-female-{age}-{MUSCLE}-{weight}.target.gz", a * b)

points *= 0.1  # MakeHuman counts in decimeters. Its Y is up and Z points forward, as in glTF.
used = np.unique([c[0] for f in groups["body"] for c in f])
points[:, 1] -= points[used, 1].min()
print("height %.2f m, %d points" % (np.ptp(points[used, 1]), len(used)))

# ---- Skeleton

rig = json.load(open(DATA / "rigs/standard/rig.game_engine.json"))
rig = rig.get("bones", rig)


def joint(end):
	if end.get("strategy") == "CUBE":
		ids = np.unique([c[0] for f in groups[end["cube_name"]] for c in f])
		return points[ids].mean(0)
	if end.get("strategy") == "VERTEX":
		return points[end["vertex_index"]]
	if end.get("strategy") == "MEAN":
		return points[end["vertex_indices"]].mean(0)
	raise ValueError(end)


order = []


def add(name):
	if name not in order:
		if rig[name]["parent"]:
			add(rig[name]["parent"])
		order.append(name)


for name in rig:
	add(name)
heads = {n: joint(rig[n]["head"]) for n in order}
heads["Root"] = np.zeros(3)
tails = {n: joint(rig[n]["tail"]) for n in order}
index = {n: i for i, n in enumerate(order)}

weights = np.zeros((len(points), len(order)))
for name, pairs in json.load(open(DATA / "rigs/standard/weights.game_engine.json"))["weights"].items():
	for v, w in pairs:
		weights[v, index[name]] += w

if OUT.endswith(".npz"):
	# Only numbers for the reference physics: the surface that the shirt hides, which no picture shows.
	tri = [(f[0][0], f[i][0], f[i + 1][0]) for f in groups["body"] for i in range(1, len(f) - 1)]
	at = points.copy()
	np.savez_compressed(OUT, points=at, triangles=np.array(tri), weights=weights, names=[NAMES[n] for n in order])
	sys.exit()

# ---- Clothes, cut out of the body and pushed outward


def normals_of(faces, at):
	n = np.zeros_like(at)
	for f in faces:
		p = [c[0] for c in f]
		c = np.cross(at[p[2 % len(p)]] - at[p[0]], at[p[3 % len(p)]] - at[p[1]])
		n[p] += c
	return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def along(name, p):
	a, b = heads[name], tails[name]
	return (p - a) @ (b - a) / ((b - a) @ (b - a))


def neighbors(faces):
	out = {}
	for f in faces:
		p = [c[0] for c in f]
		for i in range(len(p)):
			out.setdefault(p[i], set()).add(p[i - 1])
			out.setdefault(p[i - 1], set()).add(p[i])
	return out


body = groups["body"]
skin_normals = normals_of(body, points)


def garment(inside, thickness, least, rounds):
	faces = [f for f in body if all(inside(c[0]) for c in f)]
	near = neighbors(faces)
	count = {}
	for f in faces:
		p = [c[0] for c in f]
		for i in range(len(p)):
			e = tuple(sorted((p[i], p[i - 1])))
			count[e] = count.get(e, 0) + 1
	hem = {v for e, n in count.items() if n == 1 for v in e}
	at = points + skin_normals * thickness
	for _ in range(rounds):
		moved = at.copy()
		for v, others in near.items():
			ring = [o for o in others if o in hem] if v in hem else list(others)
			if ring:
				moved[v] = 0.5 * at[v] + 0.5 * at[ring].mean(0)
			depth = (moved[v] - points[v]) @ skin_normals[v]
			if depth < least:
				moved[v] += skin_normals[v] * (least - depth)
		at = moved
	return faces, at, hem


main_bone = [order[i] for i in weights.argmax(1)]
TORSO = {"spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "pelvis"}
hip, neck = heads["pelvis"][1], heads["neck_01"][1]


def in_shirt(v):
	b = main_bone[v]
	if b.startswith("upperarm"):
		return along(b, points[v]) < 0.42
	return (b in TORSO or b.startswith("thigh")) and hip - 0.065 < points[v][1] < neck - 0.015


def in_shorts(v):
	b = main_bone[v]
	if b.startswith("thigh"):
		return along(b, points[v]) < 0.62
	return b in ("pelvis", "spine_01") and points[v][1] < hip + 0.06


def in_shoes(v):
	return points[v][1] < 0.085 and main_bone[v][:4] in ("foot", "ball", "calf")


ear = points[np.unique([c[0] for f in groups["helper-l-eye"] for c in f])].mean(0) + [0, 0, -0.075]
crown = points[used, 1].max()


def in_hair(v):
	x, y, z = points[v]
	if main_bone[v] != "head":
		return False
	front = y > crown - 0.06 + 2.2 * x * x
	side = z < ear[2] + 0.045 and y > ear[1] + 0.035
	back = z < ear[2] - 0.035 and y > ear[1] - 0.075
	return front or side or back


# Under the shirt the body is made plainer.
inner = [f for f in body if all(in_shirt(c[0]) for c in f)]
near = neighbors(inner)
rim = {v for v in near if len(near[v]) != len([0 for f in body for c in f if c[0] == v])}
for step in range(16 if FITTED else 40):
	moved = points.copy()
	for v, others in near.items():
		if v not in rim:
			moved[v] += (0.6 if step % 2 == 0 else -0.55) * (points[list(others)].mean(0) - points[v])
	points = moved
skin_normals = normals_of(body, points)



def hang(at, ids):
	"""A loose shirt: it spans hollows from side to side and falls from where the body is widest, instead of clinging."""
	ids = np.array(ids)
	low, high = at[ids, 1].min(), at[ids, 1].max()
	angles, rows = 72, 40
	middle = np.array([0, 0, np.median(at[ids, 2])])
	arm = sum(weights[ids, index[b + s]] for b in ("upperarm_", "clavicle_") for s in "lr")
	torso = ids[arm < 0.5]
	level = low + (np.arange(rows) + 0.5) / rows * (high - low)
	ways = 2 * np.pi * np.arange(angles) / angles
	ray = np.stack([np.cos(ways), np.sin(ways)], 1)
	radius = np.zeros((rows, angles))
	for i, y in enumerate(level):
		near = torso[abs(at[torso, 1] - y) < 0.022]
		if len(near) < 8:
			continue
		hull = ConvexHull((at[near] - middle)[:, [0, 2]])
		with np.errstate(divide="ignore"):
			hit = -hull.equations[:, 2] / (ray @ hull.equations[:, :2].T)
		radius[i] = np.where(hit > 0, hit, np.inf).min(1)
	radius[radius > 1] = 0
	step = level[1] - level[0]
	for i in range(rows - 2, -1, -1):
		radius[i] = np.maximum(radius[i], radius[i + 1] - 0.30 * step)
	for _ in range(14):
		radius = (radius + np.roll(radius, 1, 1) + np.roll(radius, -1, 1)) / 3
		up = np.vstack([radius[1:], radius[-1:]])
		down = np.vstack([radius[:1], radius[:-1]])
		radius = np.where(radius > 0, (radius + np.maximum(up, radius * 0.97) + np.maximum(down, radius * 0.97)) / 3, 0)
	away = (at[ids] - middle)[:, [0, 2]]
	now = np.linalg.norm(away, axis=1)
	angle = np.arctan2(away[:, 1], away[:, 0]) / (2 * np.pi) * angles % angles
	row = np.clip((at[ids, 1] - level[0]) / step, 0, rows - 1.001)
	a, r = angle.astype(int), row.astype(int)
	fa, fr = angle - a, row - r
	want = (radius[r, a] * (1 - fa) + radius[r, (a + 1) % angles] * fa) * (1 - fr) + (radius[r + 1, a] * (1 - fa) + radius[r + 1, (a + 1) % angles] * fa) * fr
	share = np.clip(1 - arm * 2.5, 0, 1) * np.clip((high - 0.07 - at[ids, 1]) / 0.08, 0, 1)
	new = at.copy()
	new[np.ix_(ids, [0, 2])] += away / now[:, None] * (np.maximum(want + 0.003 - now, -0.012 * np.clip((at[ids, 1] - hip - 0.12) / 0.05, 0, 1)) * share)[:, None]
	return new


parts = []
parts.append(("Skin", body, points, None))
for name, inside, thickness, least, rounds in (("Shorts", in_shorts, 0.006, 0.004, 12), ("Shirt", in_shirt, 0.010, 0.008, 30), ("Hair", in_hair, 0.018, 0.008, 25)):
	faces, at, hem = garment(inside, thickness, least, rounds)
	if name == "Hair":  # The edge lies on the skin.
		for v in hem:
			at[v] -= skin_normals[v] * ((at[v] - points[v]) @ skin_normals[v] + 0.001)
	if name == "Shirt":
		loose = hang(at, sorted({c[0] for f in faces for c in f}))
		at = at + (loose - at) * (0.45 if FITTED else 1.0)
		near = neighbors(faces)
		for step in range(24):
			moved = at.copy()
			for v, others in near.items():
				if v not in hem and neck - 0.05 > at[v][1]:
					moved[v] += (0.6 if step % 2 == 0 else -0.55) * (at[list(others)].mean(0) - at[v])
			at = moved
	parts.append((name, faces, at, hem))
shoes, soles = [], []
for side in (1, -1):
	foot = np.array([v for v in used if in_shoes(v) and points[v][0] * side > 0])
	at = points[foot] + skin_normals[foot] * 0.006
	soles.append((foot, at))
	hull = ConvexHull(at)
	for tri, plane in zip(hull.simplices, hull.equations):
		a, b, c = tri
		if np.cross(at[b] - at[a], at[c] - at[a]) @ plane[:3] < 0:
			b, c = c, b
		if plane[1] < 0.9 or at[tri, 1].mean() < 0.075:  # Open at the top, for the ankle.
			shoes.append([(int(foot[i]), 0) for i in (a, b, c)])
at = points.copy()
for foot, moved in soles:
	at[foot] = moved
parts.append(("Shoes", shoes, at, None))
hidden = {v for v in used if in_shoes(v) and points[v][1] < 0.06}
eyes = groups["helper-l-eye"] + groups["helper-r-eye"]
parts.append(("Eyes", eyes, points, None))

# A knot of hair at the back of the head.
first, knot = len(points), []
center = np.array([0, ear[1] + 0.05, points[[v for v in used if main_bone[v] == "head"], 2].min() - 0.028])
for i in range(9):
	for j in range(16):
		a, b = np.pi * i / 8, 2 * np.pi * j / 16
		knot.append(center + np.array([0.036 * np.sin(a) * np.cos(b), 0.036 * np.cos(a), 0.03 * np.sin(a) * np.sin(b)]))
which = [p[0] for p in parts].index("Hair")
hair = parts[which]
points = np.vstack([points, knot])
weights = np.vstack([weights, np.zeros((len(knot), len(order)))])
hair[1].extend([[(first + i * 16 + j, 0), (first + i * 16 + (j + 1) % 16, 0), (first + i * 16 + 16 + (j + 1) % 16, 0), (first + i * 16 + 16 + j, 0)]
	for i in range(8) for j in range(16)])
parts[which] = ("Hair", hair[1], np.vstack([hair[2], knot]), hair[3])

# The colored part of the eye, in front.
eye_points = np.unique([c[0] for f in eyes for c in f])
front = points[eye_points, 2].max()
iris = [f for f in eyes if np.mean([points[c[0]][2] for c in f]) > front - 0.0011]
parts[-1] = ("Eyes", [f for f in eyes if f not in iris], points, None)
parts.append(("Iris", iris, points, None))

# Skin that clothes hide is cut away, except a border, so that nothing can come through.
for name, faces, at, hem in [p for p in parts if p[0] in ("Shorts", "Shirt")]:
	near = neighbors(faces)
	border = set(hem)
	for _ in range(2):
		border |= {o for v in border for o in near[v]}
	if FITTED and name == "Shirt":
		border = set(hem)
	hidden |= set(near) - border
parts[0] = ("Skin", [f for f in body if not all(c[0] in hidden for c in f)], points, None)

COLORS = {"Skin": ([0.80, 0.56, 0.44, 1], 0.55), "Shorts": ([0.05, 0.09, 0.17, 1], 0.9), "Shirt": ([0.30, 0.42, 0.40, 1], 0.92),
	"Shoes": ([0.55, 0.53, 0.5, 1], 0.7), "Eyes": ([0.85, 0.85, 0.85, 1], 0.2), "Hair": ([0.06, 0.03, 0.017, 1], 0.6), "Iris": ([0.03, 0.02, 0.012, 1], 0.15)}

# ---- glTF

blob, views, accessors, meshes = b"", [], [], []


def accessor(array, kind, component, box=False):
	global blob
	blob += b"\0" * (-len(blob) % 4)
	views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": array.nbytes})
	accessors.append({"bufferView": len(views) - 1, "componentType": component, "count": len(array), "type": kind})
	if box:
		accessors[-1].update(min=array.min(0).tolist(), max=array.max(0).tolist())
	blob += array.tobytes()
	return len(accessors) - 1


primitives = {}
for name, faces, at, _ in parts:
	normal = normals_of(body if name == "Skin" else eyes if name == "Iris" else faces, at)
	ids, corner, tri = {}, [], []
	for f in faces:
		c = [ids.setdefault(k, len(ids)) for k in f]
		for i in range(1, len(c) - 1):
			if c[0] != c[i] and c[i] != c[i + 1] and c[0] != c[i + 1]:
				tri += [c[0], c[i], c[i + 1]]
	v, t = np.array(list(ids)).T
	if name in ("Eyes", "Iris", "Hair"):
		w = np.zeros((len(v), len(order)))
		w[:, index["head"]] = 1
	else:
		w = weights[v]
	top = np.argsort(-w, axis=1)[:, :4]
	tw = np.take_along_axis(w, top, 1)
	tw /= tw.sum(1, keepdims=True)
	top[tw == 0] = 0
	primitives[name] = {"attributes": {
		"POSITION": accessor(at[v].astype("<f4"), "VEC3", 5126, True),
		"NORMAL": accessor(normal[v].astype("<f4"), "VEC3", 5126),
		"TEXCOORD_0": accessor(uvs[t].astype("<f4"), "VEC2", 5126),
		"JOINTS_0": accessor(top.astype("<u2"), "VEC4", 5123),
		"WEIGHTS_0": accessor(tw.astype("<f4"), "VEC4", 5126)},
		"indices": accessor(np.array(tri, dtype="<u4"), "SCALAR", 5125), "material": list(COLORS).index(name)}
	print(name, len(v), "points", len(tri) // 3, "triangles")

nodes = []
for n in order:
	parent = rig[n]["parent"]
	at = heads[n] - (heads[parent] if parent else 0)
	nodes.append({"name": NAMES[n], "translation": [float(x) for x in at], "children": [index[c] for c in order if rig[c]["parent"] == n]})
	if not nodes[-1]["children"]:
		del nodes[-1]["children"]
inverse = np.tile(np.eye(4), (len(order), 1, 1))
for n in order:
	inverse[index[n], 3, :3] = -heads[n]
gltf = {"asset": {"version": "2.0", "generator": "build_figure.py, from MakeHuman data (CC0)"}, "scene": 0}
skin = {"inverseBindMatrices": accessor(inverse.astype("<f4").reshape(-1, 16), "MAT4", 5126), "joints": list(range(len(order))), "skeleton": 0}
roots = [0]
for name, p in primitives.items():
	meshes.append({"name": name, "primitives": [p]})
	nodes.append({"name": name, "mesh": len(meshes) - 1, "skin": 0})
	roots.append(len(nodes) - 1)
gltf.update(scenes=[{"nodes": roots}], nodes=nodes, meshes=meshes, skins=[skin], accessors=accessors, bufferViews=views,
	materials=[{"name": n, "pbrMetallicRoughness": {"baseColorFactor": c, "metallicFactor": 0, "roughnessFactor": r}, "doubleSided": n in ("Shirt", "Shorts", "Hair")}
		for n, (c, r) in COLORS.items()], buffers=[{"byteLength": len(blob) + (-len(blob) % 4)}])
blob += b"\0" * (-len(blob) % 4)
text = json.dumps(gltf, separators=(",", ":")).encode()
text += b" " * (-len(text) % 4)
with open(OUT, "wb") as f:
	f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)))
	f.write(struct.pack("<I4s", len(text), b"JSON") + text)
	f.write(struct.pack("<I4s", len(blob), b"BIN\0") + blob)
