"""Generate float32-geometry surface-flow reference from independent FEM oracle."""
import json
import sys
import numpy as np
from check import ico, independent, rk

v, f = ico(3)
v0 = v.copy()
v *= 1 + .18 * (v[:, 0] * v[:, 1])[:, None] + .12 * (v[:, 2] ** 3)[:, None]
v *= np.array([1., 1.4, .9])
# Match default Godot Vector3 precision; spin and solver are float64.
v = v.astype(np.float32).astype(np.float64)
rng = np.random.default_rng(134)
w = sum(rng.choice([-1, 1]) * 8 * np.exp(-np.sum((v0-v0[rng.integers(len(v0))])**2, axis=1)/(2*.12**2)) for _ in range(14))
wref, m, solve, velocity, rate = independent(v, f, w)
ed, ec = v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]
altitude = (np.linalg.norm(np.cross(ed, ec), axis=1)/np.maximum.reduce([np.linalg.norm(ed, axis=1), np.linalg.norm(ec, axis=1), np.linalg.norm(ed-ec, axis=1)])).min()
dt = .08 * altitude / np.linalg.norm(velocity(solve(wref)), axis=1).max()
out = rk(wref, rate, dt, dt/2, 1000)
result = dict(vertices=v.tolist(), faces=f.ravel().tolist(), spin=w.tolist(), dt=dt, expected=out.tolist(), mass=m.tolist(), expected_enstrophy_ratio=float(np.sum(m*out*out)/np.sum(m*wref*wref)))
with open(sys.argv[1], 'w') as file:
    json.dump(result, file)
