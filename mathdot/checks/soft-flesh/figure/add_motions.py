"""python add_motions.py woman.glb    puts the movements into the file in place of older ones.
python add_motions.py woman_fitted.glb upper    those for the check of the upper body"""
import sys
import numpy as np
from scipy.spatial.transform import Rotation as R
from glb import Glb
from motions import CLIPS, UPPER, bake

g = Glb(sys.argv[1])
old = [s["input"] for a in g.json.get("animations", []) for s in a["samplers"]]
if old:  # Movements are the last things in the file.
	g.json["accessors"], cut = g.json["accessors"][:min(old)], g.json["accessors"][min(old)]["bufferView"]
	g.blob = g.blob[:g.json["bufferViews"][cut]["byteOffset"]]
	g.json["bufferViews"] = g.json["bufferViews"][:cut]
g.json["animations"] = []
for clip in UPPER if "upper" in sys.argv[2:] else CLIPS:
	t, turn, place = bake(clip, g.names, g.parents, g.heads, g.surfaces()["Skin"])
	t, turn, place = t[::2], turn[::2], place[::2]
	time = g.add(t, "SCALAR", True)
	samplers, channels = [], []
	for i, name in enumerate(g.names):
		p = g.parents[i]
		local = turn[:, i] if p < 0 else np.swapaxes(turn[:, p], 1, 2) @ turn[:, i]
		q = R.from_matrix(local).as_quat()
		for k in range(1, len(q)):
			if q[k] @ q[k - 1] < 0:
				q[k] *= -1
		moves = []
		if np.abs(q - [0, 0, 0, 1]).max() > 1e-5:
			moves.append(("rotation", g.add(q, "VEC4")))
		if name in ("Root", "Hips"):
			at = place[:, i] if p < 0 else np.einsum("tji,tj->ti", turn[:, p], place[:, i] - place[:, p])
			moves.append(("translation", g.add(at, "VEC3")))
		for path, data in moves:
			samplers.append({"input": time, "output": data, "interpolation": "LINEAR"})
			channels.append({"sampler": len(samplers) - 1, "target": {"node": g.json["skins"][0]["joints"][i], "path": path}})
	g.json["animations"].append({"name": clip, "samplers": samplers, "channels": channels})
g.save(sys.argv[1])
