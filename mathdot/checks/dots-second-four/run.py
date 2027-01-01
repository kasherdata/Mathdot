#!/usr/bin/env python
"""Tests, pictures and times of character marks, ropes, body reactions and overgrowth.

python run.py GODOT OUTPUT_FOLDER [--prefix "python D:/path/hidden.py"] [--drivers d3d12,vulkan]

GODOT is the console build. --prefix goes before every command that opens a window.
The demos are copied first, so nothing is written into the source folder.
"""
import argparse
import os
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULES = os.path.normpath(os.path.join(HERE, "..", "..", "..", "modules"))
TESTS = {
    "character_marks": "test_character_marks.gd",
    "ropes": "test_ropes.gd",
    "body_reactions": "test_body_reactions.gd",
    "overgrowth": "test_overgrowth.gd",
}
PICTURES = {
    "character_marks": [[], ["--close"]],
    "ropes": [[], ["--close"], ["--railing"], ["--rigging"]],
    "body_reactions": [["--close"]],
    "overgrowth": [[], ["--close"], ["--arch"], ["--statue"], ["--far"]],
}
TIMES = {
    "character_marks": [["--script", "res://time_marks.gd"], ["--script", "res://time_marks.gd", "--", "--overlay"]],
    "ropes": [["--script", "res://time_ropes.gd"], ["--script", "res://time_ropes.gd", "--", "--chain"]],
    "overgrowth": [["--", "--time"], ["--", "--time", "--close"]],
}

parser = argparse.ArgumentParser()
parser.add_argument("godot")
parser.add_argument("output")
parser.add_argument("--prefix", default="")
parser.add_argument("--drivers", default="d3d12,vulkan")
args = parser.parse_args()
godot = os.path.abspath(args.godot)
output = os.path.abspath(args.output)
copies = os.path.join(output, "copies")
os.makedirs(copies, exist_ok=True)
failed = []


def run(name, command):
    log = os.path.join(output, name + ".log")
    with open(log, "w", encoding="utf-8") as file:
        try:
            code = subprocess.run(command, stdout=file, stderr=subprocess.STDOUT, timeout=300).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    with open(log, encoding="utf-8", errors="replace") as file:
        text = file.read()
    for line in text.splitlines():
        if line.startswith(("TIME ", "CROWD ")) or "failures=" in line:
            print("   ", line)
    bad = code != 0 or "SCRIPT ERROR" in text or "SHADER ERROR" in text
    print("FAIL" if bad else "ok  ", name, "" if not bad else "see " + log, flush=True)
    if bad:
        failed.append(name)


for kind, script in TESTS.items():
    copy = os.path.join(copies, kind)
    if not os.path.isdir(copy):
        shutil.copytree(os.path.join(MODULES, "mathdot_" + kind, "demo"), copy, ignore=shutil.ignore_patterns(".godot"))
    run("test_" + kind, [godot, "--headless", "--fixed-fps", "60", "--path", copy, "--script", "res://" + script])

prefix = [part.strip('"') for part in shlex.split(args.prefix, posix=os.name != "nt")]
for driver in args.drivers.split(","):
    for kind in TESTS:
        start = prefix + [godot, "--path", os.path.join(copies, kind), "--rendering-method", "forward_plus", "--rendering-driver", driver]
        start += ["--resolution", "1920x1080", "--audio-driver", "Dummy"]
        for view in PICTURES[kind]:
            name = "_".join([driver, kind] + [v.strip("-") for v in view])
            folder = os.path.join(output, name)
            os.makedirs(folder, exist_ok=True)
            run(name, start + ["--fixed-fps", "30", "--", "--once", "--shots=" + folder] + view)
        for i, what in enumerate(TIMES.get(kind, [])):
            run("%s_%s_time_%d" % (driver, kind, i), start + ["--disable-vsync"] + what)

print("Failed: " + ", ".join(failed) if failed else "Everything passed. Pictures are in " + output)
sys.exit(1 if failed else 0)
