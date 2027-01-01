#!/usr/bin/env python
"""Tests, pictures and times of Dots' four features, for Direct3D 12 and Vulkan.

python run.py GODOT OUTPUT_FOLDER [--prefix "python D:/path/hidden.py"] [--drivers d3d12,vulkan] [--quick]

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
    "ground_marks": ("demo", "demo/test_ground_marks.gd"),
    "surface_wear": ("demo", "demo/native_check.gd"),
    "trails": ("demo", "tests/native_test.gd"),
    "rain": ("tests", "tests/test_rain.gd"),
}

parser = argparse.ArgumentParser()
parser.add_argument("godot")
parser.add_argument("output")
parser.add_argument("--prefix", default="")
parser.add_argument("--drivers", default="d3d12,vulkan")
parser.add_argument("--quick", action="store_true")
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
        if line.startswith("TIME "):
            print("   ", line)
    bad = code != 0 or "SCRIPT ERROR" in text or "SHADER ERROR" in text
    print("FAIL" if bad else "ok  ", name, "" if not bad else "see " + log, flush=True)
    if bad:
        failed.append(name)


for kind, (project, script) in TESTS.items():
    source = os.path.join(MODULES, "mathdot_" + kind)
    copy = os.path.join(copies, kind)
    if not os.path.isdir(copy):
        shutil.copytree(source, copy, ignore=shutil.ignore_patterns(".godot", "*.cpp", "*.h", "*.o", "*.obj"))
    run("test_" + kind, [godot, "--headless", "--path", os.path.join(copy, project), "--script", os.path.join(copy, script)])

prefix = [part.strip('"') for part in shlex.split(args.prefix, posix=os.name != "nt")]
for driver in args.drivers.split(","):
    pictures = os.path.join(output, driver)
    os.makedirs(pictures, exist_ok=True)
    for kind in TESTS:
        command = [godot, "--path", os.path.join(copies, kind, "demo"), "--rendering-method", "forward_plus", "--rendering-driver", driver]
        command += ["--resolution", "1920x1080", "--disable-vsync", "--audio-driver", "Dummy"]
        command += ["--script", os.path.join(HERE, "time_demo.gd"), "--", kind, pictures]
        run(driver + "_" + kind, prefix + command + (["quick"] if args.quick else []))

print("Failed: " + ", ".join(failed) if failed else "Everything passed. Pictures are in " + output)
sys.exit(1 if failed else 0)
