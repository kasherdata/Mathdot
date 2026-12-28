#!/usr/bin/env python3
"""Strict current-base gate for the fixed Mathdot BG_COLOR-only fixture.
Reads existing local logs and PNGs; no process launch or project mutation.
"""
import hashlib, json, math, statistics, sys
from pathlib import Path

COLORS = ("ffffff", "000000", "336699", "b04070")
MATRIX = [(f, "uniform", c) for f in ("off", "on") for c in COLORS]
MATRIX += [(f, m, "336699") for f in ("off", "on") for m in ("ambient", "clear", "dark")]
MATRIX += [("default", "uniform", "336699")]

def inverse(q):
    v = q / 255.0
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4

def encode(v):
    x = 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055
    return int(round(x * 255))

def target(white, color):
    light = [inverse(int(color[i:i + 2], 16)) for i in (0, 2, 4)]
    return [[inverse(q) * light[k] for k, q in enumerate(row)] for row in white]

def stats(panels, expected):
    errors = [abs(inverse(v) - expected[i][k]) for i, row in enumerate(panels) for k, v in enumerate(row)]
    codes = [abs(v - encode(expected[i][k])) for i, row in enumerate(panels) for k, v in enumerate(row)]
    return {"mean_abs_linear": sum(errors) / 15, "max_abs_linear": max(errors), "max_code": max(codes)}

def panels(rec):
    p = rec["panels"]
    if len(p) != 5 or any(len(row) != 3 for row in p):
        raise ValueError("invalid panel shape")
    if any(not isinstance(v, (int,float)) or not math.isfinite(v) or not 0 <= v <= 1 for row in p for v in row):
        raise ValueError("invalid output range")
    return [[round(v * 255) for v in row] for row in p]

def read_case(root, flag, mode, color):
    tag = "-".join((flag, mode, color))
    raw = (root / (tag + ".log")).read_bytes()
    text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    marked = [l[len("SDFGI_PROBE="):] for l in text.splitlines() if l.startswith("SDFGI_PROBE=")]
    if len(marked) != 1:
        raise ValueError(tag + ": exactly one probe marker required")
    j = json.loads(marked[0])
    if (j.get("case") != mode or j.get("bg") != color or j.get("enabled") is not False or
        j.get("linear_enabled") is not (flag == "on") or j.get("renderer") != "forward_plus" or
        j.get("driver") != "vulkan" or j.get("y_scale") != 2 or j.get("occlusion") is not False):
        raise ValueError(tag + ": wrong renderer, setting or fixture case")
    if [x["frame"] for x in j["records"]] != [149, 179, 209, 239] or any(x["size"] != [960,540] for x in j["records"]):
        raise ValueError(tag + ": wrong frame sequence or viewport")
    values = [panels(x) for x in j["records"]]
    if not all(x == values[-1] for x in values):
        raise ValueError(tag + ": not converged")
    gpu = j["gpu_ms"]
    if len(gpu) != 90 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or v < 0 for v in gpu):
        raise ValueError(tag + ": missing timing")
    diag = [l for l in text.splitlines() if "ERROR:" in l or "WARNING:" in l]
    png = (root / tag / "final.png").read_bytes()
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(tag + ": missing valid PNG signature")
    return {"panels":values[-1],"hash":hashlib.sha256(png).hexdigest(),"adapter":j["adapter"],
            "gpu_median_ms":statistics.median(gpu),"diagnostics":diag}

def run(root):
    cases = {"-".join(x):read_case(root,*x) for x in MATRIX}
    criteria = {}
    criteria["same_physical_adapter"] = len({x["adapter"] for x in cases.values()}) == 1
    criteria["clean_logs"] = all(not x["diagnostics"] for x in cases.values())
    for mode,color in [("uniform","ffffff"),("uniform","000000"),("ambient","336699"),
                       ("clear","336699"),("dark","336699")]:
        a,b = (cases[f"{f}-{mode}-{color}"] for f in ("off","on"))
        criteria[f"parity_{mode}_{color}"] = a["hash"] == b["hash"]
    criteria["default_equals_explicit_off"] = cases["default-uniform-336699"]["hash"] == cases["off-uniform-336699"]["hash"]
    criteria["dark_black"] = all(not any(v for row in cases[f"{f}-dark-336699"]["panels"] for v in row) for f in ("off","on"))
    criteria["uniform_black"] = all(not any(v for row in cases[f"{f}-uniform-000000"]["panels"] for v in row) for f in ("off","on"))
    white = cases["off-uniform-ffffff"]["panels"]
    criteria["white_nontrivial"] = all(v > 20 for row in white for v in row)
    color_stats = {}
    for c in ("336699","b04070"):
        ref = target(white,c)
        old = stats(cases[f"off-uniform-{c}"]["panels"],ref)
        new = stats(cases[f"on-uniform-{c}"]["panels"],ref)
        color_stats[c] = {"legacy":old,"linear":new}
        criteria[f"heldout_{c}"] = old["max_code"] >= 10 and new["max_code"] <= 2 and new["mean_abs_linear"] <= .2 * old["mean_abs_linear"]
    return {"ok":all(criteria.values()),"criteria":criteria,"colors":color_stats,"cases":cases}
if __name__ == "__main__":
    try:
        result = run(Path(sys.argv[1]))
        print(json.dumps(result,indent=2))
        sys.exit(0 if result["ok"] else 1)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        print(json.dumps({"ok":False,"reason":str(exc)}))
        sys.exit(1)
