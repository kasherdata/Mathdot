"""Run Mathdot's fixed standalone PC labs without opening the editor.

This runner tests project scripts and shader-language startup in headless mode,
not GPU rendering/visual performance. No network, shell or user game project.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

LABS = {
    "character-focus": ("frontier-rendering-labs/character-focus", [
        ("startup", ["--quit-after", "2"], "FOCUS_HEADLESS_READY"),
        ("budget", ["--script", "test_budget.gd"], "FOCUS_BUDGET_TESTS=7 PASS"),
        ("sim", ["--script", "sim_budget.gd"], "FOCUS_NATIVE_SIM="),
    ]),
    "procedural-veins": ("frontier-rendering-labs/procedural-veins", [
        ("startup", ["--quit-after", "2"], None),
        ("coefficients", ["--script", "test_coefficients.gd"], "COEFFICIENTS_TEST="),
    ]),
    "reflection-cavity": ("frontier-rendering-labs/reflection-cavity", [
        ("startup", ["--quit-after", "2"], None),
        ("selftest", ["--", "--self-test"], "CAVITY SELFTEST cases=64 accepted=63 failures=0"),
    ]),
    "angular-glint": ("frontier-rendering-followup/angular-glint-lab", [
        ("startup", ["--quit-after", "2"], "ANGULAR_GLINT_LAB_MATERIALS=16"),
    ]),
}
ERROR = re.compile(r"^\s*(?:SCRIPT ERROR:|SHADER ERROR:|ERROR:)", re.MULTILINE)


def run_check(engine: str, project: Path, arguments: list[str], log: Path,
              env: dict[str, str], marker: str | None, timeout: int) -> dict:
    start = time.monotonic()
    timed_out = False
    try:
        with log.open("wb") as stream:
            cp = subprocess.run([engine, "--headless", "--path", str(project), *arguments],
                                cwd=project, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                timeout=timeout, check=False)
        rc = cp.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        rc = -1
    except OSError as exc:
        log.write_text(f"Engine startup failed: {type(exc).__name__}\n", encoding="utf-8")
        rc = -1
    found = marker is None
    error = False
    with log.open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            found |= marker is not None and marker in line
            error |= bool(ERROR.search(line))
    return {"returncode": rc, "timeout": timed_out, "error_diagnostic": error,
            "expected_marker_found": found, "passed": rc == 0 and found and not error,
            "seconds": round(time.monotonic() - start, 3), "log": log.name}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", default="godot", help="Explicit local Godot/Mathdot executable or PATH name")
    ap.add_argument("--lab", choices=LABS, action="append", help="Repeat for selected labs; default all")
    ap.add_argument("--output", type=Path, help="New results directory; will never overwrite existing results")
    ap.add_argument("--timeout", type=int, default=90, choices=range(10, 601), metavar="10..600")
    args = ap.parse_args()
    engine = shutil.which(args.engine)
    if not engine:
        ap.error("Godot/Mathdot executable not found; pass --engine with the executable path")
    engine = str(Path(engine).resolve())
    research = Path(__file__).resolve().parent
    output = args.output.resolve() if args.output else Path(tempfile.mkdtemp(prefix="mathdot-pc-tests-"))
    if args.output:
        output.mkdir(parents=True, exist_ok=False)
    selected = list(dict.fromkeys(args.lab or LABS))
    results: dict[str, object] = {"mode": "headless_cpu_and_shader_parser", "gpu_validation": False, "checks": []}
    with tempfile.TemporaryDirectory(prefix="mathdot-test-work-") as tmp:
        transient = Path(tmp)
        for lab in selected:
            relative, checks = LABS[lab]
            source = research / relative
            if not (source / "project.godot").is_file():
                ap.error(f"Standalone test project unavailable: {relative}")
            # Only the known standalone research projects are copied. Their test caches
            # and generated output never modify the original repository or a game.
            if any(p.is_symlink() for p in source.rglob("*") if ".godot" not in p.parts):
                ap.error(f"Symlink encountered in standalone test project: {relative}")
            project = transient / lab / "project"
            shutil.copytree(source, project, ignore=shutil.ignore_patterns(".godot", "*.tmp", "__pycache__"))
            profile = transient / lab / "profile"
            for subdir in ("config", "data", "cache"):
                (profile / subdir).mkdir(parents=True)
            env = os.environ.copy()
            env.update(XDG_CONFIG_HOME=str(profile / "config"), XDG_DATA_HOME=str(profile / "data"),
                       XDG_CACHE_HOME=str(profile / "cache"))
            if os.name == "nt":
                env.update(APPDATA=str(profile / "config"), LOCALAPPDATA=str(profile / "data"))
            for name, arguments, marker in checks:
                row = run_check(engine, project, arguments, output / f"{lab}-{name}.log", env, marker, args.timeout)
                row.update(lab=lab, check=name)
                results["checks"].append(row)
                print(f"{lab}/{name}: {'PASS' if row['passed'] else 'FAIL'}")
    results["passed"] = all(x["passed"] for x in results["checks"])
    (output / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Results: {output}")
    return 0 if results["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
