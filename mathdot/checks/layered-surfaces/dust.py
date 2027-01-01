# Where the numbers in dust_through() and dust_shine() (surface_layers_inc.glsl) come from.
# Follows rays of light through a cloud of dust on a dull surface, then fits the short formulas to it. About 10 seconds.
# Needs numpy and scipy.
import numpy as np
from scipy.optimize import least_squares

rng = np.random.default_rng(1)
VIEW = np.array([0.15, 0.4, 0.7, 1.0])  # Cosines to the eye.


def follow(cos_light, density, keeps, color, rays=60000):
    """Brightness toward VIEW per light on a flat surface. `keeps` is how much a grain scatters, `color` the surface's."""
    depth, way, weight, seen = np.zeros(rays), np.full(rays, cos_light), np.ones(rays), np.zeros(4)
    for _ in range(200):
        depth = depth - np.log(rng.random(len(depth))) * way
        inside = depth > 0
        depth, way, weight = depth[inside], way[inside], weight[inside]
        ground = depth >= density
        depth[ground] = density
        weight = weight * np.where(ground, color, keeps)
        for k, v in enumerate(VIEW):
            seen[k] += (weight[ground] / np.pi * np.exp(-density / v)).sum()
            seen[k] += (weight[~ground] / (4 * np.pi) * np.exp(-depth[~ground] / v) / v).sum()
        way = np.where(ground, -np.sqrt(rng.random(len(way))), 2 * rng.random(len(way)) - 1)
        alive = weight > 1e-3
        depth, way, weight = depth[alive], way[alive], weight[alive]
        if len(depth) == 0:
            break
    return seen / rays


def loss_of(pile):
    """From the color of a thick pile to the square root of what a grain absorbs (van de Hulst, turned around)."""
    b = 1.139 + 1.17 * pile
    return (b - np.sqrt(b * b - 0.556 * (1 - pile))) / 0.278


def short(light, view, density, loss, color, p):
    keeps = 1 - loss * loss
    often = 1 - np.exp(-(p[0] + p[1] * loss) * density)
    around = (1 + 2 * light) * (1 + 2 * view) / ((1 + 2 * light * loss) * (1 + 2 * view * loss))
    shine = keeps / (4 * np.pi * (light + view)) * (1 - np.exp(-density * (1 / light + 1 / view))) * (1 + (around - 1) * often)

    def through(c):
        straight = np.exp(-density / c)
        return straight + (1 - straight) * keeps * p[2] * (0.5 + c) / (1 + p[3] * density) * np.exp(-p[4] * loss * density)

    return shine + color / np.pi * through(light) * through(view)


cases = [(light, density, loss_of(pile), color) for pile in (0.25, 0.55, 0.8) for density in (0.05, 0.15, 0.4, 1.0, 3.0) for color in (0.0, 0.1, 0.6) for light in (0.2, 0.5, 0.9)]
true = [follow(light, density, 1 - loss * loss, color) for light, density, loss, color in cases]


def off(p):
    return np.concatenate([(short(c[0], VIEW, c[1], c[2], c[3], p) - t) / (t + 0.02) for c, t in zip(cases, true)])


fit = least_squares(off, [0.3, 1, 0.7, 0.7, 0.5], bounds=([0] * 5, [5] * 5))
print("fitted ", fit.x.round(2), "typical error %.1f %%, largest %.0f %%" % (100 * np.sqrt((off(fit.x) ** 2).mean()), 100 * abs(off(fit.x)).max()))
shader = [0.31, 3.05, 0.72, 0.44, 1.06]
print("shader ", shader, "typical error %.1f %%" % (100 * np.sqrt((off(shader) ** 2).mean())))
