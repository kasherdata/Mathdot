"""The movements of the test figure, as functions of time. Used by add_motions.py and by the comparison with real tissue physics."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R

FPS = 120
SIDES = (("Left", 1.0), ("Right", -1.0))


def curve(keys):
	"""Keys as (time, value or vector), joined smoothly without overshoot."""
	t = [k[0] for k in keys]
	v = np.array([np.atleast_1d(k[1]) for k in keys], float)
	p = PchipInterpolator(t, v, axis=0)
	return lambda x: p(np.clip(x, t[0], t[-1]))


def between(a, b):
	"""The shortest turn from direction a to direction b, for many at a time."""
	a, b = a / np.linalg.norm(a, axis=-1, keepdims=True), b / np.linalg.norm(b, axis=-1, keepdims=True)
	c = np.cross(a, b)
	q = np.concatenate([c, 1 + np.sum(a * b, -1, keepdims=True)], -1)
	return R.from_quat(q / np.linalg.norm(q, axis=-1, keepdims=True))


HANG_U, HANG_F = [0.28, -1, 0.02], [0.18, -1, 0.22]  # Upper arm and forearm of the left arm at rest. The right one is mirrored.


def shake():
	"""Holds one arm out and shakes it, four times a second, then lets go."""
	on = curve([(0, 0), (0.7, 0), (0.95, 1), (2.3, 1), (2.45, 0), (4, 0)])
	wave = lambda t: np.sin(2 * np.pi * 4.2 * t[:, None]) * on(t)
	raised = curve([(0, 0), (0.6, 1), (2.9, 1), (3.5, 0), (4, 0)])
	def pose(t):
		k, w = raised(t), wave(t)
		u = (1 - k) * np.array(HANG_U) + k * np.array([1, 0.12, 0.25]) + w * np.array([0, 0.30, 0.12])
		f = (1 - k) * np.array(HANG_F) + k * np.array([0.75, 0.55, 0.45]) + w * np.array([-0.1, -0.30, 0.2])
		return {"arm Left": (u, f), "lean": np.concatenate([w * 0.01, 0 * w, -0.04 * k + 0.012 * w], 1)}
	return 4.0, pose


def gesture():
	"""Talks with both hands: up, a hard chop down, then flung apart."""
	u = curve([(0, HANG_U), (0.45, [0.35, -0.75, 0.6]), (0.75, [0.35, -0.6, 0.7]), (0.92, [0.38, -0.95, 0.35]), (1.35, [0.38, -0.95, 0.35]),
		(1.6, [0.25, -0.7, 0.7]), (1.82, [0.95, -0.45, 0.2]), (2.6, [0.9, -0.5, 0.2]), (3.3, HANG_U), (4, HANG_U)])
	f = curve([(0, HANG_F), (0.45, [-0.1, 0.55, 0.9]), (0.75, [-0.1, 0.75, 0.75]), (0.92, [0.02, -0.25, 1]), (1.35, [0.02, -0.2, 1]),
		(1.6, [-0.65, 0.25, 0.75]), (1.82, [0.95, 0.25, 0.5]), (2.6, [0.85, 0.25, 0.6]), (3.3, HANG_F), (4, HANG_F)])
	turn = curve([(0, 0), (0.75, 0.06), (0.92, -0.05), (1.6, 0.05), (1.82, -0.03), (4, 0)])
	bow = curve([(0, 0), (0.75, -0.05), (0.92, 0.09), (1.35, 0.07), (1.6, 0.05), (1.82, -0.05), (3, 0), (4, 0)])
	return 4.0, lambda t: {"arm Left": (u(t), f(t)), "arm Right": (u(t - 0.012), f(t - 0.012)),
		"lean": np.concatenate([bow(t), turn(t), 0 * turn(t)], 1)}


def stomp():
	"""Lifts a foot and brings it down hard, twice."""
	up = curve([(0, 0), (0.35, 0), (0.75, 0.3), (0.9, 0.3), (1.05, 0), (1.9, 0), (2.25, 0.34), (2.4, 0.34), (2.55, 0), (4, 0)])
	hip = curve([(0, 0), (0.35, 0), (0.75, 0.0), (0.93, 0.012), (1.06, -0.035), (1.25, -0.012), (1.9, 0), (2.25, 0), (2.43, 0.014), (2.56, -0.04), (2.8, -0.012), (3.4, 0), (4, 0)])
	side = curve([(0, 0), (0.35, 0.055), (0.93, 0.06), (1.06, 0.03), (1.6, 0.055), (2.43, 0.06), (2.56, 0.03), (3.2, 0), (4, 0)])
	def pose(t):
		z = 0 * up(t)
		return {"foot Right": np.concatenate([z, up(t), up(t) * 0.45], 1), "hips": np.concatenate([side(t), hip(t), z], 1),
			"lean": np.concatenate([up(t) * 0.1, z, z], 1)}
	return 4.0, pose


def stop():
	"""Hurries forward and stops dead."""
	way = curve([(0, -2.9), (0.25, -2.75), (0.5, -2.1), (0.8, -1.2), (1.1, -0.35), (1.24, -0.04), (1.32, 0), (3, 0)])
	bow = curve([(0, 0.05), (0.4, 0.13), (1.05, 0.08), (1.22, -0.07), (1.45, 0.08), (1.9, 0), (3, 0)])
	hip = curve([(0, -0.03), (0.35, -0.015), (0.5, -0.05), (0.66, -0.015), (0.8, -0.05), (0.95, -0.015), (1.1, -0.045), (1.24, -0.06), (1.4, -0.075), (1.9, 0), (3, 0)])
	# Where each foot stands along the way. In between it flies.
	left = curve([(0, -2.9), (0.2, -2.9), (0.5, -1.75), (0.66, -1.75), (0.98, -0.25), (1.05, -0.12), (1.12, 0.06), (3, 0.06)])
	right = curve([(0, -2.75), (0.36, -2.75), (0.8, -0.8), (0.97, -0.8), (1.24, 0.0), (3, 0.0)])
	lift_l = curve([(0, 0), (0.2, 0), (0.35, 0.13), (0.5, 0), (0.66, 0), (0.88, 0.13), (1.12, 0), (3, 0)])
	lift_r = curve([(0, 0), (0.36, 0), (0.58, 0.14), (0.8, 0), (0.97, 0), (1.12, 0.09), (1.24, 0), (3, 0)])
	swing = curve([(0, 0), (0.25, 0.3), (0.5, -0.35), (0.8, 0.35), (1.08, -0.35), (1.3, 0.12), (1.6, 0), (3, 0)])
	def pose(t):
		s, z = swing(t), way(t)
		o = np.zeros_like(s)
		arm = lambda k: (np.array(HANG_U) + k * np.array([0, 0, 1]), np.array(HANG_F) + np.array([-0.1, 0.35, 0.5]) + k * np.array([0, 0.3, 0.7]))
		return {"root": np.concatenate([o, o, z], 1), "hips": np.concatenate([o, hip(t), o], 1), "lean": np.concatenate([bow(t), -0.25 * s, o], 1),
			"foot Left": np.concatenate([o, lift_l(t), left(t) - z], 1), "foot Right": np.concatenate([o, lift_r(t), right(t) - z], 1),
			"arm Left": arm(s), "arm Right": arm(-s)}
	return 3.0, pose


def lean():
	"""Leans on a table with both forearms, puts weight on them, and gets up."""
	k = curve([(0, 0), (0.3, 0), (1.1, 1), (3.0, 1), (3.7, 0), (4, 0)])
	press = curve([(0, 0), (1.1, 0), (1.5, 1), (1.9, 0.35), (2.3, 1), (2.9, 0), (4, 0)])
	def pose(t):
		o, w = 0 * k(t), k(t)
		down = 0.026 - 0.018 * press(t)  # Of the bones over the table's top.
		def arm(side):
			elbow = np.concatenate([o + 0.2 + 0.03 * w, TABLE + down + 0.012, o + 0.33], 1)
			hand = np.concatenate([o + 0.09, TABLE + down + 0.004, o + 0.52], 1)
			return elbow, hand, w
		return {"reach Left": arm(1), "reach Right": arm(-1), "lean": np.concatenate([w * 0.55 + 0.03 * press(t), o, o], 1),
			"hips": np.concatenate([o, -0.09 * w, -0.13 * w], 1)}
	return 4.0, pose


def press():
	"""One forearm is held out. The other hand takes hold of it with the other hand, squeezes twice, and lets go."""
	# How far the hand is from the skin of the unpressed arm, in meters. Below zero it presses.
	gap = curve([(0, 0.07), (0.3, 0.07), (0.7, 0.002), (0.85, 0.0), (1.15, -0.013), (1.6, -0.013), (1.85, -0.001), (2.15, -0.013), (2.6, -0.013), (2.85, 0.0), (3.3, 0.07), (4, 0.07)])
	def pose(t):
		o = np.zeros((len(t), 1))
		w = o + 1
		elbow = np.concatenate([o + 0.32, o + 0.95, o + 0.16], 1)
		hand = np.concatenate([o + 0.07, o + 1.06, o + 0.36], 1)
		return {"reach Left": (elbow, hand, w), "grip Right": (gap(t)[:, 0], w), "lean": np.concatenate([w * 0.06, -0.05 * w, o], 1)}
	return 4.0, pose


def sit():
	"""Drops onto a stool and gets up."""
	k = curve([(0, 0), (0.3, 0), (0.95, 0.93), (1.06, 1.0), (1.25, 0.975), (1.5, 0.985), (3.0, 0.985), (3.7, 0), (4, 0)])
	bow = curve([(0, 0), (0.3, 0.05), (0.75, 0.5), (1.1, 0.22), (1.6, 0.08), (2.8, 0.1), (3.2, 0.5), (3.7, 0), (4, 0)])
	def pose(t):
		o, w = 0 * k(t), k(t)
		return {"hips": np.concatenate([o, w * (STOOL + 0.083 - 0.833), -0.33 * np.sqrt(np.maximum(w, 0))], 1), "lean": np.concatenate([bow(t), o, o], 1),
			"arm Left": (np.array(HANG_U) + w * np.array([0.05, 0, 0.35]), np.array(HANG_F) + w * np.array([-0.25, 0.55, 0.9]))
			, "arm Right": (np.array(HANG_U) + w * np.array([0.05, 0, 0.35]), np.array(HANG_F) + w * np.array([-0.25, 0.55, 0.9]))}
	return 4.0, pose


def gait(length, steps, rise, lift, stride, swing, bow, bent):
	"""In place, like on a treadmill: so many steps a second, the trunk going up and down by rise (meters, top to bottom)."""
	on = curve([(0, 0), (0.25, 0), (0.9, 1), (length - 0.9, 1), (length - 0.3, 0), (length, 0)])
	def pose(t):
		k, o = on(t), 0 * on(t)
		turns = np.pi * steps * t[:, None]  # Of a whole stride: two steps.
		def foot(way):
			# On the ground for the half of the stride in which the foot goes back.
			return np.concatenate([o, k * lift * np.maximum(way * np.cos(turns), 0) ** 1.5, k * stride * way * np.sin(turns)], 1)
		def arm(way):
			back = -way * np.sin(turns) * k * swing
			return np.array(HANG_U) + back * np.array([0, 0, 1]), np.array(HANG_F) + bent * k * np.array([-0.1, 1.0, 0.9]) + back * np.array([0, 0.5, 1])
		# A walker is highest over the standing foot, a runner lowest.
		height = k * rise * 0.5 * (-np.cos(2 * turns) if bent > 0.5 else np.cos(2 * turns)) - k * (0.012 + rise * 0.5)
		return {"hips": np.concatenate([k * 0.012 * np.cos(turns), height, o], 1), "lean": np.concatenate([k * bow, k * -0.07 * np.sin(turns), o], 1),
			"foot Left": foot(1), "foot Right": foot(-1), "arm Left": arm(1), "arm Right": arm(-1)}
	return length, pose


def walk():
	"""Walks in place at a brisk pace."""
	return gait(4.0, 1.9, 0.040, 0.07, 0.24, 0.42, 0.04, 0.1)


def run():
	"""Runs in place, at the step rate and rise of a jog of about 3 meters a second. For comparison with measured runners."""
	return gait(4.0, 2.7, 0.085, 0.16, 0.25, 0.55, 0.1, 0.9)


def bow():
	"""Bends forward with hanging arms, waits, and straightens up."""
	k = curve([(0, 0), (0.3, 0), (1.0, 1), (2.0, 1), (2.6, 0), (4, 0)])
	def pose(t):
		o, w = 0 * k(t), k(t)
		return {"lean": np.concatenate([0.95 * w, o, o], 1), "hips": np.concatenate([o, -0.03 * w, -0.11 * w], 1)}
	return 4.0, pose


def fold():
	"""Folds the arms across the chest, and lets them down again."""
	k = curve([(0, 0), (0.3, 0), (1.1, 1), (2.9, 1), (3.6, 0), (4, 0)])
	def pose(t):
		o, w = 0 * k(t), k(t)
		to = lambda *p: np.tile(p, (len(t), 1)).astype(float)
		# The left forearm lies on the body, the right one in front of it.
		return {"reach Left": (to(0.245, 1.03, 0.10), to(-0.065, 1.095, 0.205), w), "reach Right": (to(0.25, 1.02, 0.12), to(-0.05, 1.10, 0.275), w),
			"lean": np.concatenate([-0.02 * w, o, o], 1)}
	return 4.0, pose


def rest():
	"""Leans forward until the chest rests on a table, stays there, and gets up again."""
	k = curve([(0, 0), (0.3, 0), (1.9, 1), (3.5, 1), (4.7, 0), (5, 0)])
	def pose(t):
		o, w = 0 * k(t), k(t)
		# The hands come from above, and lie flat.
		over = 0.16 * np.clip((1 - w) / 0.5, 0, 1) ** 0.8
		arm = lambda: (np.concatenate([o + 0.36, DESK + 0.055 + over, o + 0.38], 1), np.concatenate([o + 0.19, DESK + 0.040 + over, o + 0.60], 1), np.clip(w * 2.2, 0, 1))
		flat = (np.tile([-0.25, -0.10, 1.0], (len(t), 1)), np.clip(w * 2.2, 0, 1))
		return {"bend": 1.0 * w, "lean": np.concatenate([0.62 * w, o, o], 1), "hips": np.concatenate([o, 0.006 * w, -0.14 * w], 1),
			"reach Left": arm(), "reach Right": arm(), "hand Left": flat, "hand Right": (flat[0] * [-1, 1, 1], flat[1])}
	return 5.0, pose


def curl():
	"""Curls two weights up, holds them, and lets them down slowly."""
	k = curve([(0, 0), (0.5, 0), (1.5, 1), (2.3, 1), (3.6, 0), (4, 0)])
	def pose(t):
		bend = np.radians(12 + 113 * k(t))
		upper, ahead = np.array([0.16, -1, 0.06]), np.array([0.12, 0.06, 1.0])
		return {"arm " + s: (np.tile(upper, (len(t), 1)), np.cos(bend) * upper + np.sin(bend) * ahead) for s in ("Left", "Right")}
	return 4.0, pose


def squat():
	"""Goes down with the arms held out, stays there for a moment, and comes up."""
	k = curve([(0, 0), (0.3, 0), (1.5, 1), (2.0, 1), (3.3, 0), (4, 0)])
	def pose(t):
		o, w = 0 * k(t), k(t)
		arm = (np.array(HANG_U) * (1 - w) + w * np.array([0.2, 0.05, 1]), np.array(HANG_F) * (1 - w) + w * np.array([0.05, 0.1, 1]))
		return {"hips": np.concatenate([o, -0.34 * w, -0.20 * w], 1), "lean": np.concatenate([0.62 * w, o, o], 1), "arm Left": arm, "arm Right": arm}
	return 4.0, pose


TABLE, STOOL, DESK = 0.93, 0.44, 0.772  # Heights of their tops.
CLIPS = {"shake": shake, "gesture": gesture, "stomp": stomp, "stop": stop, "lean": lean, "press": press, "sit": sit}
UPPER = {"walk": walk, "run": run, "stomp": stomp, "stop": stop, "fold": fold, "bow": bow, "rest": rest, "curl": curl, "squat": squat}  # For the figure in the fitted shirt.
ALL = CLIPS | UPPER


class Grip:
	"""A hand that takes hold of the other forearm. It is laid on the real skin of the arm, and each finger closes until it touches."""

	def __init__(self, names, heads, skin, side, gap, k, elbow, arm):
		self.side, self.gap, self.k, self.n = side, gap, k, len(gap)
		i = {b: j for j, b in enumerate(names)}
		other = "Left" if side == "Right" else "Right"
		at, _, tri, bones, weights = skin
		at, tri = at.astype(float), tri.reshape(-1, 3)
		self.elbow, self.arm = elbow, arm
		# Everything is worked out once, in the space of the resting arm that is held.
		start, end = heads[i[other + "LowerArm"]], heads[i[other + "Hand"]]
		share = lambda *b: (weights * np.isin(bones, [i[x] for x in b])).sum(1)
		normal = np.zeros_like(at)
		c = np.cross(at[tri[:, 1]] - at[tri[:, 0]], at[tri[:, 2]] - at[tri[:, 0]])
		for j in range(3):
			np.add.at(normal, tri[:, j], c)
		normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
		held = share(other + "LowerArm", other + "UpperArm", other + "Hand") > 0.7
		tree, q, qn = cKDTree(at[held]), at[held], normal[held]

		def outside(x):
			_, near = tree.query(x, 3)
			return np.einsum("nki,nki->nk", x[:, None] - q[near], qn[near]).mean(1)

		middle = self.arm[self.n // 2].inv()
		f = (end - start) / np.linalg.norm(end - start)
		across = middle.apply([0.95, 0.0, 0.3])
		across -= f * (across @ f)
		across /= np.linalg.norm(across)
		up = np.cross(f, across)
		up *= np.sign(up @ middle.apply([0, 1, 0]))
		joint = lambda b: heads[i[side + b]]
		wrist = joint("Hand")
		d = joint("MiddleProximal") - wrist
		length = np.linalg.norm(d)
		d /= length
		wide = joint("IndexProximal") - joint("LittleProximal")
		palm = np.cross(d, wide)
		palm *= np.sign(palm @ (joint("MiddleDistal") - joint("MiddleProximal") - d * (d @ (joint("MiddleDistal") - joint("MiddleProximal")))))
		palm /= np.linalg.norm(palm)
		frame = lambda a, b: np.stack([a, b, np.cross(a, b)], 1)
		self.hand = R.from_matrix(frame(across, -up) @ frame(d, palm).T)
		axis = np.cross(across, -up)
		palm_skin = at[share(side + "Hand", side + "ThumbMetacarpal") > 0.6] - wrist
		base = start + (end - start) * 0.36 + across * (0.024 - length)
		chains = [(["%s%s%s" % (side, x, y) for y in ("Proximal", "Intermediate", "Distal")], axis, 80) for x in ("Index", "Middle", "Ring", "Little")]
		thumb = self.hand.apply(joint("ThumbDistal") - joint("ThumbProximal"))
		a = np.cross(thumb, -up)
		chains.append(([side + "ThumbProximal", side + "ThumbDistal"], a / np.linalg.norm(a), 50))
		self.gaps = np.array([-0.013, 0.0, 0.07])
		self.places, self.curls, self.axes = [], {b: [] for c in chains for b in c[0]}, {b: c[1] for c in chains for b in c[0]}
		last = {}
		for gap in (0.0, -0.013):
			h = 0.12
			while outside(base + up * h + self.hand.apply(palm_skin)).min() > gap:
				h -= 0.0005
			place = base + up * h
			self.places.insert(0, place)
			for chain, axis, most in chains:
				# Every pose of the finger, by how far it is bent at the knuckle and in each joint after it.
				skins = [at[share(b) > 0.5][::3] - heads[i[b]] for b in chain]
				best = 1e9
				for first in range(-60, 72, 4):
					for more in range(-8, most, 4):
						# Pressing bends a finger only a little further. It must not end up on the other side of the arm.
						if chain[0] in last and max(abs(first - last[chain[0]][0]), abs(more - last[chain[0]][1])) > 16:
							continue
						root, touch = place + self.hand.apply(heads[i[chain[0]]] - wrist), []
						for j, b in enumerate(chain):
							turn = R.from_rotvec(axis * np.radians(first + more * j)) * self.hand
							touch.append(outside(root + turn.apply(skins[j])).min() - gap * 0.6)
							if touch[-1] < -0.003:
								break
							if j + 1 < len(chain):
								root = root + turn.apply(heads[i[chain[j + 1]]] - heads[i[b]])
						if len(touch) < len(chain):
							continue
						near = last.get(chain[0], (0, 15))
						bad = sum(min(x, 0.03) ** 2 for x in touch) + 1e-8 * ((first - near[0]) ** 2 + (more - near[1]) ** 2)
						if bad < best:
							best, found = bad, (first, more)
				last[chain[0]] = found
				for j, b in enumerate(chain):
					self.curls[b].insert(0, found[0] + found[1] * j)
		self.places.append(base + up * (h + 0.082))
		for chain, axis, most in chains:  # A little open, on the way.
			for j, b in enumerate(chain):
				self.curls[b].append(self.curls[b][1] * 0.6 - 8)
		self.start, self.low, self.wrist = start, joint("LowerArm"), wrist

	def between(self, values):
		values = np.array(values, float).reshape(len(self.gaps), -1)
		return np.stack([np.interp(self.gap, self.gaps, v) for v in values.T], 1)

	def reach(self):
		mirror = [1.0 if self.side == "Left" else -1.0, 1, 1]
		wrist = self.elbow + self.arm.apply(self.between(self.places) - self.start)
		return np.tile([0.46, 1.08, 0.12], (self.n, 1)), wrist * mirror, self.k

	def close(self, turn, extra):
		low = turn[self.side + "LowerArm"]
		way = (self.wrist - self.low) / np.linalg.norm(self.wrist - self.low)
		q = (low.inv() * self.arm * self.hand).as_quat()
		q *= np.sign(q[:, 3:])
		twist = 2 * np.arctan2(q[:, :3] @ way, q[:, 3])[:, None]
		turn[self.side + "LowerArm"] = low = low * R.from_rotvec(way * twist * 0.6 * self.k)
		mix = lambda a, b: a * R.from_rotvec((a.inv() * b).as_rotvec() * self.k)
		turn[self.side + "Hand"] = mix(low, self.arm * self.hand)
		for b, angles in self.curls.items():
			extra[b] = mix(turn[self.side + "Hand"], self.arm * R.from_rotvec(self.axes[b] * np.radians(self.between(angles))) * self.hand)


def bake(clip, names, parents, heads, skin=None):
	"""skin is Glb.surfaces()["Skin"], needed when a hand takes hold of an arm. Turns and places of all bones, in the space of the figure: times, rotation matrices [frame, bone, 3, 3], positions [frame, bone, 3]."""
	length, pose_at = ALL[clip]()
	t = np.arange(round(length * FPS) + 1) / FPS
	pose, n, i = pose_at(t), len(t), {b: k for k, b in enumerate(names)}
	extra = {}
	turn = {b: R.identity(n) for b in names}  # In the space of the figure. Every bone rests unturned.
	lean = pose.get("lean", np.zeros((n, 3)))
	for b, share in (("Hips", 0.15), ("Spine", 0.45), ("Chest", 0.75), ("UpperChest", 1.0), ("Neck", 0.7), ("Head", 0.45)):
		turn[b] = R.from_euler("yxz", lean[:, [1, 0, 2]] * share)
		if "bend" in pose:  # At the hips. The head stays up.
			turn[b] = R.from_rotvec(pose["bend"] * {"Neck": 0.75, "Head": 0.45}.get(b, 1.0) * np.array([1.0, 0, 0])) * turn[b]
	place = {"Root": pose.get("root", np.zeros((n, 3)))}
	place["Hips"] = place["Root"] + heads[i["Hips"]] + pose.get("hips", np.zeros((n, 3)))
	for s, sign in SIDES:
		mirror = np.array([sign, 1, 1])
		u, f = pose.get("arm " + s, (np.tile(HANG_U, (n, 1)), np.tile(HANG_F, (n, 1))))
		reaches = pose.get("reach " + s)
		chest, up, low, hand = turn["UpperChest"], heads[i[s + "UpperArm"]], heads[i[s + "LowerArm"]], heads[i[s + "Hand"]]
		turn[s + "Shoulder"] = chest
		if "grip " + s in pose:
			grip = Grip(names, heads, skin, s, *pose["grip " + s], *held)
			reaches = grip.reach()
		if reaches:
			# Elbow and hand go to places in the world. The bones keep their length.
			elbow, wrist, k = reaches
			top = place["Hips"] + turn["Hips"].apply(heads[i["Spine"]] - heads[i["Hips"]])
			for a, b in (("Spine", "Chest"), ("Chest", "UpperChest"), ("UpperChest", s + "UpperArm")):
				top = top + turn[a].apply(heads[i[b]] - heads[i[a]])
			a, b = np.linalg.norm(low - up), np.linalg.norm(hand - low)
			to = wrist * mirror - top
			reach = np.clip(np.linalg.norm(to, axis=1), abs(a - b) * 1.01, (a + b) * 0.9995)[:, None]
			to = to / np.linalg.norm(to, axis=1, keepdims=True)
			pole = elbow * mirror - top
			pole = pole - to * (pole * to).sum(1, keepdims=True)
			pole /= np.linalg.norm(pole, axis=1, keepdims=True)
			x = (a * a - b * b + reach**2) / (2 * reach)
			bend = to * x + pole * np.sqrt(np.maximum(a * a - x * x, 0))
			back = chest.inv()
			u = (1 - k) * u / np.linalg.norm(u, axis=1, keepdims=True) + k * back.apply(bend) * mirror / a
			f = (1 - k) * f / np.linalg.norm(f, axis=1, keepdims=True) + k * back.apply(to * reach - bend) * mirror / b
		turn[s + "UpperArm"] = chest * between(np.tile(low - up, (n, 1)), u * mirror)
		turn[s + "LowerArm"] = chest * between(np.tile(hand - low, (n, 1)), f * mirror)
		turn[s + "Hand"] = turn[s + "LowerArm"]
		if reaches:
			held = top + turn[s + "UpperArm"].apply(low - up), turn[s + "LowerArm"]  # Where this forearm is, for the other hand.
		if "grip " + s in pose:
			grip.close(turn, extra)
		if "hand " + s in pose:
			way, k = pose["hand " + s]
			rest = heads[i[s + "MiddleProximal"]] - hand
			rest = rest / np.linalg.norm(rest)
			now = turn[s + "Hand"].apply(rest)
			turn[s + "Hand"] = between(now, (1 - k) * now + k * way) * turn[s + "Hand"]
		# The leg reaches for the foot's place, with the knee forward.
		hip, knee, foot = heads[i[s + "UpperLeg"]], heads[i[s + "LowerLeg"]], heads[i[s + "Foot"]]
		start = place["Hips"] + turn["Hips"].apply(hip - heads[i["Hips"]])
		goal = place["Root"] + foot + pose.get("foot " + s, np.zeros((n, 3)))
		a, b = np.linalg.norm(knee - hip), np.linalg.norm(foot - knee)
		way = goal - start
		reach = np.minimum(np.linalg.norm(way, axis=1), (a + b) * 0.9995)[:, None]
		way = way / np.linalg.norm(way, axis=1, keepdims=True)
		pole = np.array([0.12 * sign, 0, 1.0])
		pole = pole - way * (way @ pole)[:, None]
		pole /= np.linalg.norm(pole, axis=1, keepdims=True)
		x = (a * a - b * b + reach**2) / (2 * reach)
		bend = way * x + pole * np.sqrt(np.maximum(a * a - x * x, 0))
		turn[s + "UpperLeg"] = between(np.tile(knee - hip, (n, 1)), bend)
		turn[s + "LowerLeg"] = between(np.tile(foot - knee, (n, 1)), way * reach - bend)
	for b in names:
		p = parents[i[b]]
		if b not in place:
			place[b] = place[names[p]] + turn[names[p]].apply(heads[i[b]] - heads[p])
		if p >= 0 and ("Thumb" in b or b.endswith(("Proximal", "Intermediate", "Distal"))):
			turn[b] = extra.get(b, turn[names[p]])
	return t, np.stack([turn[b].as_matrix() for b in names], 1), np.stack([place[b] for b in names], 1)
