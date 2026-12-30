#!/usr/bin/env python3
"""Checks the third batch against exact references.

  python run.py path/to/engine                   all checks (needs pillow and numpy)
  python run.py path/to/engine vulkan film leaf  another driver (default: the project's), only these checks
  python run.py path/to/engine time d3d12        graphics time of two switches and four shader pieces
"""
import os, re, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
M = "mathdot/"
SWITCHES = {
    "decal": M + "correct_decal_mipmaps",
    "flow": M + "correct_anisotropy_flow",
    "empty": M + "correct_anisotropy_flow",
    "coat": M + "correct_clearcoat_probes",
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


def picture(engine, driver, case, switch=None, mode="mathdot", *extra):
    import numpy as np
    from PIL import Image
    name = os.path.join(OUT, "_".join([case, "on" if switch else "off", mode] + [e.replace("=", "") for e in extra]) + ".png")
    run(engine, driver, case, switch, "out=" + name, "mode=" + mode, *extra)
    return np.asarray(Image.open(name).convert("RGB")).astype(float)


def linear(image):
    import numpy as np
    c = image / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def film_reference(nanometers, index, below, cos_view):
    """Adds up all wavelengths, 1 nanometer apart. Color curves: Wyman, Sloan and Shirley, JCGT 2013."""
    import numpy as np
    l = np.arange(380.0, 781.0)
    bell = lambda m, a, b: np.exp(-0.5 * ((l - m) * np.where(l < m, a, b)) ** 2)
    xyz = np.array([1.056 * bell(599.8, .0264, .0323) + .362 * bell(442.0, .0624, .0374) - .065 * bell(501.1, .0490, .0382),
                    .821 * bell(568.8, .0213, .0247) + .286 * bell(530.9, .0613, .0322),
                    1.217 * bell(437.0, .0845, .0278) + .681 * bell(459.0, .0385, .0725)])
    rgb = np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]]) @ xyz
    rgb /= rgb.sum(1, keepdims=True)
    base = (1 + below ** 0.5) / (1 - below ** 0.5)
    sine2 = 1 - cos_view ** 2
    ca, cf, cb = cos_view, np.sqrt(1 - sine2 / index ** 2), np.sqrt(np.maximum(1 - sine2 / base ** 2, 0))
    wave = np.exp(1j * 4 * np.pi * index * nanometers[..., None] * cf[..., None] / l)
    total = 0
    for a, b in (((ca - index * cf) / (ca + index * cf), (index * cf - base * cb) / (index * cf + base * cb)),
                 ((index * ca - cf) / (index * ca + cf), (base * cf - index * cb) / (base * cf + index * cb))):
        a, b = a[..., None], b[..., None]
        total = total + 0.5 * np.abs((a + b * wave) / (1 + a * b * wave)) ** 2
    return np.clip(total @ rgb.T, 0, 1)


def checks(engine, driver, only):
    import numpy as np
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, ".gdignore"), "w").close()
    wanted = lambda case: not only or case in only

    for case in ("decal", "flow", "empty", "coat"):
        if wanted(case):
            truth, off, on = picture(engine, driver, case + "true"), picture(engine, driver, case), picture(engine, driver, case, SWITCHES[case])
            changed = np.abs(off - on).max(axis=2) > 0
            print("%s: the switch changes %d pixels. They were %.1f of 255 from the reference and are %.1f now" % (
                case, changed.sum(), np.abs(off - truth).max(axis=2)[changed].mean(), np.abs(on - truth).max(axis=2)[changed].mean()), flush=True)
    if wanted("film"):
        for below in ("0.0", "0.02", "0.56"):
            image = linear(picture(engine, driver, "film", None, "mathdot", "below=" + below))
            h, w = image.shape[:2]
            thick, cosine = np.meshgrid((np.arange(w) + 0.5) / w * 1500.0, 1.0 - (np.arange(h) + 0.5) / h)
            truth = film_reference(thick[::4, ::4], 1.4, float(below), np.maximum(cosine[::4, ::4], 0.001))
            wrong = np.abs(image[::4, ::4] - truth)
            print("film over a surface that reflects %s: %.4f off on average, 99 of 100 below %.4f, colors go from %.3f to %.3f" % (below, wrong.mean(), np.percentile(wrong, 99), truth.min(), truth.max()), flush=True)
    if wanted("leaf"):
        # Many very thin layers on top of each other, each adding its own scattering and absorption.
        pile, clear = np.array([0.2, 0.3, 0.1]), np.array([0.45, 0.6, 0.15])
        decay = -np.log(clear)
        scatter = decay * 2 * pile / (1 - pile * pile)
        absorb = scatter * (1 - pile) ** 2 / (2 * pile)
        for thickness in (0.5, 1.0, 3.0):
            thin = thickness / 2 ** 20
            r, t = scatter * thin, 1 - (scatter + absorb) * thin
            for _ in range(20):
                r, t = r + t * t * r / (1 - r * r), t * t / (1 - r * r)
            for turn in (0, 60, 120, 180):
                for mode in ("godot", "mathdot"):
                    if mode == "godot" and thickness != 1.0:
                        continue
                    seen = linear(picture(engine, driver, "leaf", None, mode, "turn=%d" % turn, "thickness=%g" % thickness))[270, 480]
                    facing = np.cos(np.radians(turn))
                    print("leaf, thickness %g, light turned by %3d degrees, %-7s %s exact %s" % (thickness, turn, mode, np.round(seen, 3), np.round((r if facing > 0 else t) * abs(facing), 3)), flush=True)
    if wanted("relief"):
        for mode in ("godot", "mathdot"):
            wrong = picture(engine, driver, "relief", None, mode)[..., 0] / 2550.0
            print("relief, %s: the point is %.5f of the texture off on average, %.2f%% of the pixels by more than 0.01" % (mode, wrong.mean(), 100 * (wrong > 0.01).mean()), flush=True)
    for case in ("wet", "eye"):
        if wanted(case):
            for mode in ("godot", "mathdot"):
                picture(engine, driver, case, None, mode)


def time(engine, driver):
    print("| What | Before, ms | After, ms |\n| --- | --- | --- |")
    rows = [(case, SWITCHES[case], ("mathdot", "mathdot")) for case in ("flow", "coat")] + [(case, None, ("godot", "mathdot")) for case in ("leaf", "relief_time", "wet", "eye")]
    for case, switch, modes in rows:
        times = {False: [], True: []}
        for on in (False, True, True, False) * 3:
            times[on].append(float(re.search(r"median ([\d.]+)", run(engine, driver, case, switch if on else None, "mode=" + modes[on], "time=1000")).group(1)))
        print("| %s | %.3f (%.3f to %.3f) | %.3f (%.3f to %.3f) |" % (switch or case, statistics.median(times[False]), min(times[False]), max(times[False]),
              statistics.median(times[True]), min(times[True]), max(times[True])), flush=True)


if __name__ == "__main__":
    ENGINE = os.path.abspath(sys.argv[1])
    if sys.argv[2:3] == ["time"]:
        time(ENGINE, sys.argv[3] if len(sys.argv) > 3 else "")
    else:
        checks(ENGINE, sys.argv[2] if len(sys.argv) > 2 else "", sys.argv[3:])
