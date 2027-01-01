"""python pictures.py path/to/engine     the same room before and after, for four places of the sun"""
import sys
from room import *
rows = []
for name, e, a, x in (('low', 30, 0, 4), ('side', 40, 60, 6), ('behind', 35, 180, 9), ('high', 75, 20, 6)):
    for mode in ('before', 'daylight'): run(elevation=e, azimuth=a, mode=mode, exposure=x, frames=40, out='room_%s_%s.png' % (name, mode))
    rows.append(np.hstack([np.asarray(Image.open(OUT + '/room_%s_%s.png' % (name, m)).convert('RGB')) for m in ('before', 'daylight')]))
Image.fromarray(np.vstack(rows)).save(OUT + '/room.jpg', quality=90)
