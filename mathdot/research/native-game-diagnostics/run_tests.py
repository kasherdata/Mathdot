#!/usr/bin/env python3
"""Run only this disposable fixture's fixed cases, not arbitrary project code."""
import argparse
import json
import os
import pathlib
import re
import statistics
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PREFIX = "MATHDOT_DIAGNOSTICS "
MOD = 1 << 31

def verify_checksum(iterations):
    # Independently exponentiate an affine recurrence instead of running the
    # GDScript loop. Composition uses the known modulus 2^31.
    mul, add = 1, 0
    base_mul, base_add = 1664525, 1013904223
    n = iterations
    while n:
        if n & 1:
            mul = (base_mul * mul) % MOD
            add = (base_mul * add + base_add) % MOD
        base_add = (base_mul * base_add + base_add) % MOD
        base_mul = (base_mul * base_mul) % MOD
        n >>= 1
    checksum = 0
    for frame in range(13, 93):
        checksum ^= (mul * (frame + 101) + add) % MOD
    return checksum

def run(binary, variant, env):
    command = [binary, "--headless", "--path", str(HERE), "--fixed-fps", "60",
               "--script", "res://diagnostics.gd", "--", "--variant=" + variant]
    proc = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, timeout=20, env=env, check=False)
    if len(proc.stdout) > 32768:
        raise AssertionError("Synthetic fixture unexpectedly exceeded output limit")
    lines = proc.stdout.splitlines()
    summaries = [json.loads(line[len(PREFIX):]) for line in lines if line.startswith(PREFIX)]
    assert len(summaries) == 1, proc.stdout
    summary = summaries[0]
    expected_code = 3 if variant == "fault" else 2 if variant == "invalid" else 0
    assert proc.returncode == expected_code, (variant, proc.returncode, proc.stdout)
    if variant == "invalid":
        assert summary == {"schema": 1, "status": "invalid_variant"}
        return summary
    warnings = [line for line in lines if line.startswith("WARNING:")]
    errors = [line for line in lines if re.match(r"^(ERROR|SCRIPT ERROR):", line)]
    assert warnings == ["WARNING: MATHDOT_DIAGNOSTICS_EXPECTED_WARNING"], warnings
    assert errors == (["ERROR: MATHDOT_DIAGNOSTICS_EXPECTED_FAULT"] if variant=="fault" else []), errors
    assert summary["diagnostic_log_counts"] == {
        "fixture_expected_warning": len(warnings), "fixture_expected_fault": len(errors)}
    assert summary["status"] == ("fault" if variant == "fault" else "ok")
    assert summary["mode"] == "headless"
    assert summary["sample_process_callbacks"] == summary["sample_engine_process_frames"] == 80
    assert summary["sample_physics_callbacks"] == summary["sample_engine_physics_frames"] == 80
    assert summary["warmup_process_callbacks"] == 12
    assert summary["sample_frames_drawn"] == 0
    assert summary["gpu_frame_ms"] is None and summary["gpu_memory_bytes"] is None
    assert summary["gpu_status"] == "unavailable_headless"
    assert summary["workload_iterations_per_frame"] == (120000 if variant=="slow" else 12000)
    assert summary["workload_checksum"] == verify_checksum(summary["workload_iterations_per_frame"])
    fields = ["workload_elapsed_us", "engine_process_frame_ms", "engine_physics_frame_ms",
              "engine_static_allocated_bytes", "engine_static_peak_allocated_bytes"]
    for k in fields:
        data = summary[k]
        if k == "workload_elapsed_us":
            assert data is not None
            assert data["samples"] == 80 and data["median"] > 0
        if data is not None:
            assert 0 < data["samples"] <= 80
            assert 0 <= data["min"] <= data["median"] <= data["p95"] <= data["max"]
    current, peak = summary["engine_static_allocated_bytes"], summary["engine_static_peak_allocated_bytes"]
    assert (current is None) == (peak is None)
    if current is not None:
        assert peak["max"] >= current["max"] > 0
    assert summary["engine_object_count"] >= summary["engine_node_count"] >= 2
    return summary

def compare_elapsed(baseline, candidate, threshold=1.25):
    """Only scoped wall elapsed measurements are compared; missing is not zero."""
    if baseline is None or candidate is None:
        return {"status": "unavailable", "reason": "missing_measurement", "ratio": None}
    b, c = baseline["median"], candidate["median"]
    if b <= 0 or c <= 0:
        return {"status": "unavailable", "reason": "nonpositive_measurement", "ratio": None}
    ratio = c / b
    return {"status": "regression" if ratio > threshold else "within_threshold",
            "ratio": ratio, "threshold": threshold, "baseline_us": b, "candidate_us": c}

def comparison_selftest():
    assert compare_elapsed(None, {"median": 10})["ratio"] is None
    assert compare_elapsed({"median": 10}, None)["status"] == "unavailable"
    assert compare_elapsed({"median": 0}, {"median": 10})["reason"] == "nonpositive_measurement"
    assert compare_elapsed({"median": 10}, {"median": 10})["status"] == "within_threshold"
    assert compare_elapsed({"median": 10}, {"median": 20})["status"] == "regression"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--godot", default=os.environ.get("GODOT_BIN", "godot"),
                        help="Trusted test-harness-selected Godot executable, not an MCP argument")
    args = parser.parse_args()
    comparison_selftest()
    all_cases = []
    comparisons = []
    with tempfile.TemporaryDirectory(prefix="mathdot-diagnostics-") as temporary:
        env = os.environ.copy()
        for component in ["DATA", "CONFIG", "CACHE"]:
            d = pathlib.Path(temporary) / component.lower()
            d.mkdir()
            env["XDG_" + component + "_HOME"] = str(d)
        # Alternate pair order to reduce run-order bias.
        baseline, slow = [], []
        for pair in range(3):
            cases = ["baseline", "slow"] if pair % 2 == 0 else ["slow", "baseline"]
            pair_result = {v: run(args.godot, v, env) for v in cases}
            all_cases += list(pair_result.values())
            baseline.append(pair_result["baseline"]["workload_elapsed_us"]["median"])
            slow.append(pair_result["slow"]["workload_elapsed_us"]["median"])
            compare = compare_elapsed(pair_result["baseline"]["workload_elapsed_us"], pair_result["slow"]["workload_elapsed_us"])
            assert compare["status"] == "regression"
            comparisons.append(compare)
        ratios = [s/b for s,b in zip(slow, baseline)]
        assert statistics.median(ratios) >= 3.0, ratios
        all_cases += [run(args.godot, "fault", env), run(args.godot, "invalid", env)]
    print(json.dumps({"cases": len(all_cases), "baseline_median_us": baseline,
                      "slow_median_us": slow, "paired_ratios": ratios,
                      "median_paired_ratio": statistics.median(ratios),
                      "scoped_elapsed_comparisons": comparisons,
                      "comparison_selftests": 5, "samples": all_cases}, indent=2))

if __name__ == "__main__":
    main()
