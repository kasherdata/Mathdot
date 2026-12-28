"""Optional uniform-density local convex mesh diagnostic for game asset authoring.

Preserve the source local coordinates. The normalized reference offset is
returned separately from the local centroid offset. Not a physics override.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from power_cells import input_domain, require, Rejected


def _moments(v, tri):
    a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
    w = np.einsum("ni,ni->n", a, np.cross(b, c)) / 6.0
    require(np.all(w >= -1e-14), "reference point is outside an outward convex shell")
    volume = math.fsum(w)
    require(volume > 0 and math.isfinite(volume), "nonpositive normalized volume")
    s = a + b + c
    centroid = np.asarray([math.fsum(w * s[:, i]) / (4.0 * volume) for i in range(3)])
    return volume, centroid, w, (a, b, c, s)


def compute(doc):
    # Reuse the already-validated convex-only, closed oriented shell gate.
    # This deliberately refuses nonconvex and ambiguous coincident/multiple shells.
    v, _, _, hull_vol, origin, scale = input_domain(doc)
    tri = np.asarray(doc["triangles"], dtype=int)
    inside = np.mean(v, axis=0)
    volume, rel_centroid, _, _ = _moments(v - inside, tri)
    require(abs(volume-hull_vol) <= 1e-9 * hull_vol, "tetrahedral and hull volumes disagree")
    center = inside + rel_centroid
    # A second centered integration avoids subtracting far-away second moments.
    v2, residual, w, (a, b, c, s) = _moments(v-center, tri)
    require(abs(v2-volume)<=1e-9*volume and np.linalg.norm(residual)<=1e-9,
            "centered volume or first moment disagrees")
    second = np.empty((3, 3), float)
    for i in range(3):
        for j in range(i, 3):
            acc = w * (s[:, i]*s[:, j] + a[:, i]*a[:, j] + b[:, i]*b[:, j] + c[:, i]*c[:, j]) / 20
            second[i, j] = second[j, i] = math.fsum(acc)
    inertia = np.trace(second)*np.eye(3)-second
    require(np.all(np.isfinite(inertia)) and np.min(np.linalg.eigvalsh(inertia)) > 0, "nonpositive inertia")
    try:
        volume_scale, inertia_scale = scale**3, scale**5
        require(all(math.isfinite(x) and x >= np.finfo(float).tiny for x in (volume_scale,inertia_scale)),
                "physical scale has subnormal or non-finite volume/inertia units")
        physical_volume = volume * volume_scale
        with np.errstate(over="ignore",invalid="ignore",under="ignore"):
            physical_inertia = inertia * inertia_scale
            centroid_offset = center * scale
    except OverflowError as e:
        raise Rejected("physical units exceed numerical range") from e
    require(math.isfinite(physical_volume) and physical_volume >= np.finfo(float).tiny and
            np.all(np.isfinite(physical_inertia)) and np.all(np.isfinite(centroid_offset)),
            "physical properties cannot be represented")
    magnitude = float(np.max(np.abs(physical_inertia)))
    require(magnitude >= np.finfo(float).tiny, "physical inertia is subnormal")
    # Normalize for eigensolve, then refuse a physical principal inertia that
    # was lost or made subnormal during the actual world-unit conversion.
    roots = np.linalg.eigvalsh(physical_inertia/magnitude)
    with np.errstate(over="ignore",invalid="ignore",under="ignore"):
        physical_eigen = roots*magnitude
    require(np.all(np.isfinite(physical_eigen)) and np.min(physical_eigen)>=np.finfo(float).tiny,
            "physical principal inertia is not positive and normally representable")
    return {"schema":"mathdot-local-convex-mass-v1","density":1.0,"volume":physical_volume,
            "local_reference":origin.tolist(),"local_centroid_offset":centroid_offset.tolist(),
            "centroidal_inertia":physical_inertia.tolist(),
            "scope":"uniform-density validated convex closed mesh; keep translation separate; no body mass override"}


def strict_numeric_doc(doc):
    require(isinstance(doc,dict),"document must be an object")
    def numeric(x):
        if type(x) not in (int,float):return False
        try:return math.isfinite(x)
        except OverflowError:return False
    rows=doc.get("vertices")
    require(isinstance(rows,list) and all(isinstance(row,list) and len(row)==3 and all(numeric(x) for x in row) for row in rows),
            "vertices: expected finite JSON number triples")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path)
    ns=ap.parse_args()
    try:
        require(ns.input.stat().st_size<=1_000_000,"input exceeds 1 MB")
        doc=json.loads(ns.input.read_text())
        strict_numeric_doc(doc)
        result=compute(doc)
        print(json.dumps(result,allow_nan=False,sort_keys=True))
    except (Rejected, ValueError, TypeError, OSError, OverflowError, np.linalg.LinAlgError) as e:
        print(json.dumps({"status":"rejected","reason":str(e)}),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
