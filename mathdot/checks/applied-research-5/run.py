#!/usr/bin/env python3
"""Pictures and times of the fifth batch.   python run.py path/to/engine [vulkan|d3d12] [time]     needs numpy and pillow"""
import os, re, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out')
ENGINE = os.path.abspath(sys.argv[1]); DRIVER = sys.argv[2] if len(sys.argv) > 2 else 'vulkan'
os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, '.gdignore'), 'w').close()

# Godot's own sky shader, for the glow of the sun.
source = open(os.path.join(HERE, '../../../scene/resources/3d/sky_material.cpp'), encoding='utf-8').read()
start = source.index('shader_type sky;', source.index("'s PhysicalSkyMaterial."))
with open(os.path.join(OUT, 'sky.gdshader'), 'w') as f: f.write(source[start:source.index(')"', start)].replace('%s', ''))


def run(method='forward_plus', **a):
    r = subprocess.run([ENGINE, '--path', HERE, '--audio-driver', 'Dummy', '--rendering-driver', DRIVER, '--rendering-method', method, '--'] + [f'{k}={v}' for k, v in a.items()], capture_output=True, text=True, timeout=600)
    if 'ERROR' in r.stdout + r.stderr: print((r.stdout + r.stderr)[-1500:])
    return r.stdout


def picture(name, **a):
    p = os.path.join(OUT, name + '.png'); run(out=p, **a)
    return np.asarray(Image.open(p).convert('RGB')).astype(float)


def far(a, b): d = np.abs(a - b).max(2); return 'mean %.4f, largest %3d of 255, %5.2f %% of the pixels off by more than 10' % (d.mean(), d.max(), 100 * (d > 10).mean())


if 'time' in sys.argv:
    for mode in ('flat', 'shadow', 'depth') * 3: print('relief', mode, re.search(r'gpu_ms.*', run(case='shadow', mode=mode, time=1000)).group(0), flush=True)
    for floors in (1, 4):
        for mode in ('flat', 'shadow', 'unguarded', 'depth', 'behind') * 3: print('big floor, floors', floors, mode, re.search(r'gpu_ms.*', run(case='shadow', mode=mode, big=1, floors=floors, time=600)).group(0), flush=True)
    sys.exit()

old = picture('unguarded', case='shadow', mode='unguarded')
for mode in ('depth', 'behind'): print('has to be 0, unguarded against', mode, far(picture('same_' + mode, case='shadow', mode=mode), old), flush=True)
print('has to be small, depth in front of the mesh is undone:', far(picture('front_behind', case='shadow', mode='behind', front=1), picture('front_shadow', case='shadow', mode='shadow')), flush=True)
print('has to be large, without the render mode:             ', far(picture('front_depth', case='shadow', mode='depth', front=1), picture('front_shadow', case='shadow', mode='shadow')), flush=True)
real = picture('shadow_mesh', case='shadow', mode='mesh')
for mode in ('flat', 'shadow', 'depth'): print('relief,', mode.ljust(6), far(picture('shadow_' + mode, case='shadow', mode=mode), real), flush=True)
for g in ('0.8', '0.95', '0.99', '0.9999'):
    godot = picture('sky_copy_' + g, case='sky', mode='copy', g=g)
    for mode in ('exact', 'average'): print('sun glow', g, mode.ljust(7), far(picture(f'sky_{mode}_{g}', case='sky', mode=mode, g=g), godot), flush=True)
print('brushed metal, Mobile against Forward+:', far(picture('brushed_mobile', method='mobile', case='brushed'), picture('brushed_plus', case='brushed')))
