#!/usr/bin/env python3
"""Compares each switch of this batch with the same engine and the switch off.

  python run.py path/to/engine pictures        same picture? (needs pillow and numpy)
  python run.py path/to/engine time            graphics time, off on on off, three times
  python run.py path/to/engine time vulkan     another driver (default: the project's)

Case names after the driver run only those: python run.py path/to/engine pictures vulkan ssr shear
Only one picture check should run at a time in this folder, because the switch is set in override.cfg.
"""
import os, re, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SPEED = "mathdot/speed/"
# Case in main.gd, switch, value, and whether the picture must stay the same.
CASES = [
    ("ssil", SPEED + "skip_empty_ssil_samples", "true", True),
    ("contact", SPEED + "skip_lit_contact_shadow_groups", "true", True),
    ("lamps", SPEED + "skip_lamps_facing_away", "true", True),
    ("sun", SPEED + "skip_unused_sun_shadow_reads", "true", True),
    ("decals", SPEED + "skip_invisible_decal_maps", "true", True),
    ("cluster", SPEED + "exact_cluster_range", "true", True),
    ("fog", SPEED + "grouped_volumetric_fog_filter", "true", True),
    ("msaa", SPEED + "single_compare_msaa_resolve", "true", True),
    ("softsun", "mathdot/soft_sun_shadow_blend", "0.1", False),
    ("ssr", "mathdot/even_reflection_blur", "true", False),
    ("shear", "mathdot/correct_sheared_objects", "true", False),
]


def run(engine, case, switches, extra, driver):
    path = os.path.join(HERE, "override.cfg")
    with open(path, "w") as f:
        f.write("[rendering]\n\n" + "".join("%s=%s\n" % s for s in switches))
    try:
        command = [engine, "--path", HERE, "--disable-vsync", "--audio-driver", "Dummy"] + (["--rendering-driver", driver] if driver else [])
        done = subprocess.run(command + ["--", "case=" + case] + extra, capture_output=True, text=True, timeout=1800)
    finally:
        os.remove(path)
    text = done.stdout + done.stderr
    if "ERROR" in text:
        print(text[-3000:])
    return text


def pictures(engine, driver):
    import numpy as np
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    everything = [(s, v) for _, s, v, same in CASES if same]
    print("case      pixels that differ   largest difference (of 255)")
    only = sys.argv[4:]
    for case, switch, value, same in CASES + [("all", None, None, True)]:
        if only and case not in only:
            continue
        images = []
        for name, switches in (("off", []), ("off2", []), ("on", everything if switch is None else [(switch, value)])):
            path = os.path.join(OUT, "%s_%s.png" % (case, name))
            run(engine, case, switches, ["out=" + path], driver)
            images.append(np.asarray(Image.open(path).convert("RGB")).astype(int))
        noise = np.abs(images[0] - images[1]).max(axis=2)
        change = np.abs(images[0] - images[2]).max(axis=2)
        print("%-9s %7d of %d %8d        (two runs with it off: %d, %d)%s" % (case, (change > 0).sum(), change.size,
              change.max(), (noise > 0).sum(), noise.max(), "" if same else "  meant to differ"), flush=True)
    # The sheared ball against the same shape with exact normals.
    true = os.path.join(OUT, "shear_true.png")
    run(engine, "sheartrue", [], ["out=" + true], driver)
    exact = np.asarray(Image.open(true).convert("RGB")).astype(int)
    for name in ("off", "on"):
        ball = np.asarray(Image.open(os.path.join(OUT, "shear_%s.png" % name)).convert("RGB")).astype(int)
        gap = np.abs(ball - exact).max(axis=2)
        print("sheared ball, switch %s: %d pixels differ from exact normals, by up to %d" % (name, (gap > 2).sum(), gap.max()))


def time(engine, driver):
    print("| Switch | Off, ms | On, ms | Change |\n| --- | --- | --- | --- |")
    for case, switch, value, _ in CASES:
        times = {False: [], True: []}
        for on in (False, True, True, False) * 3:
            text = run(engine, case, [(switch, value)] if on else [], ["time=1000"], driver)
            times[on].append(float(re.search(r"median ([\d.]+)", text).group(1)))
        off, on = statistics.median(times[False]), statistics.median(times[True])
        print("| %s | %.3f (%.3f to %.3f) | %.3f (%.3f to %.3f) | %+.1f%% |" % (switch, off, min(times[False]), max(times[False]),
              on, min(times[True]), max(times[True]), 100.0 * (on / off - 1.0)), flush=True)


if __name__ == "__main__":
    {"pictures": pictures, "time": time}[sys.argv[2]](os.path.abspath(sys.argv[1]), sys.argv[3] if len(sys.argv) > 3 else "")
