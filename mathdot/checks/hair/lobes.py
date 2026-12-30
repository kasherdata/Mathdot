#!/usr/bin/env python3
"""How light leaves a hair around its axis, and the short formulas for it.

A hair is a glass cylinder with color inside. For each place where light can
hit it, this follows the light that bounces off (R), goes through (TT), and
comes back after one bounce inside (TRT), as Marschner and others did, spreads
it a little for roughness, and adds it up. Then it fits the formulas in
scene_forward_lights_inc.glsl. Needs numpy.
"""
import numpy as np

ETA = 1.55
ROUGH = 0.3  # Around the hair.
SPREAD = np.sqrt(np.pi / 8) * (0.265 * ROUGH + 1.194 * ROUGH**2 + 5.372 * ROUGH**22)  # Chiang and others, 2016.
phi = np.linspace(-np.pi, np.pi, 721)
h = (np.arange(400) + 0.5) / 200 - 1


def fresnel(c):
    s = np.sqrt(np.maximum(1 - c * c, 0)) / ETA
    t = np.sqrt(np.maximum(1 - s * s, 0))
    a, b = (ETA * c - t) / (ETA * c + t), (c - ETA * t) / (c + ETA * t)
    return (a * a + b * b) / 2


def lobe(p, transmittance):
    """Light around the hair for one path. `transmittance` is for a way of one diameter."""
    f = fresnel(np.sqrt(1 - h * h))
    inside = np.arcsin(h / ETA)
    through = transmittance ** np.cos(inside)
    part = [f, (1 - f) ** 2 * through, (1 - f) ** 2 * through**2 * f][p]
    to = 2 * p * inside - 2 * np.arcsin(h) + p * np.pi
    d = (phi[:, None] - to[None, :] + np.pi) % (2 * np.pi) - np.pi
    e = np.exp(-np.abs(d) / SPREAD)
    curve = e / (SPREAD * (1 + e) ** 2)
    curve /= 1 / (1 + np.exp(-np.pi / SPREAD)) - 1 / (1 + np.exp(np.pi / SPREAD))
    return (curve * part[None, :]).mean(1)


for p, name in enumerate(["R", "TT", "TRT"]):
    for t in [1.0, 0.7, 0.4, 0.15]:
        n = lobe(p, t)
        total = np.trapezoid(n, phi)
        c = np.cos(phi) * (-1 if p == 1 else 1)
        # exp(k * (c - 1)) with the same height and the same total.
        best = min(((np.sqrt(np.mean((n - n.max() * np.exp(k * (c - 1))) ** 2)), k) for k in np.arange(0.2, 20, 0.05)))
        print("%-3s through %.2f: height %.4f, total %.4f, k %.2f, misfit %.4f, at 0 %.4f, 90 %.4f, 180 %.4f" % (name, t, n.max(), total, best[1], best[0], n[360], n[540], n[720]))
