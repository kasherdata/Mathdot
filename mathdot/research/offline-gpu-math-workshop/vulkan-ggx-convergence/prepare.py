"""Prepare fixed sample-count ordinary/compensated Vulkan pilot sources; no runtime execution."""
from pathlib import Path
import argparse

FILES = ("project.godot", "ggx_lut.hpp", "png_lut.py", "reference.cpp", "bake.comp", "pilot.gd")
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("count", type=int, choices=(2048,8192,32768))
    parser.add_argument("mode", choices=("ordinary","compensated"))
    parser.add_argument("out", type=Path)
    a = parser.parse_args()
    src = Path(__file__).resolve().parent.parent / "vulkan-ggx-pilot"
    a.out.mkdir(parents=True, exist_ok=False)
    for name in FILES:
        content=(src/name).read_text(encoding="utf-8")
        if name in ("reference.cpp","bake.comp","pilot.gd"):
            if "2048" not in content: raise ValueError("changed fixed source: "+name)
            content=content.replace("2048", str(a.count))
        if name=="bake.comp" and a.mode=="compensated":
            old1="float A=0.0,B=0.0;"
            old2="A+=(1.0-fc)*weight;B+=fc*weight;"
            if content.count(old1)!=1 or content.count(old2)!=1: raise ValueError("changed shader")
            content=content.replace(old1,"precise float A=0.0,B=0.0,ca=0.0,cb=0.0;")
            content=content.replace(old2,"precise float ya=(1.0-fc)*weight-ca, yb=fc*weight-cb; precise float ta=A+ya,tb=B+yb; ca=(ta-A)-ya; cb=(tb-B)-yb; A=ta; B=tb;")
        (a.out/name).write_text(content,encoding="utf-8")
if __name__=="__main__": main()
