#!/usr/bin/env python3
"""The test hall as plain boxes, in one list that both the engine and the path tracer read. Writes boxes.json."""
import json
import os

B = []


def box(x0, x1, y0, y1, z0, z1, color, turn=0.0, moves=False):
    B.append(dict(center=[(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], size=[x1 - x0, y1 - y0, z1 - z0], color=color, turn=turn, moves=moves))


STONE, WHITE, RED, GREEN, BLUE, DARK = [.45, .42, .38], [.72, .70, .66], [.55, .13, .08], [.14, .40, .16], [.12, .2, .5], [.22, .2, .18]
T = .3
# The hall: 8 m wide, 14 m long, 4.5 m high. Left wall red, right wall green.
box(-4 - T, 14 + T, -T, 0, -4 - T, 4 + T, STONE)
box(-4 - T, 14 + T, 4.5, 4.5 + T, -4 - T, 4 + T, WHITE)
box(-4, 10, 0, 4.5, -4 - T, -4, RED)
box(-4, 10, 0, 4.5, 4, 4 + T, GREEN)
box(-4 - T, -4, 0, 4.5, -4 - T, 4 + T, WHITE)
# The far wall has a door 1.6 m wide. Behind it lies a room 4 m deep that only gets light through it.
box(10, 10 + T, 0, 4.5, -4 - T, 1.0, WHITE)
box(10, 10 + T, 0, 4.5, 2.6, 4 + T, WHITE)
box(10, 10 + T, 2.6, 4.5, 1.0, 2.6, WHITE)
box(10 + T, 14, 0, 4.5, -4 - T, -4, BLUE)
box(10 + T, 14, 0, 4.5, 4, 4 + T, BLUE)
box(14, 14 + T, 0, 4.5, -4 - T, 4 + T, WHITE)
# Four square pillars, and things that stand around.
for x in (1.0, 6.0):
    for z in (-2.4, 2.4):
        box(x - .35, x + .35, 0, 4.5, z - .35, z + .35, STONE)
box(3.0, 4.2, 0, .9, -3.8, -2.9, WHITE, 25)
box(7.6, 8.4, 0, .8, 2.9, 3.7, DARK, 40)
box(-1.6, -1.2, 0, 1.75, 1.2, 1.5, WHITE, 20, True)  # As big as a person, and not in the voxels.
json.dump(B, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boxes.json'), 'w'))
