"""Generate the optional metal F82 integration moments.

This is an independent implementation of the GGX importance-sampling
integrals, based on Godot's existing DFG integration for environment lighting
and the published Hill/Heitz LTC split-norm construction for area lighting.
Requires NumPy only when regenerating the committed compressed table.
"""
from pathlib import Path
import argparse
import numpy as np
import zlib
import check as ref

N = 128
AREA_N = 64
NV_MIN = 1e-4


def ggx_terms(nv, roughness, phi, radial, correlated=False):
    a = roughness * roughness
    if correlated:
        a = max(a, 1e-5)
    elif a == 0:
        m = 1.0 - nv
        return np.array([m**5, 1.0, nv * m**6])
    nh = np.sqrt((1 - radial) / (1 + (a*a - 1) * radial))
    hx = np.sqrt(np.maximum(0, 1 - nh*nh)) * np.cos(phi)
    vh = np.clip(hx * np.sqrt(1 - nv*nv) + nh * nv, 0, 1)
    nl = np.maximum(0, 2 * vh * nh - nv)
    if correlated:
        sv = np.sqrt(nv*nv + a*a*(1-nv*nv))
        sl = np.sqrt(nl*nl + a*a*(1-nl*nl))
        w = 2 * vh * nl / (nh * (nl * sv + nv * sl))
    else:
        k = roughness*roughness / 2
        w = nl / (nl * (1-k) + k) * nv / (nv * (1-k) + k) * vh / (nh * nv)
    m = 1-vh
    return np.array([np.mean(w*m**5), np.mean(w), np.mean(w*vh*m**6)])


def environment_table(samples=16384):
    sequence = np.arange(samples, dtype=np.uint32)
    phi = 2*np.pi * sequence.astype(float) / samples
    radial = ref.radical_inverse(sequence)
    coordinates = np.linspace(0, 1, N)**2
    table = np.array([[ggx_terms(NV_MIN + (1-NV_MIN)*v, r, phi, radial)
                       for v in coordinates] for r in coordinates])
    return table


def area_table():
    # Original LTC lookup parameterizes rows by sqrt(1 - cos(theta)).
    # Compare independent B and A moments to the existing fitted table;
    # retain the original matrix and amplitudes, add only C.
    phi, radial = np.meshgrid(2*np.pi*(np.arange(128)+.5)/128,
                              (np.arange(128)+.5)/128, indexing="ij")
    phi, radial = phi.ravel(), radial.ravel()
    uv = np.linspace(0.0, 1.0, AREA_N)
    return np.array([[ggx_terms(max(1-v*v, np.cos(1.57)), r, phi, radial, True)
                      for r in uv] for v in uv])


def bilinear(table, nv, roughness):
    x = np.sqrt(np.clip((nv-NV_MIN)/(1-NV_MIN), 0, 1)) * (N-1)
    y = np.sqrt(np.clip(roughness, 0, 1)) * (N-1)
    i, j = int(x), int(y)
    u, v = x-i, y-j
    ii, jj = min(i+1, N-1), min(j+1, N-1)
    return (1-v)*((1-u)*table[j,i] + u*table[j,ii]) + v*((1-u)*table[jj,i] + u*table[jj,ii])


def verify(env, area, old):
    # A and B are independently integrated from the original geometry;
    # they are not silently replaced in the original area-light table.
    discrepancy = np.abs(area[:, :, :2] - old[:, :, [2, 1]])
    print("Area LTC reference moments max A,B", discrepancy.max(axis=(0,1)),
          "mean", discrepancy.mean(axis=(0,1)))
    assert discrepancy.mean(axis=(0,1)).max() < 0.01
    assert np.all(env >= -1e-12)
    assert np.all(env[:,:,2] <= env[:,:,0]*0.25+1e-8)
    assert np.all(area[:,:,2] <= area[:,:,0]*0.25+1e-8)
    rng = np.random.default_rng(119)
    points = [(nv, r) for nv in np.geomspace(NV_MIN, 1, 26)
              for r in np.r_[0, np.geomspace(.001, 1, 20)]]
    points += list(zip(rng.uniform(NV_MIN, 1, 256), rng.uniform(0,1,256)))
    idx = ref.optical_constants("Fe")
    f0, f82 = ref.rgb(idx, 1.0), ref.rgb(idx, 1/7)
    a = ref.coefficient(f0, f82)
    sequence = np.arange(65536, dtype=np.uint32)
    phi = 2*np.pi*sequence.astype(float)/len(sequence)
    radial = ref.radical_inverse(sequence)
    errors = []
    component_errors = []
    for nv,r in points:
        actual = bilinear(env, nv, r)
        truth = ggx_terms(nv,r,phi,radial)
        component_errors.append(np.abs(actual-truth))
        p = f0*actual[1] + (1-f0)*actual[0] - a*actual[2]
        q = f0*truth[1] + (1-f0)*truth[0] - a*truth[2]
        errors.append(np.linalg.norm(ref.lab(p)-ref.lab(q)))
    i = int(np.argmax(errors))
    print("Environment ABC max absolute moments", np.max(component_errors,axis=0))
    print("Environment iron Delta E76 vs direct high-sample integral: max",
          max(errors), "p95", np.quantile(errors,.95), "at", points[i])
    # Integral error is on the BRDF weight, not a scene color.
    assert max(errors) < 1.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--old-ltc", type=Path, required=True)
    args = parser.parse_args()
    old = np.frombuffer(args.old_ltc.read_bytes()[148:], dtype="<f4").reshape(64,64,4)
    env = environment_table().astype("<f4")
    area = area_table().astype("<f4")
    verify(env, area, old)
    # Constrain C_area only against the retained source A and B moments
    # so the new amplitude cannot violate the nonnegative basis bounds.
    c = np.minimum(area[:,:,2], np.minimum(old[:,:,2]*0.25, old[:,:,1]/17.651384602194792))
    payload = env.tobytes() + c.astype("<f4").tobytes()
    args.output.write_bytes(zlib.compress(payload, level=9))
    print("Generated", len(payload), "raw bytes,", args.output.stat().st_size, "compressed")

if __name__ == "__main__":
    main()
