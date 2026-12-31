"""Compares the pictures of run.sh, and puts the ones for looking at side by side."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
f = lambda n: Image.open(f'out/{n}.png').convert('RGB')
a, b, c = (np.asarray(f(n)).astype(int) for n in ('tree_shader', 'tree_cpu', 'tree_rest'))
print('Tree, shader against processor: %d pixels differ, by up to %d of 255. Against the tree at rest: %d pixels.' % ((np.abs(a - b).max(2) > 0).sum(), np.abs(a - b).max(), (np.abs(a - c).max(2) > 0).sum()))
true = f('far_true').resize((960, 540), Image.BOX)
sky = np.array(f('far_true').getpixel((3, 3)), float)
shifted = lambda way: [f(f'far_{way}_{i}') for i in range(16)]
dark = lambda im, box: np.abs(np.asarray(im.crop(box)).astype(float) - sky).sum(2).mean()
print('Visible area of the screens, in percent of what a picture without mipmaps, 64 times as fine, shows:')
scale = 540 / 5.4
for row, kind in enumerate(('leaves', 'grass', 'wire')):
    for way in ('plain', 'godot', 'mathdot'):
        ims = shifted(way); x = -4.6; out = []
        for size in (1.6, 1.28, .96, .672, .48, .336, .24, .176):
            box = [round(v) for v in (480 + x * scale - size * 6, 270 - (1.8 - row * 1.8 + size / 2) * scale - size * 6, 480 + (x + size) * scale + size * 6, 270 - (1.8 - row * 1.8 - size / 2) * scale + size * 6)]
            out.append(100 * np.mean([dark(im, box) for im in ims]) / dark(true, box)); x += size + .35
        print(f'{kind:7}{way:8}', ' '.join(f'{v:6.1f}' for v in out))
