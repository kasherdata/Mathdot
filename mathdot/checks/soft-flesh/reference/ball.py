"""python ball.py WORK [MOVES...]    a soft half ball that is pressed against a glass plate: real tissue physics beside the flesh of the engine

MOVES are written by the project: shot.sh ENGINE figure=ball fine=0.0084 moves=FILE
SHEAR=700 sets the shear stiffness in pascals, SQUEEZE=50 the resistance to a change of volume against it (Poisson ratio 0.49)."""
import os, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from gap import cage, follow

RADIUS, FPS = 0.065, 120
SHEAR, SQUEEZE = float(os.environ.get("SHEAR", 700)), float(os.environ.get("SQUEEZE", 50))


def plate(t):
	"""Distance of the glass from the flat back of the half ball, as in project/ball.gd."""
	s = lambda a, b: np.clip((t - a) / (b - a), 0, 1)
	e = lambda x: x * x * (3 - 2 * x)
	return 0.067 - 0.027 * (e(s(0.3, 2.0)) - e(s(3.0, 4.2)))


def mesh(size):
	"""A half ball out of tetrahedra, from Gmsh (pip install gmsh)."""
	import gmsh
	gmsh.initialize()
	gmsh.option.setNumber("General.Terminal", 0)
	gmsh.model.occ.addSphere(0, 0, 0, RADIUS, angle1=0)
	gmsh.model.occ.synchronize()
	gmsh.option.setNumber("Mesh.MeshSizeMax", size)
	gmsh.option.setNumber("Mesh.MeshSizeMin", size)
	gmsh.option.setNumber("Mesh.OptimizeNetgen", 1)
	gmsh.model.mesh.generate(3)
	ids, at, _ = gmsh.model.mesh.getNodes()
	tet = np.searchsorted(np.sort(ids), gmsh.model.mesh.getElementsByType(4)[1]).reshape(-1, 4)
	p = at.reshape(-1, 3)[np.argsort(ids)]
	gmsh.finalize()
	return p, tet, p[:, 2] < 1e-6


def truth(work, n=0.006, per=100):
	name = Path(work) / ("ball_%d_%d_%g" % (SHEAR, SQUEEZE, n * 1000))
	p, tet, fixed = mesh(n)
	if not Path(str(name) + ".bin").exists():
		frames = int(5.0 * FPS) + 2
		m = np.tile(np.eye(3, 4), (frames, 1, 1, 1))
		wall = np.zeros((frames, 8))
		wall[:, 2], wall[:, 3], wall[:, 7] = -1, -plate(np.arange(frames) / FPS), -1
		with open(str(name) + ".in", "wb") as f:
			np.array([len(p), len(tet), 1, frames, 2, per, 1, 0], "<i4").tofile(f)
			np.array([1 / FPS, SQUEEZE, 0.012, 1000], "<f4").tofile(f)
			w = np.zeros((len(p), 4)); w[:, 0] = 1
			for a, k in ((p, "<f4"), (fixed, "<i4"), (w * 0, "<i4"), (tet, "<i4"), (w, "<f4"), (np.full(len(tet), SHEAR), "<f4"), (np.ones(len(tet)), "<f4"), (m, "<f4"), (wall, "<f4")):
				np.ascontiguousarray(a, k).tofile(f)
		subprocess.run([Path(work) / "tissue", str(name) + ".in", str(name) + ".bin"], check=True)
	return p, np.fromfile(str(name) + ".bin", "<f4").reshape(-1, len(p), 3)


def dome(rings=48, around=96):
	"""The skin of the half ball: points, and triangles that are closed by the flat back."""
	a = np.linspace(0, np.pi / 2, rings + 1)[:, None]
	b = np.linspace(0, 2 * np.pi, around, endpoint=False)[None]
	p = RADIUS * np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a) * np.ones_like(b)], -1)
	i, j = np.meshgrid(np.arange(rings), np.arange(around), indexing="ij")
	q = lambda r, s: (r * around + s % around).ravel()
	return p.reshape(-1, 3), np.concatenate([np.stack([q(i, j), q(i + 1, j), q(i + 1, j + 1)], 1), np.stack([q(i, j), q(i + 1, j + 1), q(i, j + 1)], 1)])


def measure(p, tri, z):
	"""Radius of the contact patch, widest place, volume in front of the back, deepest place in the glass. Meters and cubic meters."""
	a, b, c = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]
	n = np.cross(b - a, c - a) * 0.5
	volume = (np.einsum("ij,ij->i", a, np.cross(b, c)) / 6).sum()
	touch = (np.maximum(np.maximum(a[:, 2], b[:, 2]), c[:, 2]) > z - 0.001)
	return np.sqrt(max(n[touch][:, 2].sum(), 0) / np.pi), np.linalg.norm(p[:, :2], axis=1).max(), volume, max(p[:, 2].max() - z, 0), np.ptp(p[p[:, 2] > z - 0.001][:, 2]) if touch.any() else 0


if __name__ == "__main__":
	from scipy.interpolate import LinearNDInterpolator
	from scipy.spatial import cKDTree
	skin, tri = dome()
	rest = measure(skin, tri, 1)
	p, u = truth(sys.argv[1])
	near, which = cKDTree(p).query(skin, 4)
	share = 1 / np.maximum(near, 1e-5) ** 2
	share /= share.sum(1, keepdims=True)
	print("%-10s %5s %7s %8s %7s %6s %9s" % ("", "time", "pressed", "patch", "widest", "volume", "in glass"))
	for name in ["reference"] + sys.argv[2:]:
		if name != "reference":
			points, moves = cage(name)
			w, s = follow(skin.astype(float), points)
		for t in (1.0, 1.4, 2.0, 2.9, 4.0, 4.9):
			if name == "reference":
				at = skin + np.einsum("nk,nki->ni", share, u[round(t * 60) - 1][which])
			else:
				at = skin + np.einsum("nk,nki->ni", s, moves[min(round(t * 60) - 1, len(moves) - 1)][w])
			m = measure(at, tri, plate(t))
			print("%-10s %4.1fs %5.1fmm %6.1fmm %+5.1fmm %5.1f%% %6.1fmm" % (name.split("/")[-1][:10], t, (RADIUS - plate(t)) * 1000, m[0] * 1000, (m[1] - RADIUS) * 1000, 100 * m[2] / rest[2], m[3] * 1000))
