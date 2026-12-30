#!/usr/bin/env python3
"""The color of wet ground against single rays, and the eye's refraction against the quickest path. Needs numpy."""
import numpy as np

rng = np.random.default_rng(1)
N = 1.333


def reflected(cos_in, n):  # From a medium into one with n times its index.
    s2 = (1 - cos_in ** 2) / n ** 2
    c = np.sqrt(np.maximum(1 - s2, 0))
    r = 0.5 * (((cos_in - n * c) / (cos_in + n * c)) ** 2 + ((n * cos_in - c) / (n * cos_in + c)) ** 2)
    return np.where(s2 >= 1, 1.0, r)


for albedo in (0.05, 0.2, 0.5, 0.8, 0.95):
    count = 2000000
    alive = rng.random(count) >= reflected(np.sqrt(rng.random(count)), N)
    left = np.ones(alive.sum())
    out = 0.0
    for _ in range(200):
        left = left * albedo
        back = rng.random(left.size) < reflected(np.sqrt(rng.random(left.size)), 1 / N)
        out += left[~back].sum()
        left = left[back]
        if not left.size:
            break
    print("dry %.2f: wet by rays %.4f, by the formula %.4f" % (albedo, out / count, albedo * 0.9340 * (1 - 0.4744) / (1 - 0.4744 * albedo)))

# A ray from the iris to the eye takes the path whose optical length doesn't change for small shifts on the front.
worst = 0.0
for _ in range(2000):
    normal = np.array([*rng.uniform(-0.5, 0.5, 2), 1.0]); normal /= np.linalg.norm(normal)
    to_eye = np.array([*rng.uniform(-1.0, 1.0, 2), 1.0]); to_eye /= np.linalg.norm(to_eye)
    if normal @ to_eye < 0.05:
        continue
    d, eta = -to_eye, 1 / 1.336
    k = 1 - eta ** 2 * (1 - (normal @ d) ** 2)
    inward = eta * d - (eta * (normal @ d) + np.sqrt(k)) * normal
    way = (0.0088 / 0.012 - normal[2]) / min(inward[2], -0.01)
    iris, eye = normal + inward * way, normal + to_eye * 50.0
    if way <= 0:
        continue
    for axis in np.eye(3):
        shift = np.cross(normal, axis) * 1e-5
        length = lambda p: np.linalg.norm(eye - p) + 1.336 * np.linalg.norm(iris - p)
        worst = max(worst, abs(length(normal + shift) - length(normal - shift)) / 2e-5)
print("eye: the optical length changes by at most %.1e per unit of shift (0 is exact)" % worst)
