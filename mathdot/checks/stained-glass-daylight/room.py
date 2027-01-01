"""One stained glass window and one skylight, for several places of the sun: MathdotStainedGlass against exact light."""
import sys
from exact import *
engine = os.path.abspath(sys.argv[1]); glass = to_linear(np.round(draw_glass() * 255) / 255)
Image.fromarray((draw_glass() * 255).round().astype(np.uint8)).save(OUT + '/glass.png'); open(OUT + '/.gdignore', 'a').close()
S = .3; X, UP, Z = [1, 0, 0], [0, 1, 0], [0, 0, 1]; SUN = 1.6 * np.array([1, .93, .82])
window = Pane([0, 3.2, 1], [0, 0, -1], UP, (3, 4), .4, glass, (30, 40)); skylight = Pane([6, 6, -1], X, Z, (3, 3), .3, None, (20, 20))
fine = Pane([0, 3.2, 1], [0, 0, -1], UP, (3, 4), .4, glass, (210, 540))
views = [view('r_floor', [5, .02, 0], X, [0, 0, -1], [10, 10], [100, 100]), view('r_figure', [3, 1, 1], Z, UP, [4, 2], [40, 20]), view('r_side', [3.5, 1, -1], X, UP, [4, 2], [40, 20])]


def through(c, n=1.52):  # Glass, compared with light that hits it straight.
    c = np.clip(c, 0, 1); t = np.sqrt(1 - (1 - c * c) / n ** 2); s = ((c - n * t) / (c + n * t)) ** 2; p = ((n * c - t) / (n * c + t)) ** 2
    return ((1 - s) / (1 + s) + (1 - p) / (1 + p)) / 2 / (2 * n / (n * n + 1))
def sky(d): y = d[..., 1:2]; return np.where(y > 0, np.array([.75, .85, 1]) * (1 - y) + np.array([.25, .45, .95]) * y, np.array([.22, .2, .17]))
i = np.arange(20000) + .5; r = np.sqrt(i / 20000); a = i * 2.39996323; disk = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1)
def spread(outward):  # What glass that scatters evenly makes of the sky.
    o = np.array(outward, float); s = np.cross(o, [0, 1, 0] if abs(o[1]) < .9 else X); s /= np.linalg.norm(s)
    d = disk[:, :1] * s + disk[:, 1:2] * np.cross(o, s) + disk[:, 2:] * o; return (sky(d) * through(d @ o)[:, None]).mean(0)


def sunlight(p, n, to_sun, pane, stained):
    if to_sun @ -pane.n <= 0 or to_sun @ np.array(n) <= 0 or to_sun[1] <= 0: return np.zeros((len(p), 3))
    s = np.cross(to_sun, UP if abs(to_sun[1]) < .99 else X); s /= np.linalg.norm(s); t = np.cross(to_sun, s); out = np.zeros((len(p), 3)); N = 32
    for k in range(N):
        q = np.sqrt((k + .5) / N) * np.tan(np.radians(.27)); d = to_sun + q * (np.cos(k * 2.4) * s + np.sin(k * 2.4) * t); ok = np.ones(len(p), bool)
        for deep in (pane.deep, 0):
            hit = p + d * (((pane.m - pane.n * deep - p) @ pane.n) / (d @ pane.n))[:, None] - pane.m; u, v = hit @ pane.x / pane.size[0] + .5, .5 - hit @ pane.y / pane.size[1]
            ok &= (u > 0) & (u < 1) & (v > 0) & (v < 1)
            if deep: at = np.clip((v * 540).astype(int), 0, 539) * 210 + np.clip((u * 210).astype(int), 0, 209)
        out += ok[:, None] * (fine.color[at] if stained else 1) / N
    return out * SUN * (to_sun @ np.array(n)) * ((1 - S) * through(to_sun @ -pane.n) if stained else 1)


def exact(e, a):
    e, a = np.radians(e), np.radians(a); to_sun = -np.array([np.cos(e) * np.cos(a), -np.sin(e), np.cos(e) * np.sin(a)]); found = {}
    c = max(-to_sun @ window.n, 0) * (to_sun[1] > 0); pane = S * spread([-1, 0, 0]) + S * SUN * c * through(c); above = S * spread(UP)
    print('  exact scattered brightness of the glass', pane.round(3))
    for v in views:
        p, n = points_of(v), normal_of(v); f = lambda k: k.reshape(v['pixels'][1], v['pixels'][0], 3)
        soft = light(p, n, [window], lambda d: (1 - S) * sky(d) * through(d @ -window.n)[..., None] + pane) + 0
        white = light(p, n, [skylight], lambda d: (1 - S) * sky(d) * through(d @ -skylight.n)[..., None] + above)
        found[v['name']] = dict(colored=f(soft), white=f(white), sun=f(sunlight(p, n, to_sun, window, True)), skysun=f(sunlight(p, n, to_sun, skylight, False)))
    return found


def run(**a):
    r = subprocess.run(['xvfb-run', '-a', engine, '--path', HERE, '--audio-driver', 'Dummy', '--rendering-driver', 'vulkan', 'res://room.tscn', '--'] + ['%s=%s' % k for k in a.items()], capture_output=True, text=True, timeout=900, env=dict(os.environ, GALLIVM_PERF='no_aos_sampling'))
    if 'ERROR' in r.stdout + r.stderr: print((r.stdout + r.stderr)[-2500:])
    print('  ', *[l for l in r.stdout.split('\n') if l.startswith('glass')])
    return {v['name']: np.fromfile(os.path.join(OUT, v['name'] + '.f32'), np.float32).reshape(v['pixels'][1], v['pixels'][0], 3) for v in views} if a.get('probe') else None


if __name__ == '__main__':
    for name, e, a in (('low, into the window', 30, 0), ('from the side', 40, 60), ('almost grazing the window', 35, 85), ('behind the house', 35, 180), ('high, through the skylight', 75, 20), ('below the horizon', -6, 0)):
        print('Sun %s: %d degrees high, %d to the side' % (name, e, a)); truth = exact(e, a); wash = lambda k: 1 - k.min() / max(k.max(), 1e-9)
        for mode in ('daylight', 'before'):
            found = run(probe=1, elevation=e, azimuth=a, mode=mode)
            for v in views:
                t = truth[v['name']]; whole = sum(t.values()); f = found[v['name']]; shade = (t['sun'] + t['skysun']).max(2) < 1e-4
                m, k = f.mean((0, 1)), whole.mean((0, 1))
                print('  %-8s %-8s exact %s found %s ratio %s | without sun patches %s | color %.2f, exact %.2f | point by point %.1f %%' % (mode, v['name'][2:], k.round(3), m.round(3), (m / k).round(2), (f[shade].mean(0) / whole[shade].mean(0)).round(2), wash(m), wash(k), 100 * np.abs(f - whole).mean() / k.mean()))
