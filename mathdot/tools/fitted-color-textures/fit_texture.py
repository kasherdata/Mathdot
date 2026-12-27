#!/usr/bin/env python3
"""Offline bounded least-squares albedo texel and mip fitter, brief 135."""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import sparse
from scipy.ndimage import uniform_filter1d

MAX_PIXELS = 4_194_304
MAX_DIMENSION = 4096


def srgb_to_linear(v):
    v = np.asarray(v, dtype=np.float64)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def quantize(v):
    return np.rint(linear_to_srgb(v) * 255).astype(np.uint8)


def interpolation(n, m, boundary):
    """Map n coarse texels to m fine centers with a hardware-style linear read."""
    if boundary not in ("wrap", "clamp") or not 1 <= n <= m:
        raise ValueError("invalid interpolation dimensions/boundary")
    x = (np.arange(m, dtype=np.float64) + 0.5) * n / m - 0.5
    lo = np.floor(x).astype(np.int64)
    frac = x - lo
    indices = np.stack((lo, lo + 1), axis=1)
    if boundary == "wrap":
        indices %= n
    else:
        indices = np.clip(indices, 0, n - 1)
    return sparse.coo_matrix(
        (np.stack((1 - frac, frac), axis=1).ravel(),
         (np.repeat(np.arange(m), 2), indices.ravel())), shape=(m, n)
    ).tocsr()


def separable(y, x, image):
    h, w, c = image.shape
    t = (y @ image.reshape(h, w * c)).reshape(y.shape[0], w, c)
    return (x @ t.transpose(1, 0, 2).reshape(w, y.shape[0] * c)).reshape(
        x.shape[0], y.shape[0], c
    ).transpose(1, 0, 2)


def box_downsample(master, h, w):
    mh, mw, c = master.shape
    return master.reshape(h, mh // h, w, mw // w, c).mean(axis=(1, 3))


def box_blur(master, fy, fx, boundary):
    """Centered box at fine-texel centers; even width has half-weight endpoints."""
    mode = "wrap" if boundary == "wrap" else "nearest"
    out = master
    for axis, size in ((0, fy), (1, fx)):
        if size == 1:
            continue
        a = uniform_filter1d(out, size, axis=axis, mode=mode, origin=0)
        if size % 2 == 0:
            b = uniform_filter1d(out, size, axis=axis, mode=mode, origin=-1)
            a = 0.5 * (a + b)
        out = a
    return out


def fit(target, baseline, boundary, iterations):
    """Accelerated projected gradient for min ||Uy T Ux^T - target||², 0<=T<=1."""
    h, w, _ = baseline.shape
    mh, mw, _ = target.shape
    uy, ux = interpolation(h, mh, boundary), interpolation(w, mw, boundary)
    ay, ax = uy.T @ uy, ux.T @ ux
    rhs = separable(uy.T, ux.T, target)
    # Nonnegative symmetric Gram matrices: max row sum bounds spectral norm.
    lipschitz = float(np.asarray(ay.sum(axis=1)).max() * np.asarray(ax.sum(axis=1)).max())
    x = baseline.copy()
    y = x
    momentum = 1.0
    for _ in range(iterations):
        z = np.clip(y - (separable(ay, ax, y) - rhs) / lipschitz, 0, 1)
        next_momentum = (1 + np.sqrt(1 + 4 * momentum * momentum)) / 2
        y = z + (momentum - 1) / next_momentum * (z - x)
        x, momentum = z, next_momentum
    return x, uy, ux


def metrics(texels, target, uy, ux):
    reconstructed = separable(uy, ux, srgb_to_linear(texels / 255.0))
    linear_mse = float(np.mean((reconstructed - target) ** 2))
    srgb_mse = float(np.mean((linear_to_srgb(reconstructed) - linear_to_srgb(target)) ** 2))
    return linear_mse, srgb_mse


def psnr_gain(before, after):
    if after <= 0:
        return None # perfect reconstruction has infinite PSNR; JSON remains finite.
    if before <= 0:
        return None
    return float(10 * np.log10(before / after))


def bake(master_bytes, scale=1, boundary="wrap", iterations=60, strength=1.0):
    """Return candidate and box-reference RGB8 mip chains, plus per-level metrics."""
    if master_bytes.ndim != 3 or master_bytes.shape[2] != 3 or master_bytes.dtype != np.uint8:
        raise ValueError("master must be opaque RGB8")
    mh, mw = master_bytes.shape[:2]
    if mh * mw > MAX_PIXELS or max(mh, mw) > MAX_DIMENSION:
        raise ValueError(f"master exceeds {MAX_PIXELS} pixels or {MAX_DIMENSION} texels per axis")
    if boundary not in ("wrap", "clamp") or not 0 <= strength <= 1:
        raise ValueError("boundary must be wrap/clamp and strength within 0–1")
    if not all(s > 0 and (s & (s - 1)) == 0 for s in (mh, mw, scale)):
        raise ValueError("master dimensions and downscale factor must be powers of two")
    if scale > min(mh, mw) or not 1 <= iterations <= 300:
        raise ValueError("invalid downscale factor or iteration count (1–300)")
    master = srgb_to_linear(master_bytes / 255.0)
    h, w = mh // scale, mw // scale
    fitted, reference, report = [], [], []
    level = 0
    while True:
        baseline = box_downsample(master, h, w)
        baseline_bytes = quantize(baseline)
        if level == 0 and scale == 1:
            # At native resolution bilinear sampling at the master centers is exact.
            chosen = master_bytes.copy()
            baseline_bytes = master_bytes.copy()
            before = after = (0.0, 0.0)
            selected = "unchanged_top"
        else:
            target = master if level == 0 else box_blur(master, mh // h, mw // w, boundary)
            solution, uy, ux = fit(target, baseline, boundary, iterations)
            candidate = quantize(baseline + strength * (solution - baseline))
            before = metrics(baseline_bytes, target, uy, ux)
            proposal = metrics(candidate, target, uy, ux)
            # Quantization and display-space metric may undo a continuous fit's gain.
            # Keep the box baseline if either measured metric gets worse.
            if proposal[0] <= before[0] and proposal[1] <= before[1] and proposal != before:
                chosen, after, selected = candidate, proposal, "fitted"
            else:
                chosen, after, selected = baseline_bytes, before, "box"
        fitted.append(chosen)
        reference.append(baseline_bytes)
        report.append({"level": level, "width": w, "height": h, "selected": selected,
                       "linear_mse_box": before[0], "linear_mse_selected": after[0],
                       "srgb_mse_box": before[1], "srgb_mse_selected": after[1],
                       "srgb_psnr_gain_db": psnr_gain(before[1], after[1])})
        if h == 1 and w == 1:
            break
        h, w = max(1, h // 2), max(1, w // 2)
        level += 1
    return fitted, reference, report


def write_dds(path, levels):
    """Legacy uncompressed RGBA8 DDS; complete explicitly authored mip chain."""
    h, w = levels[0].shape[:2]
    # DDSD_CAPS | HEIGHT | WIDTH | PITCH | PIXELFORMAT | MIPMAPCOUNT
    flags = 0x2100F if len(levels) > 1 else 0x100F
    caps = 0x401008 if len(levels) > 1 else 0x1000
    header = b"DDS " + struct.pack("<31I", 124, flags, h, w, w * 4, 0, len(levels),
        *([0] * 11), 32, 0x41, 0, 32, 0xff, 0xff00, 0xff0000, 0xff000000,
        caps, 0, 0, 0, 0)
    with Path(path).open("xb") as out:
        out.write(header)
        for level in levels:
            rgba = np.empty((*level.shape[:2], 4), dtype=np.uint8)
            rgba[..., :3] = level
            rgba[..., 3] = 255
            out.write(rgba.tobytes())


def load_master(path):
    with Image.open(path) as image:
        if image.mode not in ("RGB", "RGBA") or "transparency" in image.info:
            raise ValueError("supply an opaque RGB/RGBA 8-bit sRGB image; indexed/transparent data is unsupported")
        if image.width * image.height > MAX_PIXELS or max(image.width, image.height) > MAX_DIMENSION:
            raise ValueError(f"master exceeds {MAX_PIXELS} pixels or {MAX_DIMENSION} texels per axis")
        if image.info.get("icc_profile"):
            raise ValueError("convert the embedded ICC profile to sRGB and export without it before fitting")
        data = np.asarray(image)
        if data.dtype != np.uint8 or (image.mode == "RGBA" and np.any(data[..., 3] != 255)):
            raise ValueError("only opaque 8-bit color is supported")
        return data[..., :3].copy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("output", type=Path, help="new uncompressed RGBA8 DDS with authored mips")
    parser.add_argument("--downscale", type=int, default=1, help="power-of-two top-level reduction")
    parser.add_argument("--boundary", choices=("wrap", "clamp"), default="wrap")
    parser.add_argument("--iterations", type=int, default=60)
    parser.add_argument("--strength", type=float, default=1.0, help="0=box; 1=full fit; reduce for hard-edge ringing")
    parser.add_argument("--baseline-out", type=Path, help="optional new box-filter DDS for comparison")
    args = parser.parse_args()
    try:
        outputs = [args.output] + ([args.baseline_out] if args.baseline_out else [])
        if any(p.suffix.lower() != ".dds" or p.exists() for p in outputs) or len({p.resolve() for p in outputs}) != len(outputs):
            raise ValueError("output paths must be distinct, new .dds files")
        master = load_master(args.master)
        fitted, baseline, report = bake(master, args.downscale, args.boundary, args.iterations, args.strength)
        write_dds(args.output, fitted)
        if args.baseline_out:
            write_dds(args.baseline_out, baseline)
        print(json.dumps({"boundary": args.boundary, "strength": args.strength, "levels": report}, indent=2, allow_nan=False))
    except (OSError, ValueError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
