"""Reads and writes the little of glTF that these scripts need."""
import json, struct
import numpy as np

KINDS = {5126: "<f4", 5123: "<u2", 5125: "<u4"}
SIZES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
	def __init__(self, path):
		data = open(path, "rb").read()
		size = struct.unpack_from("<I", data, 12)[0]
		self.json = json.loads(data[20:20 + size])
		self.blob = data[28 + size:]
		joints = self.json["skins"][0]["joints"]
		nodes = self.json["nodes"]
		self.names = [nodes[j]["name"] for j in joints]
		self.parents = [next((k for k, p in enumerate(joints) if j in nodes[p].get("children", [])), -1) for j in joints]
		self.heads = -self.read(self.json["skins"][0]["inverseBindMatrices"]).reshape(-1, 4, 4)[:, 3, :3].astype(float)

	def read(self, i):
		a = self.json["accessors"][i]
		v = self.json["bufferViews"][a["bufferView"]]
		n = SIZES[a["type"]]
		out = np.frombuffer(self.blob, KINDS[a["componentType"]], a["count"] * n, v["byteOffset"])
		return out.reshape(-1, n) if n > 1 else out

	def surfaces(self):
		"""name -> points, normals, triangles, bones, weights"""
		out = {}
		for m in self.json["meshes"]:
			p = m["primitives"][0]
			a = p["attributes"]
			out[m["name"]] = tuple(self.read(k) for k in (a["POSITION"], a["NORMAL"], p["indices"], a["JOINTS_0"], a["WEIGHTS_0"]))
		return out

	def add(self, array, kind, box=False):
		array = np.ascontiguousarray(array, "<f4")
		self.blob += b"\0" * (-len(self.blob) % 4)
		self.json["bufferViews"].append({"buffer": 0, "byteOffset": len(self.blob), "byteLength": array.nbytes})
		self.json["accessors"].append({"bufferView": len(self.json["bufferViews"]) - 1, "componentType": 5126, "count": len(array), "type": kind})
		if box:
			self.json["accessors"][-1].update(min=[float(array.min())], max=[float(array.max())])
		self.blob += array.tobytes()
		return len(self.json["accessors"]) - 1

	def save(self, path):
		self.blob += b"\0" * (-len(self.blob) % 4)
		self.json["buffers"] = [{"byteLength": len(self.blob)}]
		text = json.dumps(self.json, separators=(",", ":")).encode()
		text += b" " * (-len(text) % 4)
		with open(path, "wb") as f:
			f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(self.blob)))
			f.write(struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(self.blob), b"BIN\0") + self.blob)
