"""The four movements of the test figure, as functions of time. Used by add_motions.py and by the comparison with real tissue physics."""
import numpy as np
from scipy.interpolate import PchipInterpolator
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
	"""Holds one forearm out and presses the other hand into it, slides a little, and lets go."""
	k = curve([(0, 0), (0.2, 0), (0.9, 1), (3.1, 1), (3.8, 0), (4, 0)])
	deep = curve([(0, 0.10), (1.0, 0.10), (1.35, 0.056), (2.2, 0.050), (2.5, 0.062), (2.75, 0.10), (4, 0.10)])
	slide = curve([(0, 0), (1.4, 0), (1.9, 0.03), (2.3, -0.01), (4, 0)])
	def pose(t):
		o, w = 0 * k(t), k(t)
		elbow = np.concatenate([o + 0.25, o + 1.00, o + 0.21], 1)
		hand = np.concatenate([o + 0.12, o + 1.03, o + 0.43], 1)
		spot = elbow * 0.5 + hand * 0.5
		# The palm lies about 7 cm beyond the wrist, along the other forearm's way.
		way = np.array([0.93, -0.05, 0.36]) / np.linalg.norm([0.93, -0.05, 0.36])
		wrist = spot - way * 0.075 + np.array([0, 1, 0]) * (deep(t) + 0.012) + (hand - elbow) * slide(t) * 3
		other = np.concatenate([o - 0.42, o + 1.12, o + 0.30], 1)
		return {"reach Left": (elbow, hand, w), "reach Right": (other * [-1, 1, 1], wrist * [-1, 1, 1], w), "hand Right": (np.tile(way, (len(t), 1)), w), "lean": np.concatenate([w * 0.06, -0.05 * w, o], 1)}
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


TABLE, STOOL = 0.93, 0.44  # Heights of their tops.
CLIPS = {"shake": shake, "gesture": gesture, "stomp": stomp, "stop": stop, "lean": lean, "press": press, "sit": sit}


def bake(clip, names, parents, heads):
	"""Turns and places of all bones, in the space of the figure: times, rotation matrices [frame, bone, 3, 3], positions [frame, bone, 3]."""
	length, pose_at = CLIPS[clip]()
	t = np.arange(round(length * FPS) + 1) / FPS
	pose, n, i = pose_at(t), len(t), {b: k for k, b in enumerate(names)}
	turn = {b: R.identity(n) for b in names}  # In the space of the figure. Every bone rests unturned.
	lean = pose.get("lean", np.zeros((n, 3)))
	for b, share in (("Hips", 0.15), ("Spine", 0.45), ("Chest", 0.75), ("UpperChest", 1.0), ("Neck", 0.7), ("Head", 0.45)):
		turn[b] = R.from_euler("yxz", lean[:, [1, 0, 2]] * share)
	place = {"Root": pose.get("root", np.zeros((n, 3)))}
	place["Hips"] = place["Root"] + heads[i["Hips"]] + pose.get("hips", np.zeros((n, 3)))
	for s, sign in SIDES:
		mirror = np.array([sign, 1, 1])
		u, f = pose.get("arm " + s, (np.tile(HANG_U, (n, 1)), np.tile(HANG_F, (n, 1))))
		chest, up, low, hand = turn["UpperChest"], heads[i[s + "UpperArm"]], heads[i[s + "LowerArm"]], heads[i[s + "Hand"]]
		turn[s + "Shoulder"] = chest
		if "reach " + s in pose:
			# Elbow and hand go to places in the world. The bones keep their length.
			elbow, wrist, k = pose["reach " + s]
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
			turn[b] = turn[names[p]]
	return t, np.stack([turn[b].as_matrix() for b in names], 1), np.stack([place[b] for b in names], 1)
