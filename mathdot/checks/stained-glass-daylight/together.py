"""The palace: colored light of four windows, white light of a skylight, in the same daylight. Which part is colored, and what does a person block?"""
from palace import *
SKY, GROUND, SUN, ELEVATION, SCATTER = 1.0, .3, 1.6, 52, .3


def facing_share(a, b, d):
    """The share of the light from one face of an a by b tunnel of length d that leaves through the other face."""
    x, y = a / d, b / d; X, Y = 1 + x * x, 1 + y * y
    return 2 / (np.pi * x * y) * (.5 * np.log(X * Y / (X + Y - 1)) + x * Y ** .5 * np.arctan(x / Y ** .5) + y * X ** .5 * np.arctan(y / X ** .5) - x * np.arctan(x) - y * np.arctan(y))


if __name__ == '__main__':
    share = facing_share(3, 5, .45); print('share of the light that gets past the wall: %.3f' % share)
    around = (SKY + GROUND) / 2; sun = SCATTER * SUN * np.cos(np.radians(ELEVATION)); pane = (1 - SCATTER) * SKY + SCATTER * around + sun  # Everything below the window sees the sky through clear glass, and not the ground.
    print('pane: %.3f from the sky, %.3f from the sun' % (pane - sun, sun))
    through = lambda d: ((1 - SCATTER) * np.where(d[..., 1] > 0, SKY, GROUND) + SCATTER * around + sun)[..., None]
    skylights = [Pane([0, 6.95, 0], X, Z, (9, 10), 0, None, (18, 20))]; sky = SKY * .59  # x cross y points down.
    views[:] = [v for v in views if v['name'] not in ('figure_0.5m',)] + [view('head_up_1.7m', [0, 1.7, 0], X, nZ, [28, 24], [28, 24])]
    P = lambda b: {v['name']: b(v).reshape(v['pixels'][1], v['pixels'][0], 3) for v in views}
    colored = P(lambda v: light(points_of(v), normal_of(v), windows, through)); white = P(lambda v: sky * light(points_of(v), normal_of(v), skylights))
    lamp = dict(base, texture='row.png', range=60, energy=pane * share / np.pi); top = dict(at=[0, 6.95, 0], x=X, y=Z, size=[9, 10], energy=sky / np.pi, color=[1, 1, 1], range=60)
    c1 = probe(engine, [lamp], views, correct=True); w1 = probe(engine, [top], views); both = probe(engine, [lamp, top], views, correct=True)
    old = dict(lamp, energy=(around + sun) / np.pi, range=28); c0 = probe(engine, [old], views); g = [float(k) for k in row.mean((0, 1)) / to_linear(to_srgb(row).mean((0, 1)))]; m = max(g); cg = probe(engine, [dict(lamp, color=[k / m for k in g], energy=lamp['energy'] * m)], views)
    show('Windows, clear and scattered light, sky above and ground below', c1, colored); show('The same without the repaired engine, with a stronger color instead', cg, colored)
    wash = lambda a: (lambda m: 1 - m.min() / m.max())(a.reshape(-1, 3).mean(0))
    print('strength of the color (0 is white, 1 is pure)\n  %-14s exact  advised  as first set up' % '')
    parts = [(v['name'], np.s_[:]) for v in views if v['name'] != 'floor'] + [('floor %d to %d m' % (a, b), np.s_[:, 2 * a:2 * b]) for a, b in ((0, 2), (2, 4), (4, 8), (8, 15))]
    for n, s in parts:
        k = 'floor' if n.startswith('floor ') else n
        e = colored[k][s] + white[k][s]; print('  %-14s %.3f  %.3f    %.3f    whole light against exact %s and %s' % (n, wash(e), wash(both[k][s]), wash(c0[k][s] + w1[k][s]), (both[k][s].mean((0, 1)) / e.mean((0, 1))).round(2), ((c0[k][s] + w1[k][s]).mean((0, 1)) / e.mean((0, 1))).round(2)))

    # A person, 4 m from the wall, in front of the second window.
    box = dict(at=[-11, .9, 2.7], size=[.3, 1.8, .5]); lo = np.array(box['at']) - np.array(box['size']) / 2; hi = lo + np.array(box['size'])
    def blocked(p, d):
        with np.errstate(divide='ignore', invalid='ignore'): a, b = (lo - p[:, None]) / d, (hi - p[:, None]) / d
        return np.minimum(np.maximum(a, b).min(2), 1) > np.maximum(np.minimum(a, b).max(2), 1e-4)
    views[:] = [view('floor_behind', [-9.35, .001, 2.7], X, nZ, [3, 3], [30, 30])]
    v = views[0]; f = lambda **a: light(points_of(v), normal_of(v), windows, through, **a).reshape(30, 30, 3)
    open_, shut = f(), f(blocked=blocked); on = probe(engine, [dict(lamp, shadow=True)], views, correct=True, boxes=[box])['floor_behind']; off = probe(engine, [lamp], views, correct=True)['floor_behind']
    for n, a, b in (('0 to 0.5', 0, 5), ('0.5 to 1', 5, 10), ('1 to 2', 10, 20), ('2 to 3', 20, 30)):
        m = lambda q: q[10:20, a:b].mean(); print('floor %-8s m behind a person: exact keeps %.2f of the colored light, Godot with a shadow %.2f, without 1' % (n, m(shut) / m(open_), m(on) / m(off)))
