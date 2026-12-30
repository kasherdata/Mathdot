#!/usr/bin/env python3
"""Checks the second batch against exact references.

  python run.py path/to/engine                 all checks (needs pillow and numpy)
  python run.py path/to/engine vulkan taa lut  another driver (default: the project's), only these checks
  python run.py path/to/engine time d3d12      graphics time, off on on off, three times
"""
import os, re, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
M = "mathdot/"
SWITCHES = {
    "fog": M + "speed/single_exponent_fog",
    "lut": M + "exact_color_lut",
    "bent": M + "exact_bent_normal_occlusion",
    "taa": M + "taa_reset_offscreen",
    "dome": M + "correct_primitive_normals",
}


def run(engine, driver, case, switch=None, *extra):
    path = os.path.join(HERE, "override.cfg")
    with open(path, "w") as f:
        f.write("[rendering]\n\n" + ("%s=true\n" % switch if switch else ""))
    try:
        command = [engine, "--path", HERE, "--disable-vsync", "--audio-driver", "Dummy"] + (["--rendering-driver", driver] if driver else [])
        done = subprocess.run(command + ["--", "case=" + case] + list(extra), capture_output=True, text=True, timeout=1800)
    finally:
        os.remove(path)
    text = done.stdout + done.stderr
    if "ERROR" in text:
        print(text[-3000:])
    return text


def picture(engine, driver, case, switch=None, mode="mathdot"):
    import numpy as np
    from PIL import Image
    name = os.path.join(OUT, "%s_%s_%s.png" % (case, "on" if switch else "off", mode))
    run(engine, driver, case, switch, "out=" + name, "mode=" + mode)
    return np.asarray(Image.open(name).convert("RGB")).astype(float)


def checks(engine, driver, only):
    import numpy as np
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, ".gdignore"), "w").close()
    wanted = lambda case: not only or case in only

    def gap(a, b):
        d = np.abs(a - b).max(axis=2)
        return "%d pixels differ, by up to %d of 255, %.3f on average" % ((d > 0).sum(), d.max(), d.mean())

    for case in ("fog", "bent", "dome"):
        if wanted(case):
            print("%s, off against on: %s" % (case, gap(picture(engine, driver, case), picture(engine, driver, case, SWITCHES[case]))), flush=True)
    if wanted("lut"):
        truth = picture(engine, driver, "luttrue")
        for switch in (None, SWITCHES["lut"]):
            print("lut, %s, neutral table against no table: %s" % ("on" if switch else "off", gap(picture(engine, driver, "lut", switch), truth)), flush=True)
    if wanted("taa"):  # The camera turns, so a strip of each frame has no history.
        truth, off, on = picture(engine, driver, "taatrue"), picture(engine, driver, "taa"), picture(engine, driver, "taa", SWITCHES["taa"])
        changed = np.abs(off - on).max(axis=2) > 0
        for name, image in (("off", off), ("on", on)):
            print("taa, %s: the %d pixels that the switch changes are %.1f of 255 from the frame without TAA" % (name, changed.sum(), np.abs(image - truth).max(axis=2)[changed].mean()), flush=True)
    for case in ("height", "triplanar", "grass"):
        if wanted(case):
            for mode in ("godot", "mathdot"):
                image = picture(engine, driver, case, None, mode)
                angle = image[..., 0] * 45.0 / 255.0
                if case != "height":  # Leave the background out: it is blue, an angle is grey.
                    angle = angle[np.abs(image[..., 0] - image[..., 2]) < 3]
                print("%s, %s: normals are %.2f degrees off on average, 99 of 100 below %.2f" % (case, mode, angle.mean(), np.percentile(angle, 99)), flush=True)
    if wanted("tiling"):
        for mode in ("godot", "plain", "mathdot"):
            image = picture(engine, driver, "tiling", None, mode)[..., 0]
            period = image.shape[1] // 8
            a = image - image.mean()
            likeness = (a[:, period:] * a[:, :-period]).mean() / (a * a).mean()
            print("tiling, %s: average %.1f, contrast %.1f, likeness to the next tile %.2f" % (mode, image.mean(), image.std(), likeness), flush=True)
    if wanted("cloth"):
        for mode in ("godot", "mathdot"):
            picture(engine, driver, "cloth", None, mode)


def time(engine, driver):
    print("| Switch | Off, ms | On, ms | Change |\n| --- | --- | --- | --- |")
    for case, switch in SWITCHES.items():
        if case == "dome":
            continue
        times = {False: [], True: []}
        for on in (False, True, True, False) * 3:
            times[on].append(float(re.search(r"median ([\d.]+)", run(engine, driver, case, switch if on else None, "time=1000")).group(1)))
        off, on = statistics.median(times[False]), statistics.median(times[True])
        print("| %s | %.3f (%.3f to %.3f) | %.3f (%.3f to %.3f) | %+.1f%% |" % (switch, off, min(times[False]), max(times[False]),
              on, min(times[True]), max(times[True]), 100.0 * (on / off - 1.0)), flush=True)


if __name__ == "__main__":
    ENGINE = os.path.abspath(sys.argv[1])
    if sys.argv[2:3] == ["time"]:
        time(ENGINE, sys.argv[3] if len(sys.argv) > 3 else "")
    else:
        checks(ENGINE, sys.argv[2] if len(sys.argv) > 2 else "", sys.argv[3:])
