"""CPU reference, not an engine shader or a rendered-scene verification.

Run: python mathdot/checks/metal-fresnel/check.py (NumPy required).
"""
from pathlib import Path
import numpy as np

DATA = Path(__file__).parent / "data"
WAVELENGTHS = np.arange(380, 731, 5, dtype=float)

# Wyman, Sloan, Shirley (2013), analytic fits to CIE XYZ. D65 samples
# are interpolated at 5 nm. Normalize to a white D65 reflector.
def gaussian(center, left, right):
    distance = WAVELENGTHS - center
    return np.exp(-0.5 * (distance / np.where(distance < 0, left, right)) ** 2)

xyz = np.array([
    1.056 * gaussian(599.8, 37.9, 31.0) + 0.362 * gaussian(442.0, 16.0, 26.7) - 0.065 * gaussian(501.1, 20.4, 26.2),
    0.821 * gaussian(568.8, 46.9, 40.5) + 0.286 * gaussian(530.9, 16.3, 31.1),
    1.217 * gaussian(437.0, 11.8, 36.0) + 0.681 * gaussian(459.0, 26.0, 13.8),
])
d65 = np.interp(WAVELENGTHS, np.arange(380, 731, 10), [
    50, 54.6, 82.8, 91.5, 93.4, 86.7, 104.9, 117, 117.8, 114.9,
    115.9, 108.8, 109.4, 107.8, 104.8, 107.7, 104.4, 104, 100, 96.3,
    95.8, 88.7, 90, 89.6, 87.7, 83.3, 83.7, 80, 80.2, 82.3, 78.3,
    69.7, 71.6, 74.3, 61.6, 69.9,
])
srgb = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.204, 1.057]])
white = np.array([0.9505, 1.0, 1.089])
weights = xyz * d65
weights /= weights[1].sum()
rgb_weights = srgb @ np.diag(white / weights.sum(axis=1)) @ weights
rgb_weights /= rgb_weights.sum(axis=1, keepdims=True)


def optical_constants(metal):
    rows = []
    for line in (DATA / f"{metal}.yml").read_text().splitlines():
        parts = line.strip().split()
        if len(parts) == 3:
            try:
                rows.append([float(value) for value in parts])
            except ValueError:
                pass
    table = np.array(rows)
    wavelengths = 1000 * table[:, 0]
    assert wavelengths[0] <= WAVELENGTHS[0] and wavelengths[-1] >= WAVELENGTHS[-1]
    return np.interp(WAVELENGTHS, wavelengths, table[:, 1]) + 1j * np.interp(WAVELENGTHS, wavelengths, table[:, 2])


def exact_reflectance(index, cosine):
    # Two Fresnel polarizations averaged for unpolarized light.
    transmitted_cosine = np.sqrt(1 - (1 - cosine ** 2) / index ** 2 + 0j)
    r_s = (cosine - index * transmitted_cosine) / (cosine + index * transmitted_cosine)
    r_p = (index * cosine - transmitted_cosine) / (index * cosine + transmitted_cosine)
    return 0.5 * (np.abs(r_s) ** 2 + np.abs(r_p) ** 2)


def rgb(index, cosine):
    return exact_reflectance(index, cosine) @ rgb_weights.T


def lab(colors):
    relative = (np.maximum(colors, 0.0) @ np.linalg.inv(srgb).T) / white
    f = np.where(relative > 0.008856, np.cbrt(relative), 7.787 * relative + 16 / 116)
    return np.stack((116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])), axis=-1)


def schlick(f0, c):
    return f0 + (1 - f0) * (1 - c) ** 5


def coefficient(f0, f82):
    return (schlick(f0, 1 / 7) - f82) / ((1 / 7) * (6 / 7) ** 6)


def corrected(f0, f82, c):
    return np.clip(schlick(f0, c) - coefficient(f0, f82) * c * (1 - c) ** 6, 0, 1)


def verify_metals():
    cosines = np.cos(np.radians(np.arange(0, 90.001, 0.05)))[:, None]
    for metal in ("Fe", "Cr", "Ti", "Ni"):
        index = optical_constants(metal)
        truth = rgb(index, cosines)
        f0 = rgb(index, 1.0)
        f82 = rgb(index, 1 / 7)
        usual = schlick(f0, cosines)
        fitted = corrected(f0, f82, cosines)
        max_error = lambda estimate: np.linalg.norm(lab(estimate) - lab(truth), axis=-1).max()
        original_error, corrected_error = max_error(usual), max_error(fitted)
        assert np.max(np.abs(corrected(f0, f82, 1.0) - f0)) < 1e-12
        assert np.max(np.abs(corrected(f0, f82, 1 / 7) - f82)) < 1e-12
        assert np.max(np.abs(corrected(f0, f82, 0.0) - 1.0)) < 1e-12
        assert corrected_error < original_error
        if metal == "Fe":
            assert corrected_error < 1.0 and original_error > 8.0
        print(f"{metal}: Schlick worst Delta E76={original_error:.4f}, F82={corrected_error:.4f}")
    return rgb(optical_constants("Fe"), 1.0), rgb(optical_constants("Fe"), 1 / 7)


def radical_inverse(bits):
    # Van der Corput radical inverse; this is an established bit permutation.
    bits = (bits << 16) | (bits >> 16)
    for amount, mask in [(1, 0x55555555), (2, 0x33333333), (4, 0x0F0F0F0F), (8, 0x00FF00FF)]:
        bits = ((bits & mask) << amount) | ((bits >> amount) & mask)
    return bits.astype(float) / 2**32


def integrated_terms(ndotv, roughness, samples):
    # CPU equivalent of Forward+'s split-sum weighting. C is the extra
    # coefficient needed to integrate the F82 correction over the GGX lobe.
    u = np.arange(samples, dtype=np.uint32)
    v = radical_inverse(u)
    phi = 2 * np.pi * u.astype(float) / samples
    a = roughness ** 2
    nh = np.sqrt((1 - v) / (1 + (a * a - 1) * v))
    hx = np.sqrt(np.maximum(0, 1 - nh * nh)) * np.cos(phi)
    vh = np.maximum(0, hx * np.sqrt(1 - ndotv * ndotv) + nh * ndotv)
    nl = np.maximum(0, 2 * vh * nh - ndotv)
    k = roughness * roughness / 2
    gl = nl / (nl * (1 - k) + k)
    gv = ndotv / (ndotv * (1 - k) + k)
    vis = gl * gv * vh / (nh * ndotv)
    A = np.mean((1 - vh) ** 5 * vis)
    B = np.mean(vis)
    C = np.mean(vh * (1 - vh) ** 6 * vis)
    assert 0.0 <= C <= min(B * (1 / 7) * (6 / 7) ** 6, A * 0.25) + 1e-12
    return A, B, C


def verify_environment(f0, f82):
    worst = (0.0, None)
    for roughness in (0.02, 0.1, 0.25, 0.5, 0.75, 1.0):
        for ndotv in np.linspace(0.02, 1.0, 50):
            A, B, C = integrated_terms(ndotv, roughness, 16384)
            s = f0 * B + (1 - f0) * A
            a = coefficient(f0, f82)
            truth = s - a * C
            # A tempting shortcut: evaluate the correction at the view
            # cosine and scale by total visibility instead of integrating it.
            approx = s - a * (ndotv * (1 - ndotv) ** 6 * B)
            error = float(np.linalg.norm(lab(approx) - lab(truth)))
            if error > worst[0]:
                worst = error, (roughness, ndotv)
    print(f"View-angle correction instead of GGX integral: worst Delta E76={worst[0]:.4f}, roughness={worst[1][0]}, NdotV={worst[1][1]:.2f}")
    assert worst[0] > 1.0, "An extra integrated coefficient is necessary at some roughness/angle combinations."


if __name__ == "__main__":
    verify_environment(*verify_metals())
