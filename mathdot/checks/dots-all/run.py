"""Run on a disposable combined checkout with a tests-enabled linked editor."""
import argparse
import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Each test stem is paired with its real completion marker. No reference-mode args.
SPEC = {
    "cinematics": ("ConversationDirector3D", "director:CINEMATIC_TEST"),
    "crowds": ("Crowd3D", "native:NATIVE_CROWD assets:ASSET_CHECK"),
    "destruction": ("BreakGraph", "breakaway:crowd_event_usec="),
    "drifts": ("DriftField", "drift:DRIFT"),
    "forests": ("ForestTree3D", "native:native_checks="),
    "hair_motion": ("", "guide:GUIDE_CHECKS motion:minimum_clearance_m"),
    "hands": ("Hands3D HandGeometry", "hands:max_wrist_m= baker:baker_checks="),
    "impacts": ("Impacts3D", "impacts:transient_limited="),
    "living_air": ("MistGrid", "air:wake="),
    "living_faces": ("LivingFace3D", "face:checks_passed."),
    "locomotion": ("Locomotion3D MotionMatchTable", "locomotion:CHECKS gait:CHECKS motion:CHECKS path:CHECKS"),
    "masonry": ("", "masonry:MASONRY"),
    "meadows": ("MeadowBaker", "meadow:actual_instances="),
    "metahuman": ("CharacterImport", "face:FACE_PLAYER hair:HAIR_CARD import:IMPORT_checks= materials:MATERIAL_checks= report:REPORT_checks= skeleton:SKELETON_JOIN"),
    "natural_ground": ("", "author:AUTHOR_CHECKS ground:GROUND_CHECKS"),
    "physical_bodies": ("", "main:NATIVE_TEST"),
    "set_dressing": ("SetDressing", "dressing:DRESSING"),
    "small_life": ("SmallLife3D", "native:native_checks_passed."),
    "spells": ("SpellFX3D", "spells:SPELL_TEST"),
    "surface_liquids": ("SurfaceLiquids3D", "scene:scene_checks="),
    "windows": ("Window3D", "windows:Mode:_NATIVE"),
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--total-timeout", type=int, default=5400)
    args = parser.parse_args()
    if min(args.timeout, args.total_timeout) <= 0:
        parser.error("timeouts must be positive")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        parser.error("output must be empty (never reuse another run's evidence)")
    exe = str(args.engine.resolve())
    root = HERE.parents[2]
    rows = []
    deadline = time.monotonic() + args.total_timeout

    def step(label, argv, marker=None, blocked=None, cwd=None):
        row = dict(step=label, args=argv, status="UNRUN", exit=None)
        rows.append(row)
        remaining = deadline - time.monotonic()
        log = out / (label + ".log")
        if blocked or remaining <= 0:
            row["reason"] = blocked or "total timeout"
        else:
            try:
                with log.open("wb") as f:
                    result = subprocess.run([exe, *argv], cwd=cwd or HERE, stdout=f,
                                            stderr=subprocess.STDOUT, timeout=min(args.timeout, remaining))
                row["exit"] = result.returncode
                s = log.read_text(errors="replace")
                # Imports may contain renderer warnings; preserve complete output.
                ok = (result.returncode == 0 and (not marker or re.search(marker, s)) and
                      not re.search(r"SCRIPT ERROR:|Parse Error:|STOCK REFERENCE|reference=true", s, re.I))
                row["status"] = "PASS" if ok else "FAIL"
                if not ok:
                    row["reason"] = "inspect log for exit, script error or missing completion marker"
            except subprocess.TimeoutExpired:
                row.update(status="TIMEOUT", reason="command deadline exceeded")
            except OSError as e:
                row.update(reason=str(e))
        print(label, row["status"], flush=True)
        (out / "results.json").write_text(json.dumps(rows, indent=2))
        return row["status"] == "PASS"

    step("engine-tests", ["--headless", "--test"], r"\[doctest\] Status: SUCCESS!", cwd=root)
    for mod, (names, scripts) in SPEC.items():
        module = root / "modules" / ("mathdot_" + mod)
        project = module if mod in ("metahuman", "windows") else module / "demo"
        names = ["Mathdot" + n for n in names.split()]
        docs = True
        if names:
            for n in names:
                try:
                    c = ET.parse(module / "doc_classes" / (n + ".xml")).getroot()
                    assert c.tag == "class" and c.get("name") == n
                except (OSError, ValueError, ET.ParseError, AssertionError):
                    docs = False
            ready = step(mod + "-classdb", ["--headless", "--path", str(HERE / "probe"),
                        "--script", "res://classdb.gd", "--", *names], rf"CLASSDB_OK {len(names)}\b",
                        None if docs else "missing/malformed class documentation")
        else:
            ready = True
        imported = step(mod + "-import", ["--headless","--editor","--path",str(project),"--import"],
                        blocked=None if ready and (project/"project.godot").is_file() else "missing project or ClassDB gate")
        for spec in scripts.split():
            stem, mark = spec.split(":", 1)
            prefix = "demo/" if mod == "metahuman" else "tests/" if mod == "windows" else ""
            script = prefix + "test_" + stem + ".gd"
            cmd = ["--headless","--path",str(project),"--fixed-fps","60"]
            cmd += ["--","--test"] if stem == "main" else ["--script","res://" + script]
            # Markers encode spaces with underscores, except literal underscore identifiers.
            literal = {"CINEMATIC_TEST","NATIVE_CROWD","ASSET_CHECK","FACE_PLAYER","HAIR_CARD","SKELETON_JOIN","SPELL_TEST","minimum_clearance_m","crowd_event_usec="}
            pattern = mark if mark in literal else mark.replace("_", " ")
            step(mod + "-" + stem + "-fixture", cmd, re.escape(pattern), None if imported and
                 (stem == "main" or (project/script).is_file()) else "import failed or fixture absent")
    return int(any(r["status"] != "PASS" for r in rows))

if __name__ == "__main__":
    sys.exit(main())
