#!/usr/bin/env python3
"""Pictures and times of stained glass.   python run.py path/to/engine [vulkan|d3d12] [time]     needs numpy and pillow"""
import os, re, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out')
ENGINE = os.path.abspath(sys.argv[1]); DRIVER = sys.argv[2] if len(sys.argv) > 2 else 'vulkan'
os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, '.gdignore'), 'w').close()


def run(**a):
    r = subprocess.run([ENGINE, '--path', HERE, '--audio-driver', 'Dummy', '--rendering-driver', DRIVER, '--'] + [f'{k}={v}' for k, v in a.items()], capture_output=True, text=True, timeout=600)
    if 'ERROR' in r.stdout + r.stderr: print((r.stdout + r.stderr)[-1500:])
    return r.stdout


def picture(name, **a):
    p = os.path.join(OUT, name + '.png'); run(out=p, **a)
    return np.asarray(Image.open(p).convert('RGB')).astype(float)


def apart(a, b): d = np.abs(a - b).max(2); return 'mean %6.3f of 255, %5.2f %% of the pixels off by more than 10' % (d.mean(), 100 * (d > 10).mean())
def linear(a): c = a / 255; return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


if 'time' in sys.argv:
    for windows in (5, 1):
        for fog in (dict(), dict(fog=0.05, fogcolor=1)):
            for mode in ('white', 'godot', 'node') * 3:
                print('windows', windows, 'haze' if fog else 'clear', mode.ljust(5), re.search(r'gpu_ms.*', run(mode=mode, windows=windows, time=600, **fog)).group(0), flush=True)
    for color in (0, 1) * 3: print('haze, node, colored', color, re.search(r'gpu_ms.*', run(mode='node', fog=0.05, fogcolor=color, time=600)).group(0), flush=True)
    sys.exit()

for view in ('hall', 'floor'):
    exact = picture(view + '_exact', mode='exact', view=view)
    for mode in ('node', 'godot', 'white'): print(view.ljust(5), mode.ljust(5), 'against exact:', apart(picture(f'{view}_{mode}', mode=mode, view=view), exact), flush=True)
haze = {n: linear(picture('haze_' + n, fog=0.05, **a)) for n, a in dict(expected=dict(mode='white', plain=1), colored=dict(mode='node', plain=1, fogcolor=1), white=dict(mode='node', plain=1)).items()}
beam = np.s_[290:340, 335:355]
for n, h in haze.items(): print('light blue haze below a window,', n.ljust(8), (h[beam].mean((0, 1)) * 1000).round(1), flush=True)
picture('haze_glass', mode='node', fog=0.05, fogcolor=1); picture('haze_strong', mode='node', fog=0.05, fogcolor=1, haze=4); picture('haze_godot', mode='godot', fog=0.05)
picture('bounce', mode='node', bounce=1); picture('bounce_glow', mode='node', bounce=1, glow=1)
