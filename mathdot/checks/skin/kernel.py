#!/usr/bin/env python3
"""Prints the table in subsurface_scattering.glsl for skin of real size.

Light that enters skin at one point leaves it around that point with Burley's
profile, R(r) = (exp(-r/d) + exp(-r/3d)) / (8 pi d r). A blur in two passes
needs what a line of light would give, so R is summed up along a line. Each
sample then stands for everything between its neighbors.
"""
import math

# d for red, green and blue, in millimeters. Fitted to the edge of a shadow on flat skin, as it
# follows from the two skins that Jensen and others measured in 2001: mathdot/checks/talk-skin-hair/dip.py.
# Their 3.67, 1.37 and 0.68 mm are where the far end of the curve has fallen to 1/e, which is about 3d, not d.
MM = (1.15, 0.57, 0.38)
SIDE = 12  # Samples on each side.
REACH = 14.0  # Millimeters.


def share(x0, x1, d):
    """The part of the light that lands between two lines at x0 and x1 on one side."""
    # In polar form: for each distance r, how much of the circle lies between the lines.
    total, steps = 0.0, 4000
    for i in range(steps):
        r = 60.0 * d * ((i + 0.5) / steps) ** 2
        dr = 60.0 * d * 2.0 * (i + 0.5) / steps / steps
        part = (math.acos(min(x0 / r, 1.0)) - math.acos(min(x1 / r, 1.0))) / math.pi
        total += part * (math.exp(-r / d) + math.exp(-r / 3.0 / d)) / (4.0 * d) * dr
    return total


at = [REACH * (i / SIDE) ** 2 for i in range(SIDE + 1)]
edges = [0.0] + [(at[i] + at[i + 1]) / 2.0 for i in range(SIDE)] + [REACH * 1.2]
rows = [[share(edges[i], edges[i + 1], mm) * (2.0 if i == 0 else 1.0) for mm in MM] for i in range(SIDE + 1)]
sums = [rows[0][c] + 2.0 * sum(r[c] for r in rows[1:]) for c in range(3)]
for i, row in enumerate(rows):
    print("\t\tvec4(%s, %.4f)%s" % (", ".join("%.6f" % (v / s) for v, s in zip(row, sums)), at[i], ");" if i == SIDE else ","))
