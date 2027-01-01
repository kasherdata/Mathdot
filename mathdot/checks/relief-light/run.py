#!/usr/bin/env python3
"""Shadows inside relief, from near and from afar.   python run.py path/to/engine [vulkan|d3d12] [time]   needs numpy and pillow

The truth is the same view with eight times as many pixels each way, so that it reads the sharpest mipmap, averaged."""
import os, re, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out')
W, H, MORE = 960, 540, 8


def maps(size=1024, n=16):
    """Cobbles 2 m wide, as height, normal and color. They repeat."""
    r = np.random.default_rng(5)
    jitter = np.stack([r.uniform(-.24, .24, (n, n)), r.uniform(-.2, .2, (n, n))], -1)
    top = r.uniform(.84, 1, (n, n)); tilt = r.normal(0, .035, (n, n, 2)); tone = r.uniform(.7, 1.2, (n, n))
    p = (np.stack(np.meshgrid(np.arange(size), np.arange(size)), -1) + .5) / size * n
    c = np.floor(p).astype(int)
    d1 = np.full((size, size), 9.); near = np.zeros((size, size, 2)); which = np.zeros((size, size, 2), int); others = []
    for oy in range(-2, 3):
        for ox in range(-2, 3):
            q = c + [ox, oy]; i = q[..., 1] % n, q[..., 0] % n
            m = q + .5 + jitter[i]; m[..., 0] += .5 * (q[..., 1] % 2) - .25
            d = np.hypot(*np.moveaxis(p - m, -1, 0)); others.append(m)
            closer = d < d1; d1 = np.where(closer, d, d1); near[closer] = m[closer]; which[closer] = np.stack(i, -1)[closer]
    border = np.full((size, size), 9.)
    for m in others: # How far to the line between this stone and the next.
        gap = m - near; length = np.hypot(gap[..., 0], gap[..., 1]); other = length > 1e-6
        e = ((gap * ((m + near) / 2 - p)).sum(-1) / np.maximum(length, 1e-6)); border = np.where(other, np.minimum(border, e), border)
    i = which[..., 0], which[..., 1]
    s = np.clip((border - .03) / .3, 0, 1); dome = np.sqrt(1 - (1 - s) ** 2)
    waves = np.fft.fftfreq(size) * size; f = np.hypot(*np.meshgrid(waves, waves))
    rough = np.fft.ifft2(np.fft.fft2(r.normal(size=(size, size))) * np.exp(-(f / 90) ** 2)).real; rough /= rough.std()
    h = np.clip(.15 + dome * (top[i] - .15 + ((p - near) * tilt[i]).sum(-1)) + .02 * rough * s, 0, 1)
    # A height of 1.0 is 0.015 of the texture's width.
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * size * .0075; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * size * .0075
    normal = np.stack([-dx, dy, np.ones_like(dx)], -1); normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    color = (tone[i] * (1 + .06 * rough))[..., None] * np.array([150, 142, 132]); j = np.clip(s * 3, 0, 1)[..., None]
    color = np.clip(color * j + np.array([92, 82, 72]) * (1 - j), 0, 255)
    full = np.full((size, size, 1), 255)
    h.astype('<f4').tofile(os.path.join(OUT, 'heights.raw'))
    np.concatenate([normal * 127.5 + 127.5, full], -1).round().astype('u1').tofile(os.path.join(OUT, 'normals.raw'))
    np.concatenate([color, full], -1).round().astype('u1').tofile(os.path.join(OUT, 'colors.raw'))


def old_piece():
    """The piece as it was: with the light always at the sharpest mipmap."""
    text = open(os.path.join(HERE, '../../../modules/mathdot/mathdot_shaders.cpp'), encoding='utf-8').read()
    text = text[text.index('{ "deep_relief"'):]; text = text[text.index('R"SHADER(') + 9:text.index(')SHADER"')]
    path = os.path.join(OUT, 'old.txt')
    start = text.index('float mathdot_relief_light('); text = text[:start] + OLD
    open(path, 'w', encoding='utf-8').write(text); return path


OLD = """float mathdot_relief_light(sampler2D tex, vec3 hit, vec3 to_light, float depth) {
	if (to_light.z <= 0.0) {
		return 0.0;
	}
	float up = 1.0 - hit.z;
	vec3 along = vec3(to_light.xy / max(to_light.z, 0.05) * depth * up, up);
	vec3 from = vec3(hit.xy, hit.z) + along * 0.02;
	from.z += 0.01;
	vec3 end = mathdot_relief_ray(tex, from, along, 0.0);
	return end.z >= from.z + along.z - 0.0001 ? 1.0 : 0.0;
}
"""


def run(size, **a):
    r = subprocess.run([ENGINE, '--path', HERE, '--audio-driver', 'Dummy', '--rendering-driver', DRIVER, '--', 'size=%dx%d' % size] + [f'{k}={v}' for k, v in a.items()], capture_output=True, text=True, timeout=900)
    if 'ERROR' in r.stdout + r.stderr: print((r.stdout + r.stderr)[-2500:])
    return r.stdout


def picture(name, more=1, **a):
    path = os.path.join(OUT, name + '.bin'); run((W * more, H * more), out=path, **a)
    p = np.fromfile(path, '<f2').astype('f4').reshape(H * more, W * more, 4)[..., :3]; os.remove(path)
    p = p.reshape(H, more, W, more, 3).mean((1, 3))
    Image.fromarray((np.where(p <= .0031308, p * 12.92, 1.055 * np.maximum(p, 1e-9) ** (1 / 2.4) - .055).clip(0, 1) * 255).round().astype('u1')).save(os.path.join(OUT, name + '.png'))
    return p


def far(a, b):
    a, b = ((255 * np.clip(p, 0, 1)).max(2) for p in (a, b)); d = np.abs(a - b)
    wide = np.abs((a - b).reshape(H // 60, 60, W // 60, 60).mean((1, 3)))
    return 'lit %5.1f %%, true %5.1f %%, off by %6.2f of 255, in squares of 60 pixels by %6.2f' % (a.mean() / 2.55, b.mean() / 2.55, d.mean(), wide.mean())


if __name__ == '__main__':
    ENGINE = os.path.abspath(sys.argv[1]); DRIVER = sys.argv[2] if len(sys.argv) > 2 else 'vulkan'
    os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, '.gdignore'), 'w').close(); maps(); old = old_piece()
    if 'time' in sys.argv:
        for cam in ('play', 'near'):
            for name, a in (('no shadows', dict(show='none')), ('before', dict(piece=old)), ('after', {})) * 3:
                print(cam, name.ljust(10), re.search(r'gpu_ms.*', run((1920, 1080), cam=cam, time=int(os.environ.get('FRAMES', 600)), **a)).group(0), flush=True)
        sys.exit()
    for cam, more, suns in (('play', MORE, (12, 25, 45)), ('near', 4, (12, 25))):
        for sun in suns:
            true = picture(f'{cam}_{sun}_true', more, cam=cam, sun=sun, show='light')
            was = picture(f'{cam}_{sun}_before', cam=cam, sun=sun, show='light', piece=old); now = picture(f'{cam}_{sun}_after', cam=cam, sun=sun, show='light')
            print(cam, 'sun', sun, 'before', far(was, true)); print(cam, 'sun', sun, 'after ', far(now, true), '| changed', '%.3f %%' % (100 * (np.abs(was - now).max(2) > 0).mean()), flush=True)
    for cam in ('play', 'near'):
        for name, a in (('before', dict(piece=old)), ('after', {})): picture(f'{cam}_color_{name}', cam=cam, **a)
    picture('play_color_true', MORE, cam='play')
