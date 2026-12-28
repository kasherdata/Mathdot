"""Run fixed headless editor regressions against a trusted local Mathdot binary."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, help="Trusted local executable")
    args = parser.parse_args()
    engine = Path(args.engine).expanduser().resolve()
    if not engine.is_file():
        parser.error("engine must be an existing local executable")
    root = Path(__file__).resolve().parent.parent
    checks = [
        ("headless-preview-callbacks", r"PREVIEW_RESULT callbacks=515 expected=515 retained=0 failures=0"),
        ("headless-save-preview", r"HEADLESS_SAVE_CHECKS=4 FAILED=0"),
    ]
    exit_code = 0
    for folder, expected in checks:
        with tempfile.TemporaryDirectory(prefix="mathdot-editor-regression-") as t:
            base = Path(t)
            project = base / "project"
            shutil.copytree(root / folder / "fixture", project,
                            ignore=shutil.ignore_patterns(".godot", "*.uid"))
            env = dict(os.environ)
            for key, dirname in (("XDG_DATA_HOME", "data"), ("XDG_CONFIG_HOME", "config"),
                                 ("XDG_CACHE_HOME", "cache"), ("APPDATA", "appdata"),
                                 ("LOCALAPPDATA", "localappdata")):
                p = base / dirname
                p.mkdir()
                env[key] = str(p)
            try:
                r = subprocess.run([str(engine), "--headless", "--editor", "--path", str(project)],
                                   env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, errors="replace", timeout=180, check=False)
                ok = r.returncode == 0 and re.search(expected, r.stdout) and "ERROR:" not in r.stdout
                print(f"{folder}: {'PASS' if ok else 'FAIL'} (exit {r.returncode})")
                if not ok:
                    print(r.stdout[-8000:])
                    exit_code = 1
            except subprocess.TimeoutExpired:
                print(f"{folder}: TIMEOUT")
                exit_code = 1
    return exit_code

if __name__ == "__main__":
    raise SystemExit(main())
