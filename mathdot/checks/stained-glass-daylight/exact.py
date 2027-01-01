"""Light through windows, worked out without shortcuts: every small piece of glass sends its light straight to the surface, past the thickness of the wall."""
import json, os, subprocess
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out')


def to_linear(a): return np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def to_srgb(a): return np.where(a < .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)


def draw_glass(w=210, h=540):
    """An invented window: a rose, diamonds and a border, with lead between the pieces."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    colors = np.array([[.85, .08, .08], [.08, .2, .85], [.95, .62, .08], [.06, .55, .22], [.5, .1, .65]]); lead = np.array([.01] * 3)
    p, q = x + y * .6, x - y * .6
    a, b = np.floor(p / 44), np.floor(q / 44)
    out = colors[((a * 2 + b * 3) % 5).astype(int)]
    dark = np.minimum(p / 44 - a, q / 44 - b) < .09
    r = np.hypot(x - w * .5, y - 130); t = (np.arctan2(y - 130, x - w * .5) / (2 * np.pi) * 8) % 8
    rose = r < 80; out = np.where(rose[..., None], colors[t.astype(int) % 2], out)
    dark = np.where(rose, np.abs(t - np.round(t)) * r * 2 * np.pi / 8 < 2.5, dark)
    out = np.where((r < 28)[..., None], colors[2], out); dark &= r >= 28
    dark |= (np.abs(r - 80) < 3) | (np.abs(r - 28) < 3)
    rows = (y < 16) | (y >= h - 16); edge = rows | (x < 16) | (x >= w - 16); k = np.where(rows, x, y).astype(int)
    out = np.where(edge[..., None], np.where((k // 30 % 2 == 0)[..., None], colors[2], colors[0]), out)
    inner = ~edge & ((x < 20) | (x >= w - 20) | (y < 20) | (y >= h - 20))
    dark = np.where(edge, k % 30 < 4, dark | inner)
    return np.where(dark[..., None], lead, out)  # sRGB


def average(linear, nx, ny):
    h, w = linear.shape[:2]; ys = np.linspace(0, h, ny + 1).round().astype(int); xs = np.linspace(0, w, nx + 1).round().astype(int)
    return np.array([[linear[ys[j]:ys[j + 1], xs[i]:xs[i + 1]].mean((0, 1)) for i in range(nx)] for j in range(ny)])


class Pane:
    """middle of the opening on the room's side; x to the right and y up, seen from the room; the glass sits `deep` behind it."""
    def __init__(s, middle, x, y, size, deep=0.0, color=None, n=(30, 50)):
        s.m, s.x, s.y, s.size, s.deep = np.array(middle, float), np.array(x, float), np.array(y, float), size, deep
        s.n = np.cross(s.x, s.y); u = (np.arange(n[0]) + .5) / n[0] - .5; v = .5 - (np.arange(n[1]) + .5) / n[1]
        V, U = np.meshgrid(v, u, indexing='ij'); s.points = (s.m - s.n * deep + U[..., None] * size[0] * s.x + V[..., None] * size[1] * s.y).reshape(-1, 3)
        s.area = size[0] * size[1] / (n[0] * n[1]); s.color = (np.ones((n[1], n[0], 3)) if color is None else average(color, *n)).reshape(-1, 3)


def light(points, normal, panes, radiance=lambda d: np.ones(d.shape), blocked=None):
    """What a white matt surface shows. radiance(d) is the light that comes from direction d through white glass."""
    out = np.zeros((len(points), 3)); normal = np.array(normal, float)
    for pane in panes:
        for start in range(0, len(points), 400):
            p = points[start:start + 400]; d = pane.points[None] - p[:, None]; r2 = (d ** 2).sum(2); w = d / np.sqrt(r2)[..., None]
            out_cos = np.maximum(-(w @ pane.n), 0); weight = np.maximum(w @ normal, 0) * out_cos / r2 * pane.area / np.pi
            if pane.deep > 0:  # Through the opening in the wall.
                t = ((p - pane.m) @ pane.n)[:, None] / np.maximum(-(d @ pane.n), 1e-9); hit = p[:, None] + d * t[..., None] - pane.m
                weight = weight * (np.abs(hit @ pane.x) <= pane.size[0] / 2) * (np.abs(hit @ pane.y) <= pane.size[1] / 2)
            if blocked is not None: weight = weight * ~blocked(p, d)
            out[start:start + 400] += ((weight[..., None] * pane.color[None]) * radiance(w)).sum(1)
    return out


def view(name, at, x, y, size, pixels): return dict(name=name, at=at, x=x, y=y, size=size, pixels=pixels)
def points_of(v):
    w, h = v['pixels']; u = ((np.arange(w) + .5) / w - .5) * v['size'][0]; t = (.5 - (np.arange(h) + .5) / h) * v['size'][1]
    T, U = np.meshgrid(t, u, indexing='ij'); return (np.array(v['at'], float) + U[..., None] * np.array(v['x']) + T[..., None] * np.array(v['y'])).reshape(-1, 3)
def normal_of(v): return np.cross(v['x'], v['y'])


def probe(engine, lights, views, **more):
    json.dump(dict(lights=lights, views=views, **more), open(os.path.join(OUT, 'jobs.json'), 'w'))
    r = subprocess.run(['xvfb-run', '-a', engine, '--path', HERE, '--audio-driver', 'Dummy', '--rendering-driver', 'vulkan', 'res://probe.tscn'], capture_output=True, text=True, timeout=900, env=dict(os.environ, GALLIVM_PERF='no_aos_sampling'))
    if 'ERROR' in r.stdout + r.stderr: print((r.stdout + r.stderr)[-2500:])
    return {v['name']: np.fromfile(os.path.join(OUT, v['name'] + '.f32'), np.float32).reshape(v['pixels'][1], v['pixels'][0], 3) for v in views}
