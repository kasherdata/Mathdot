"""Only the sun's patch of colors: a surface that colors the real sun itself, against the node's light, against exact light."""
import sys
from room import *
views.append(view('r_close', [5, .02, 1], X, [0, 0, -1], [2, 2], [200, 200]))
for e, a in ((30, 0), (40, 20)):
    t = exact(e, a); c = through(np.cos(np.radians(e)) * np.cos(np.radians(a))) * (1 - S)
    for mode, more in (('receiver', dict(rays=1)), ('receiver', dict(rays=16)), ('receiver', dict(rays=64)), ('before', {})):
        f = run(probe=1, elevation=e, azimuth=a, mode=mode, frames=8, **more)
        for v in ('r_floor', 'r_figure', 'r_close'):
            x = t[v]['sun'] / c + t[v]['skysun']; lit = t[v]['sun'].max(2) > 1e-4
            if lit.any(): print('  %d %d %-9s %-10s %-8s lit part: ratio %s, point by point %.1f %%' % (e, a, mode, more, v[2:], (f[v][lit].mean(0) / x[lit].mean(0)).round(3), 100 * np.abs(f[v] - x)[lit].mean() / x[lit].mean()))
