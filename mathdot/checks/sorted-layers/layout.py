"""Writes project/layout.json: what stands where. main.gd draws it, exact.py works out the right answer.
Each card: middle, right (half its width), up (half its height), color (linear), alpha, kind, blend.
kind: flat, puff (soft round smoke), strand (hair), glow (a spell)."""
import json, math, os, random
r = random.Random(4)
cards = []
def card(at, right, up, color, alpha, kind="flat", blend="mix", group="", drift=(0, 0, 0)):
    cards.append(dict(at=list(at), right=list(right), up=list(up), color=list(color), alpha=alpha, kind=kind, blend=blend, group=group, drift=list(drift)))
def turned(size_x, size_y, yaw, pitch=0.0):
    c, s = math.cos(yaw), math.sin(yaw); cp, sp = math.cos(pitch), math.sin(pitch)
    return (c * size_x, 0, -s * size_x), (s * sp * size_y, cp * size_y, c * sp * size_y)
# Left: two panes of colored glass that cross, in a cloud of smoke cards.
for yaw, color in ((0.7, (0.05, 0.22, 0.75)), (-0.8, (0.8, 0.30, 0.04))):
    a, b = turned(0.95, 0.8, yaw); card((-2.1, 1.0, 0.0), a, b, color, 0.55, group="panes")
for i in range(36):
    at = (-2.1 + r.gauss(0, 0.42), 0.75 + r.gauss(0, 0.3), r.gauss(0, 0.42))
    a, b = turned(0.42, 0.42, 0.0, -0.25)
    shade = r.uniform(0.25, 0.75); card(at, a, b, (shade, shade * 0.97, shade * 0.92), 0.30, "puff", group="smoke")
# Middle: hair, cards around a head, with a spell's light between them.
for i in range(44):
    yaw = i / 44 * math.tau; h = r.uniform(-0.1, 0.1)
    a, b = turned(0.16, 0.62, yaw, r.uniform(-0.15, 0.15))
    at = (math.sin(yaw) * 0.42, 1.05 + h, math.cos(yaw) * 0.42)
    t = r.uniform(0.5, 1.3); card(at, a, b, (0.30 * t, 0.13 * t, 0.045 * t), 0.9, "strand", group="hair")
for i in range(10):
    at = (r.gauss(0, 0.16), 1.0 + r.gauss(0, 0.25), r.gauss(0, 0.16))
    a, b = turned(0.2, 0.2, 0.0, -0.25); card(at, a, b, (0.15, 0.9, 1.6), 0.5, "glow", "add", group="hairlight")
# Right: smoke and a spell, half of them behind a pane that bends the view (bent=1).
for i in range(26):
    at = (2.2 + r.gauss(0, 0.45), 0.8 + r.gauss(0, 0.3), r.uniform(-1.0, 0.75))
    a, b = turned(0.40, 0.40, 0.0, -0.25); shade = r.uniform(0.3, 0.8)
    card(at, a, b, (shade * 0.8, shade, shade * 0.75), 0.32, "puff", group="smoke2")
for i in range(12):
    at = (2.2 + r.gauss(0, 0.5), 1.1 + r.gauss(0, 0.3), r.uniform(-1.0, 0.75))
    a, b = turned(0.17, 0.17, 0.0, -0.25); card(at, a, b, (2.0, 0.55, 0.12), 0.6, "glow", "add", group="spell")
bent = dict(at=[2.2, 1.0, 0.15], right=[0.95, 0, 0.18], up=[0, 0.85, 0], tint=[0.82, 0.95, 0.90], waves=5.0, strength=0.035)
# A ball of even smoke with a pane through it: a cloud with a depth of its own.
ball = dict(at=[-0.02, 0.45, 1.35], radius=0.42, color=[0.55, 0.5, 0.62], density=3.2)
a, b = turned(0.62, 0.42, 1.0); card((-0.02, 0.45, 1.35), a, b, (0.03, 0.6, 0.12), 0.5, group="ballpane")
here = os.path.dirname(os.path.abspath(__file__))
json.dump(dict(cards=cards, bent=bent, ball=ball, camera=dict(at=[0, 3.1, 5.4], look=[0, 0.75, 0], fov=42)), open(here + "/project/layout.json", "w"), indent=0)
