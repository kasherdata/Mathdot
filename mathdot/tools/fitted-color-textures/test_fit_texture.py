"""Independent small dense oracle and public CLI/DDS regression."""
import itertools
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import lsq_linear

import fit_texture as ft


def dense_axis(n, m, boundary):
    # Independently evaluate a single basis texel at a time.
    out = np.zeros((m, n))
    for j in range(m):
        center = (j + 0.5) / m * n - 0.5
        for i in range(n):
            if boundary == "wrap":
                out[j, i] = sum(max(0, 1 - abs(center - i - shift*n)) for shift in (-1, 0, 1))
            else:
                out[j, i] = sum(max(0, 1 - abs(center - k)) for k in (-1, *range(n), n)
                                if min(n - 1, max(0, k)) == i)
    return out


def direct_blur(master, fy, fx, boundary):
    def kernel(size):
        radius = size / 2
        return [(offset, max(0, min(offset + .5, radius) - max(offset - .5, -radius))/size)
                for offset in range(-size, size + 1)]
    h, w, _ = master.shape
    out = np.zeros_like(master)
    index = (lambda x, n: x % n) if boundary == "wrap" else (lambda x, n: min(n-1, max(0, x)))
    for y, x in itertools.product(range(h), range(w)):
        for (dy, wy), (dx, wx) in itertools.product(kernel(fy), kernel(fx)):
            out[y, x] += wy * wx * master[index(y+dy, h), index(x+dx, w)]
    return out


class TextureFitTest(unittest.TestCase):
    def test_interpolation_and_blur(self):
        rng = np.random.default_rng(135)
        for boundary, (n, m) in itertools.product(("wrap", "clamp"), ((1, 8), (2, 4), (3, 11), (4, 4), (7, 13))):
            got = ft.interpolation(n, m, boundary).toarray()
            np.testing.assert_allclose(got, dense_axis(n, m, boundary), atol=1e-14)
            np.testing.assert_allclose(got.sum(axis=1), 1)
        target = rng.random((5, 9, 3))
        for boundary, (fy, fx) in itertools.product(("wrap", "clamp"), ((1, 1), (2, 4), (3, 5), (4, 8))):
            np.testing.assert_allclose(ft.box_blur(target, fy, fx, boundary), direct_blur(target, fy, fx, boundary), atol=1e-14)

    def test_fit_against_dense_lsq(self):
        rng = np.random.default_rng(353)
        worst = 0.0
        for boundary, h, w in itertools.product(("wrap", "clamp"), (1, 2, 4), (1, 2, 4)):
            mh, mw = h * 4, w * 2
            d = np.kron(dense_axis(h, mh, boundary), dense_axis(w, mw, boundary))
            for _ in range(4):
                target = rng.random((mh, mw, 3))
                base = ft.box_downsample(target, h, w)
                actual, _, _ = ft.fit(target, base, boundary, 60)
                for c in range(3):
                    b = target[..., c].ravel()
                    optimum = lsq_linear(d, b, bounds=(0, 1), lsmr_tol=1e-14, tol=1e-14).x
                    oracle = np.mean((d @ optimum - b)**2)
                    observed = np.mean((d @ actual[..., c].ravel() - b)**2)
                    worst = max(worst, observed - oracle)
                    self.assertLessEqual(observed - oracle, 2e-8)
                    self.assertTrue(np.all((actual >= 0) & (actual <= 1)))
        print("Dense bounded least-squares objective gap max:", worst)

    def test_known_exact_recovery(self):
        rng = np.random.default_rng(33)
        for boundary in ("wrap", "clamp"):
            truth = rng.uniform(.15, .85, size=(4, 8, 3))
            target = np.einsum("ij,jkc,lk->ilc", dense_axis(4, 16, boundary), truth, dense_axis(8, 32, boundary))
            actual, _, _ = ft.fit(target, ft.box_downsample(target, 4, 8), boundary, 120)
            np.testing.assert_allclose(actual, truth, atol=2e-5)

    def test_mips_and_fallback(self):
        rng = np.random.default_rng(56)
        master = rng.integers(0, 256, size=(16, 32, 3), dtype=np.uint8)
        for boundary, scale in itertools.product(("wrap", "clamp"), (1, 2, 4)):
            got, baseline, report = ft.bake(master, scale, boundary, 60)
            self.assertEqual(got[-1].shape, (1, 1, 3))
            if scale == 1:
                np.testing.assert_array_equal(got[0], master)
            for fitted, box, row in zip(got, baseline, report):
                self.assertEqual(fitted.shape, box.shape)
                self.assertLessEqual(row["linear_mse_selected"], row["linear_mse_box"])
                self.assertLessEqual(row["srgb_mse_selected"], row["srgb_mse_box"])

    def test_zero_strength(self):
        rng = np.random.default_rng(51)
        master = rng.integers(0, 256, (32, 16, 3), dtype=np.uint8)
        got, box, _ = ft.bake(master, 2, "clamp", strength=0.0)
        for a, b in zip(got, box):
            np.testing.assert_array_equal(a, b)

    def test_cli(self):
        rng = np.random.default_rng(14)
        master = rng.integers(0, 256, (32, 64, 3), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            src, out = temp / "master.png", temp / "fitted.dds"
            Image.fromarray(master).save(src)
            cmd = [sys.executable, str(Path(ft.__file__).resolve()), str(src), str(out),
                   "--downscale", "2", "--boundary", "clamp"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            levels, _, _ = ft.bake(master, 2, "clamp")
            self.assertEqual(out.read_bytes()[:4], b"DDS ")
            self.assertEqual(len(out.read_bytes()[128:]), sum(x.shape[0]*x.shape[1]*4 for x in levels))
            result2 = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(result2.returncode, 0, "Must refuse to overwrite")
            with Image.open(out) as image:
                np.testing.assert_array_equal(np.asarray(image)[..., :3], levels[0])
            transparent = temp / "transparent.png"
            Image.fromarray(np.zeros((8, 8, 4), dtype=np.uint8)).save(transparent)
            self.assertNotEqual(subprocess.run([sys.executable, str(Path(ft.__file__).resolve()), str(transparent),
                str(temp / "invalid.dds")], capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
