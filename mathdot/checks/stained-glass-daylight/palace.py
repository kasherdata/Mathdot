"""An ordinary AreaLight3D with a picture, against the exact light of four windows and three skylights."""
import sys
from exact import *
engine = sys.argv[1]
glass = to_linear(draw_glass()); Z = [0, 0, 1]; X = [1, 0, 0]; UP = [0, 1, 0]; nZ = [0, 0, -1]
windows = [Pane([-15, 3.65, (1.5 - i) * 5.4], nZ, UP, (3, 5), .45, glass) for i in range(4)]
row = np.zeros((256, 1024, 3)); per = 1024 / 19.2
for i in range(4):
    a, b = round(i * 5.4 * per), round((i * 5.4 + 3) * per); row[:, a:b] = average(glass, b - a, 256)
Image.fromarray((to_srgb(row) * 255).round().astype(np.uint8)).save(OUT + '/row.png'); Image.fromarray((np.ones((64, 64, 3)) * 255).astype(np.uint8)).save(OUT + '/white.png')
views = [view('floor', [0, 0, 0], X, nZ, [30, 30], [60, 60])]
for d in (.5, 1, 2, 4, 8): views.append(view(f'figure_{d}m', [-15 + d, 1, 0], Z, UP, [24, 2], [96, 8]))
views.append(view('side_between', [-10, 1, 0], X, UP, [9.8, 2], [49, 10])); views.append(view('side_window', [-10, 1, 2.7], X, UP, [9.8, 2], [49, 10]))
base = dict(at=[-14.9, 3.65, 0], x=nZ, y=UP, size=[19.2, 5], energy=1 / np.pi, color=[1, 1, 1], range=28)


def show(title, found, exact):
    print(title)
    for v in views:
        f, e = found[v['name']], exact[v['name']]
        if v['name'] == 'floor':
            for a, b in ((0, 1), (1, 2), (2, 4), (4, 8), (8, 15), (15, 30)):
                s = np.s_[:, a * 2:b * 2]; line(f'floor, {a} to {b} m', f[s], e[s])
        else: line(v['name'], f, e)
def line(n, f, e):
    m, k = f.reshape(-1, 3).mean(0), e.reshape(-1, 3).mean(0)
    print('  %-18s exact %s  found %s  ratio %s  point by point %5.1f %%' % (n, k.round(4), m.round(4), (m / k).round(2), 100 * np.abs(f - e).mean() / k.mean()))


if __name__ == '__main__':
    big = [dict(base, texture='white.png', size=[400, 400], at=[-14.9, 0, 0], range=4000)]
    print('a surface that sees nothing but the light:', probe(engine, big, [view('all', [-14, 1, 0], Z, UP, [1, 1], [4, 4])])['all'].mean((0, 1)))
    exact = {v['name']: light(points_of(v), normal_of(v), windows).reshape(v['pixels'][1], v['pixels'][0], 3) for v in views}
    np.savez(OUT + '/exact.npz', **exact)
    show('One light for the row, range 28', probe(engine, [dict(base, texture='row.png')], views), exact)
    show('One light for the row, range 1000', probe(engine, [dict(base, texture='row.png', range=1000)], views), exact)
    Image.fromarray((to_srgb(glass) * 255).round().astype(np.uint8)).save(OUT + '/one.png')
    show('One light for each window, at the face of the wall', probe(engine, [dict(base, texture='one.png', size=[3, 5], at=[-14.99, 3.65, (1.5 - i) * 5.4], range=1000) for i in range(4)], views), exact)
