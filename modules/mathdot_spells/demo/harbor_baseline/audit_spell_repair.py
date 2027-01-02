#!/usr/bin/env python3
"""Audit actual native harbor spell fixture artifacts. No visual quality pass claim."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

KINDS = {"arcane_orb_fire_slot": 3, "ice_bloom": 8, "holy_light": 10, "shockwave": 0}
PRESETS = {3: "Fire orb", 8: "Ice bloom", 10: "Holy light", 0: "Shockwave"}
PHASES = {"gather": (0, .20), "release": (1, .46), "hit": (2, .63)}
LIGHTING = ("low_sun", "night")
VIEWS = ("gameplay14m", "close3p2m")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def delta(a, b):
    d = np.abs(a.astype(np.int16) - b.astype(np.int16))
    return {"mean_rgb_codes": float(d.mean()),
            "p95_rgb_codes": float(np.percentile(d, 95)),
            "pixels_max_channel_gt_5_fraction": float((d.max(axis=2) > 5).mean())}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--engine-sha", required=True, help="Actual pinned linked native Mathdot checkout SHA")
    p.add_argument("--output", type=Path)
    p.add_argument("--baseline", type=Path, required=True, help="Original 56 native artifact directory")
    args = p.parse_args()
    root = args.folder
    r = json.loads((root / "spell_repair.json").read_text())
    need(len(args.engine_sha) == 40 and r["engine"]["hash"] == args.engine_sha, "wrong linked engine identity")
    need(r["native"] is True and r["renderer"] == "forward_plus" and r["driver"] == "vulkan" and r["display"].lower() != "headless", "not actual native Forward+ Vulkan display")
    need(r["checks"] > 0, "missing native checks")
    records = r["records"]
    need(len(records) == 56, "wrong frame count")
    metadata = {x["filename"]: x for x in records}
    need(len(metadata) == 56, "duplicate filename")
    expected = set()
    controls = {}
    results = []
    for light in LIGHTING:
        for view in VIEWS:
            suffix = view + "_" + light
            control = "ordinary_" + suffix + ".png"
            expected.add(control)
            controls[(view, light)] = control
            m = metadata[control]
            need(m["mode"] == "ordinary_no_spell" and "effect" not in m, "ordinary control includes effect")
            need(m["view"] == view and m["lighting"] == light and m["glow_enabled"] is True, "ordinary control state")
            for label, kind in KINDS.items():
                for name, (phase, elapsed) in PHASES.items():
                    filename = label + "_" + name + "_" + suffix + ".png"
                    expected.add(filename)
                    x = metadata[filename]
                    s = x["effect"]
                    need(x["mode"] == "repaired_effect" and x["view"] == view and x["lighting"] == light and x["label"] == label and x["phase_name"] == name, "effect record mismatch")
                    need(s["native_class"] == "MathdotSpellFX3D" and s["kind"] == kind and s["preset_name"] == PRESETS[kind] and s["seed"] == kind + 17 and s["quality"] == 2, "native preset mismatch")
                    need(s["phase"] == phase and abs(s["elapsed"] - elapsed) < 1e-6 and 0 < s["alpha"] <= 1, "wrong native phase/elapsed")
                    need(s["light_visible"] is True and s["body_visible"] is False and s["authored_visible"] is True and s["light_energy"] > 0 and abs(s["light_radius"] - 3.8) < 1e-5 and s["shadows"] is False, "native light state")
                    need(s["legacy_hidden_body_triangles"] > 0 and math.isfinite(s["scale"]), "mesh state")
                    need(s["overlay_visible"] is False and s["crystal_instances"] == (11 if kind==8 else 0), "unexpected native effect overlay")
                    expected_counts = [28,16,6 if kind==3 else 2,2]
                    need([b["instances"] for b in s["batches"]] == expected_counts, "actual MultiMesh allocation count")
                    need(all(0 <= b["nonzero_alpha"] <= b["instances"] for b in s["batches"]) and s["batches"][0]["nonzero_alpha"] > 0 and s["batches"][1]["nonzero_alpha"] > 0, "actual nonzero sprite alpha")
                    wanted = {3:[1,.36,.08],8:[.55,.9,1],10:[1,.87,.54],0:[.55,.86,1]}[kind]
                    need(np.allclose(s["light_color"], wanted, rtol=0, atol=1e-6), "wrong actual native RGB")
                    if light == "night" and view == "close3p2m" and name == "hit":
                        lf = label + "_light_only_hit_" + suffix + ".png"
                        expected.add(lf)
                        y = metadata[lf]
                        need(y["mode"] == "native_light_only" and y["phase_name"] == "hit" and y["view"] == view and y["lighting"] == light and y["label"] == label, "light-only record mismatch")
                        ref = dict(s)
                        ref["body_visible"] = False
                        ref["overlay_visible"] = False
                        ref["authored_visible"] = False
                        need(y["effect"] == ref, "light-only differs from native hit state beyond hidden meshes")
    need(set(metadata) == expected and {f.name for f in root.glob("*.png")} == expected, "image set mismatch")
    images = {}
    for name in sorted(expected):
        m = metadata[name]
        control = metadata[controls[(m["view"], m["lighting"])]]
        for f in ("camera_position", "camera_target", "camera_fov", "hero_position", "spell_origin", "glow_enabled"):
            need(m[f] == control[f], "unmatched native control " + f)
        dist = np.linalg.norm(np.array(m["camera_position"]) - np.array(m["camera_target"]))
        need(abs(dist - (14 if m["view"] == "gameplay14m" else 3.2)) < 1e-5, "wrong camera distance")
        n = root / name
        need(digest(n) == m["sha256"], "image digest mismatch")
        with Image.open(n) as im:
            need(im.size == (960, 540) and im.format == "PNG", "not native 960x540 PNG")
            images[name] = np.asarray(im.convert("RGB")).copy()
    for view in VIEWS:
        for light in LIGHTING:
            suffix = view + "_" + light
            base = images[controls[(view, light)]]
            for label in KINDS:
                for name in PHASES:
                    filename = label + "_" + name + "_" + suffix + ".png"
                    results.append({"view": view, "lighting": light, "spell": label, "phase": name, "mode": "repaired_effect_vs_no_spell", **delta(images[filename], base)})
                if light == "night" and view == "close3p2m":
                    filename = label + "_light_only_hit_" + suffix + ".png"
                    results.append({"view": view, "lighting": light, "spell": label, "phase": "hit", "mode": "native_light_only_vs_no_spell", **delta(images[filename], base)})
    # Old linked-engine baseline has already passed the independent original
    # auditor. Recheck every digest and matching camera/light/timing here.
    old = json.loads((args.baseline / "spell_baseline.json").read_text())
    need(old["native"] and old["renderer"]=="forward_plus" and old["driver"]=="vulkan" and old["engine"]["hash"] == args.engine_sha, "old baseline was not same linked native engine")
    old_records = {x["filename"]: x for x in old["records"]}
    need(set(old_records)==expected, "old baseline names differ")
    comparisons=[]
    for name in sorted(expected):
        m, previous = metadata[name], old_records[name]
        for k in ("camera_position","camera_target","camera_fov","hero_position","spell_origin","glow_enabled","view","lighting"):
            need(m[k]==previous[k], "old/new unmatched " + k + " " + name)
        if "effect" in m:
            for k in ("native_class","kind","seed","quality","elapsed","phase","progress","alpha","scale","light_energy","light_radius","light_position","light_visible","shadows"):
                need(m["effect"][k]==previous["effect"][k], "changed native timing/light geometry " + k)
            if m["effect"]["kind"] not in (3,10):
                need(m["effect"]["light_color"]==previous["effect"]["light_color"], "unplanned light tint change")
        op=args.baseline/name
        need(digest(op)==previous["sha256"], "old baseline digest mismatch")
        with Image.open(op) as im:
            need(im.size==(960,540), "old size")
            diff=delta(images[name],np.asarray(im.convert("RGB")))
        if m["mode"]=="ordinary_no_spell":
            need(diff["mean_rgb_codes"]<0.2 and diff["pixels_max_channel_gt_5_fraction"]<0.001, "ordinary scene changed " + name)
        comparisons.append({"filename":name,"mode":m["mode"],**diff})
    report = {"scope": "actual native capture integrity and descriptive display RGB deltas; no quality, speed or physical light claim",
              "engine": args.engine_sha, "passed_integrity": True,
              "ordinary_controls": 4, "repaired_effect_images": 48, "light_only_controls": 4,
              "comparisons": results, "matched_original_engine": old["engine"]["hash"], "matched_original_deltas": comparisons}
    txt = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()

