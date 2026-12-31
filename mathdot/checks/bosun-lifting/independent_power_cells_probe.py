#!/usr/bin/env python3
"""Independent analytic decorative tile fixtures for the offline power-cell tool.

Default mode characterizes whether numeric strings/booleans are coerced by the
CLI. Use --require-strict-numeric-json to make those three cases strict
negative controls. No engine, rendering, network, or production output.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.dont_write_bytecode = True
import numpy as np
from scipy.spatial import ConvexHull


def decorative_tile():
    # Three rectangular segments of a unit decorative tile.
    return {
        "vertices": [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
                     [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]],
        "triangles": [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
                      [0, 1, 5], [0, 5, 4], [3, 7, 6], [3, 6, 2],
                      [0, 4, 7], [0, 7, 3], [1, 2, 6], [1, 6, 5]],
        "sites": [[.1, .5, .5], [.45, .5, .5], [.85, .5, .5]],
        "fractions": [.2, .3, .5],
    }


def transform(doc, order, scale, offset):
    n = copy.deepcopy(doc)
    n["vertices"] = (np.asarray(doc["vertices"]) * scale + offset).tolist()
    n["sites"] = (np.asarray(doc["sites"])[order] * scale + offset).tolist()
    n["fractions"] = np.asarray(doc["fractions"])[order].tolist()
    return n


def analytic_checks(tool, doc):
    bounds = [([0, 0, 0], [.2, 1, 1]), ([.2, 0, 0], [.5, 1, 1]),
              ([.5, 0, 0], [1, 1, 1])]
    rows = []
    for order in ([0, 1, 2], [2, 1, 0], [1, 2, 0]):
        for scale, offset in [(1., np.array([0., 0., 0.])),
                              (.125, np.array([2., -1., .5])),
                              (16., np.array([-16., 8., 4.]))]:
            result = tool.solve(transform(doc, order, scale, offset),
                                max_relative_error=1e-5)
            max_extent = max_volume = 0.
            assert len(result["cells"]) == 3
            for cell in result["cells"]:
                original = order[cell["id"]]
                vertices = (np.asarray(cell["vertices"]) - offset) / scale
                lo, hi = bounds[original]
                err = max(float(np.max(abs(vertices.min(axis=0) - lo))),
                          float(np.max(abs(vertices.max(axis=0) - hi))))
                volume = abs(ConvexHull(vertices).volume - doc["fractions"][original])
                max_extent = max(max_extent, err)
                max_volume = max(max_volume, volume)
            assert max_extent < 2e-5 and max_volume < 2e-5
            rows.append({"order": order, "scale": scale, "offset": offset.tolist(),
                         "max_extent_error": max_extent, "max_volume_error": max_volume})
    return rows


def run_cli_checks(tool_path, doc, require_strict):
    def mutated(fn):
        n = copy.deepcopy(doc)
        fn(n)
        return n

    cases = [
        ("valid", doc, "valid"),
        ("boolean_vertex", mutated(lambda d: d["vertices"][0].__setitem__(0, False)), "strict"),
        ("numeric_string_site", mutated(lambda d: d["sites"][0].__setitem__(0, "0.1")), "strict"),
        ("numeric_string_fraction", mutated(lambda d: d["fractions"].__setitem__(0, "0.2")), "strict"),
        ("nonnumeric_site", mutated(lambda d: d["sites"][0].__setitem__(0, "invalid")), "reject"),
        ("near_duplicate_sites", mutated(lambda d: d["sites"].__setitem__(1, [.10000005,.5,.5])), "reject"),
        ("bad_fraction_sum", mutated(lambda d: d["fractions"].__setitem__(0, .6)), "reject"),
        ("ultrathin_shell", mutated(lambda d: d.update(
             vertices=(np.asarray(d["vertices"]) * [1,1,1e-13]).tolist(),
             sites=(np.asarray(d["sites"]) * [1,1,1e-13]).tolist())), "reject"),
    ]
    rows = []
    with tempfile.TemporaryDirectory(prefix="power-cell-independent-") as directory:
        temp = Path(directory)
        for name, input_doc, kind in cases:
            input_file = temp / (name + ".json")
            output_file = temp / (name + "-output.json")
            if output_file.exists():
                raise FileExistsError(output_file)
            with input_file.open("x", encoding="utf-8") as f:
                json.dump(input_doc, f, allow_nan=False)
            completed = subprocess.run(
                [sys.executable, "-B", str(tool_path), str(input_file), str(output_file),
                 "--max-relative-error", "0.00001"],
                cwd=temp, capture_output=True, text=True, timeout=15, check=False)
            accepted = completed.returncode == 0 and output_file.is_file()
            rejected = completed.returncode == 2 and not output_file.exists()
            if kind == "valid":
                assert accepted, (name, completed.stderr)
            elif kind == "reject":
                assert rejected, (name, completed.stderr)
            else:
                assert accepted or rejected, (name, completed.stderr)
                if require_strict:
                    assert rejected, ("strict numeric JSON negative control", name, completed.stdout)
            rows.append({"case": name, "expected": kind, "returncode": completed.returncode,
                         "output_created": output_file.exists(),
                         "observed": "accepted" if accepted else "rejected",
                         "diagnostic": completed.stderr.strip()})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", type=Path,
                        default=Path(__file__).with_name("power_cells.py"))
    parser.add_argument("--require-strict-numeric-json", action="store_true")
    args = parser.parse_args()
    path = args.tool.resolve(strict=True)
    spec = importlib.util.spec_from_file_location("power_cells_under_test", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    doc = decorative_tile()
    analytic = analytic_checks(tool, doc)
    cases = run_cli_checks(path, doc, args.require_strict_numeric_json)
    data = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    print(json.dumps({"tool_git_blob": blob, "analytic": analytic, "cli": cases,
                      "strict_schema_characterization": {
                        "accepted_invalid_types": [r["case"] for r in cases
                            if r["expected"] == "strict" and r["observed"] == "accepted"],
                        "strict_required": args.require_strict_numeric_json},
                      "scope": "offline decorative geometry only; no engine or renderer claim"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
