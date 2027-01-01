#!/usr/bin/env python3
"""Record exact legacy native motion evidence without retaining large raw dumps.

Input is the existing project/main.gd and ball.gd binary format: uint32 point
count, that many rest float32 xyz positions, then complete float32 xyz frames.
The driver runs the approved existing dressed fixture or neutral half-ball.
These are displacement sanity metrics, not deformed surface volume or visual QA.
"""
import argparse
import hashlib
import json
import math
import pathlib
import struct

import numpy as np


def summarize(path: pathlib.Path, min_frames: int) -> dict:
    size = path.stat().st_size
    with path.open("rb") as f:
        header = f.read(4)
        if len(header) != 4:
            raise ValueError("missing count")
        n, = struct.unpack("<I", header)
        if not 1 <= n <= 2_000_000:
            raise ValueError(f"invalid point count {n}")
        frame_size = n * 3 * 4
        if size < 4 + frame_size or (size - 4) % frame_size != 0:
            raise ValueError("incomplete rest or motion frame")
        rest = f.read(frame_size)
        if not np.isfinite(np.frombuffer(rest, dtype="<f4")).all():
            raise ValueError("nonfinite rest point")
        count = (size - 4) // frame_size - 1
        if count < min_frames:
            raise ValueError(f"motion frames {count} < {min_frames}")
        raw = hashlib.sha256(header + rest)
        data = []
        for frame in range(count):
            block = f.read(frame_size)
            if len(block) != frame_size:
                raise ValueError("truncated motion frame")
            raw.update(block)
            xyz = np.frombuffer(block, dtype="<f4").reshape(n, 3).astype(np.float64)
            if not np.isfinite(xyz).all():
                raise ValueError(f"nonfinite displacement, frame {frame}")
            magnitude = np.linalg.norm(xyz, axis=1)
            data.append({"index": frame, "sha256": hashlib.sha256(block).hexdigest(),
                         "rms_m": float(np.sqrt(np.mean(magnitude**2))),
                         "mean_m": float(np.mean(magnitude)),
                         "max_m": float(np.max(magnitude)),
                         "p95_m": float(np.quantile(magnitude, .95))})
    if not data or max(row["max_m"] for row in data) <= 1e-8:
        raise ValueError("all-zero readback, cannot certify active simulation")
    return {"file": path.name, "points": n, "frames": count, "bytes": size,
            "raw_sha256": raw.hexdigest(), "rest_sha256": hashlib.sha256(rest).hexdigest(),
            "peak_max_m": max(row["max_m"] for row in data),
            "peak_rms_m": max(row["rms_m"] for row in data), "motion": data}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("moves", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    parser.add_argument("--min-frames", type=int, default=60)
    args = parser.parse_args()
    if args.min_frames < 1:
        raise ValueError("invalid minimum frame count")
    result = summarize(args.moves, args.min_frames)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print("LEGACY_MOVES_VALID", args.moves.name, result["points"], result["frames"],
          result["raw_sha256"], "peak_m", result["peak_max_m"])


if __name__ == "__main__":
    main()
