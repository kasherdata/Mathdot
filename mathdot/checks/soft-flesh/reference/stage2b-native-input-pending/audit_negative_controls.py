#!/usr/bin/env python3
"""Synthetic rejection-only unit tests; never assemble a positive native capture."""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import audit_native_raw as a

ROOT=Path(__file__).resolve().parent
SHA="0123456789abcdef0123456789abcdef01234567"  # deliberately fictional unit-test SHA
count=0

def rejects(f,label):
    global count
    try:
        f()
    except a.Refusal:
        count+=1
        return
    raise AssertionError("unexpectedly admitted synthetic negative: "+label)

# All report-shaped controls intentionally lack real capture buffers and can never pass.
base={"mode":"actual_native_vulkan_input_capture","engine":{"hash":SHA,"major":4,"minor":8,"build":"custom_build"},"driver":"vulkan","renderer":"forward_plus","display":"X11","passed":True,"failures":[],"checks":1,"negative":{"rejected":True,"reason":"The actual holder box must contain the complete flat slab base."},"captures":[]}
for label,change in [
    ("empty",None),("schema mode",{"mode":"schema_only"}),
    ("stock engine",{"engine":{"hash":SHA,"major":4,"minor":8,"build":"official"}}),
    ("wrong hash",{"engine":{"hash":"f"*40,"major":4,"minor":8,"build":"custom_build"}}),
    ("headless",{"display":"headless"}),("OpenGL",{"driver":"opengl3"}),
    ("Mobile renderer",{"renderer":"mobile"}),("fixture failed",{"passed":False}),
    ("nonempty fixture failures",{"failures":["error"]}),
    ("missing explicit holder refusal",{"negative":{}}),
    ("wrong holder refusal reason",{"negative":{"rejected":True,"reason":"RenderingDevice absent"}}),
    ("zero native captures",{}),("only one native capture",{"captures":[{}]}),
    ("two incomplete native captures",{"captures":[{"pose_label":"standing","done":True,"ok":False},{}]})
]:
    d={} if change is None else {**copy.deepcopy(base),**change}
    rejects(lambda d=d:a.audit(d,SHA,False),label)

# Unit-level malformed raw bytes and identity checks; never a fabricated record.
for label,fn in [
    ("malformed hex",lambda:a.raw({"m":"g0"},"m",1)),
    ("truncated hex",lambda:a.raw({"m":"00"},"m",2)),
    ("missing hex",lambda:a.raw({},"m",1)),
    ("NaN float",lambda:a.floats(bytes.fromhex("0000c07f"),1)),
    ("nonfinite array",lambda:a.array_floats({"v":[float("inf")]},"v",1)),
    ("fractional integer",lambda:a.integer(0.3,"i")),
    ("numeric rather than decimal-string ObjectID",lambda:a.canonical_id(42,"id")),
    ("zero ObjectID",lambda:a.canonical_id("0","id")),
    ("bad ObjectID",lambda:a.canonical_id("word","id")),
    ("owner overflow",lambda:a.canonical_id("9223372036854775808","id")),
]:
    rejects(fn,label)

# Actual CLI refuses duplicate keys/NaN, schema-only and missing file.
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for name,content in [("duplicate",'{"mode":"schema_only","mode":"actual_native_vulkan_input_capture"}'),
                         ("nan",'{"mode":NaN}'),("schema",'{"mode":"schema_only"}')]:
        file=td/(name+".json")
        file.write_text(content)
        r=subprocess.run([sys.executable,str(ROOT/"audit_native_raw.py"),str(file),"--engine-sha",SHA],capture_output=True,text=True,check=False)
        assert r.returncode==1 and json.loads(r.stdout)["passed"] is False,name
        count+=1
    r=subprocess.run([sys.executable,str(ROOT/"audit_native_raw.py"),str(td/"missing.json"),"--engine-sha",SHA],capture_output=True,text=True,check=False)
    assert r.returncode==1 and json.loads(r.stdout)["passed"] is False
    count+=1

# Independent source arithmetic invariants. These are not captured native bytes.
assert a.SORTED==[0,4,2,6,1,5,3,7]
assert abs(a.AREA*a.MOUNT*a.INV-2240)<1e-12
assert a.corners(7)==[1,1,1]
assert a.corners(4)==[1,0,0]
print(json.dumps({"mode":"negative_controls_only","passed":True,"explicit_refusals":count,"source_arithmetic_invariants":4,"actual_native_captures":0,"actual_native_dispatches":0},sort_keys=True))
