#!/usr/bin/env python3
"""Audit actual native restart PREPARE/CELLS captures only.

No renderer execution, positive fixture synthesis, or hardware/performance claims.
Pinned source: mathdot_flesh_body.cpp 663ccdf18d3273806b44b9ba01f68e37f7c0002a,
3d.cpp c253004e7b2a0b4e3be40a4adafcaff652988cad,
3d.h 93e9023135a83a389dea52e3d54df3d522f19f62,
glsl 879e8ab288454a26be23b49d187dd492bd3761bf.
"""
import argparse
import json
import math
import re
import struct
import sys
from pathlib import Path


class Refusal(ValueError):
    pass


def fail(cond, message):
    if not cond:
        raise Refusal(message)


def integer(x, message):
    fail(type(x) is int or (type(x) is float and math.isfinite(x) and x.is_integer()), message)
    return int(x)


def canonical_id(x, msg):
    fail(isinstance(x, str) and re.fullmatch(r"[1-9][0-9]{0,19}", x) is not None, msg)
    fail(0 < int(x) < 2**63, msg)
    return x


def floats(blob, count):
    fail(len(blob) == 4 * count, "wrong float buffer length")
    vals = struct.unpack(f"<{count}f", blob)
    fail(all(math.isfinite(v) for v in vals), "nonfinite float buffer")
    return vals


def uints(blob, count):
    fail(len(blob) == 4 * count, "wrong uint buffer length")
    return struct.unpack(f"<{count}I", blob)


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def close(a, b, tol=2e-6):
    return math.isfinite(a) and abs(a-b) <= tol * max(abs(a), abs(b), 1e-12)


def array_floats(rec, name, n):
    x = rec.get(name)
    fail(isinstance(x, list) and len(x) == n, f"{name}: expected {n}")
    fail(all(type(v) in (int,float) and math.isfinite(v) for v in x), f"{name}: nonnumeric/nonfinite")
    return x


def int_array(rec, name, n):
    a = array_floats(rec, name, n)
    return [integer(x, f"{name}: noninteger") for x in a]


def raw(rec, name, size):
    v = rec.get(name)
    fail(isinstance(v, str) and re.fullmatch(r"[0-9a-fA-F]+", v) is not None and len(v) == size*2, f"{name}: missing/malformed/wrong size hex")
    return bytes.fromhex(v)


H = 1 / 32
AREA = H * H / 4
MOUNT = 35000
INV = 8 / (1000 * H**3)
# Native corner k bit2=x, bit1=y, bit0=z; sort interleaves bit0=x, bit1=y, bit2=z.
SORTED = [((k>>2)&1) | (k&2) | ((k&1)<<2) for k in range(8)]
HOLDER_MIN = [-.125, -.125, -.125]
HOLDER_MAX = [.125, .125, 0]
SCOPE = "one prepared cell at restart; actual holder bounds validated, native contact/POINTS/SHOW not dispatched"


def corners(k):
    return [(k>>2)&1, (k>>1)&1, k&1]


def audit_capture(c, label, require_software):
    fail(type(c) is dict and c.get("pose_label") == label, "missing/misordered native pose")
    fail(c.get("done") is True and c.get("ok") is True, "incomplete native capture")
    fail(c.get("native_capture_kind") == "actual_global_rd_prepare_cells", "not actual native global RD capture")
    for name, expected in [("native_prepare_dispatches",1),("native_cells_dispatches",1),("native_points_dispatches",0),("native_show_dispatches",0),("native_staging_bytes",1124)]:
        fail(integer(c.get(name), name)==expected, f"{name}: mismatch")
    adapter = c.get("native_device_name")
    vendor = c.get("native_device_vendor")
    fail(isinstance(adapter,str) and adapter.strip() and isinstance(vendor,str) and vendor.strip(), "native adapter identity missing")
    if require_software:
        fail(any(t in adapter.lower() for t in ("llvmpipe","lavapipe")), "requested software Vulkan adapter absent")
    fail(c.get("capture_scope")==SCOPE, "native capture scope mismatch")

    owners = [canonical_id(c.get(key), key) for key in ("soft_owner","holder_owner","flesh_node")]
    fail(len(set(owners))==3, "native capture owners not distinct")
    for key,val in zip(("scene_soft_owner","scene_holder_owner","scene_flesh_node"),owners):
        fail(canonical_id(c.get(key),key)==val, "scene/native owner mismatch")
    fail(c.get("owner_ids_canonical")==[owners[0]]*8, "native support contains foreign owner")
    fail(int_array(c,"adjacency_canonical",8)==[1]*8, "native support cell incidence")
    fail(integer(c.get("generation"),"generation")==1, "fresh conforming generation must be 1")
    fail(integer(c.get("native_restart_steps"),"native_restart_steps")==120,"not native startup metadata")
    fail(c.get("mount_per_area")==MOUNT and c.get("cell_size")==H, "fixture parameters differ")
    fail(array_floats(c,"holder_min",3)==HOLDER_MIN and array_floats(c,"holder_max",3)==HOLDER_MAX,"actual holder bounds differ")

    mapping = int_array(c,"canonical_to_sorted",8)
    fail(mapping==SORTED,"native Morton corner sort mismatch")
    structure=array_floats(c,"raw_structural_hold_canonical",8)
    areas=array_floats(c,"support_area_canonical",8)
    q1_idx=int_array(c,"q1_sorted_points",64)
    shares=array_floats(c,"q1_shares",64)
    slopes=array_floats(c,"q1_slopes",192)
    # Derive Q1 corner and derivative links independently; even zero shares retain slopes.
    for k in range(8):
        f=corners(k)
        for j in range(8):
            ix=8*k+j
            b=corners(j)
            support=[float(f[a] if b[a] else 1-f[a]) for a in range(3)]
            expected=[(1 if b[a] else -1)*math.prod(support[t] for t in range(3) if t!=a)/H for a in range(3)]
            fail(q1_idx[ix]==mapping[j], f"Q1 sorted link k{k}/j{j}")
            fail(shares[ix]==math.prod(support), f"Q1 corner share k{k}/j{j}")
            fail(slopes[3*ix:3*ix+3]==expected, f"Q1 slope k{k}/j{j}")

    push=raw(c,"push",112)
    counts=struct.unpack_from("<4I",push)
    p=struct.unpack_from("<24f",push,16)
    fail(all(math.isfinite(v) for v in p),"nonfinite Push field")
    fail(counts==(8,1,0,1),"not one body cell at restart with zero shapes, no muscles")
    # Push: origin, frame, step, squeeze, lag, cell, gravity, scale,
    # rest gravity, strength, limit, drag, rub, margin, bend, keep, keep_time, flat_press.
    checks={0:0,1:0,2:0,3:1/60,5:8,6:.012,7:H,8:0,9:-9.81,10:0,11:1,12:0,13:-9.81,14:0,15:1,16:.12,17:20,18:0,19:.04,20:1,21:0,22:1,23:4}
    for i,v in checks.items():
        fail(close(p[i],v), f"Push field {i}: {p[i]} != {v}")

    stiffness=floats(raw(c,"stiffness",4),1)[0]
    expected_stiffness=2600/1.7 # PART_BELLY and default softness; lean=.5, FAT_SOFTER only applies to negative lean.
    fail(close(stiffness,expected_stiffness),"native stiffness mismatch")
    sound=H/math.sqrt(stiffness*(8+2)/1000)
    thick=H**2/max(stiffness*p[6]/1000,1e-9)
    longest=1/(1/(.65*sound)+1/(.15*thick))
    fail(close(p[4],longest),"native restart step_time mismatch")

    bones=floats(raw(c,"bones",48),12)
    sign = 1 if label=="standing" else -1
    fail(bones==(sign,0,0,0,0,sign,0,0,0,0,1,0),"native bone matrix is not exact declared pose")
    px=raw(c,"points",384)
    incidence=uints(raw(c,"point_cells",256),64)
    cell=uints(raw(c,"cell_points",32),8)
    fail(list(cell)==mapping,"actual native Cell.points mismatch")
    m=floats(raw(c,"motion",256),64)
    pulls=floats(raw(c,"pulls",128),32)
    forces=floats(raw(c,"forces",96),24)
    lasts=floats(raw(c,"lasts",256),64)
    walls=raw(c,"walls",384)
    pressure=floats(raw(c,"pressures",4),1)

    # Explicit successful buffer_update receipts before the isolated dispatch;
    # fresh zero outputs alone would not establish that CELLS actually wrote.
    fail(floats(raw(c,"force_seed",96),24)==tuple(float(i+1) for i in range(24)),"native pre-dispatch nonzero force seed wrong/missing")
    fail(floats(raw(c,"pressure_seed",4),1)==(.25,),"native pre-dispatch pressure seed wrong/missing")

    # shape_count = 0 makes PREPARE choose FREE without writing the wall buffer.
    # Newly allocated BUFFER_WALLS contains 384 literal zero bytes (not sentinel).
    fail(walls==bytes(384),"unused wall buffer was written/nonzero")
    fail(all(v==0.0 for v in forces),"F=I cell forces are not zero")
    fail(pressure==(0.0,), "fresh pressure nonzero")
    max_pull_error=0.0
    for k,i in enumerate(mapping):
        pos=[H*x for x in corners(k)]
        x,y,z,outside=struct.unpack_from("<4f",px,48*i)
        fail((x,y,z)==tuple(pos) and outside==0.0,"actual sorted rest geometry mismatch")
        bone_weights=struct.unpack_from("<8H",px,48*i+16)
        fail(bone_weights==(0,0,0,0,65535,0,0,0),"native one-bone packed weights mismatch")
        inv,hold,skip,near=struct.unpack_from("<ffII",px,48*i+32)
        fail(math.isfinite(inv) and math.isfinite(hold) and close(inv,INV),"native inverse mass mismatch")
        fail(skip==0 and (near&1)==1 and (near>>1) in (16,17),"native skip/near/reach mismatch (16.5 reach rounding boundary)")
        expected_area=AREA if k%2==0 else 0
        expected_struct=expected_area*MOUNT*INV
        fail(areas[k]==expected_area and close(structure[k],expected_struct),"native support area/structural hold")
        # body_fat=.25 -> lean=.5; point.muscle=1, MUSCULAR[BELLY]=.7, LEAN_HOLD=14000.
        total=expected_struct+.5*.7*14000/1.7
        fail(close(hold,total) and hold>=structure[k],"native protected additional lean hold mismatch")
        expected_inc=[0xffffffff]*8
        expected_inc[7-k]=k
        fail(list(incidence[i*8:i*8+8])==expected_inc,"native point-cell incidence mismatch")
        mov=m[i*8:(i+1)*8]
        fail(all(v==0 for v in mov[:7]),"restart motion or FREE state mismatch")
        packed=math.floor(min(hold,500000))+min(near>>1,31)/32
        fail(mov[7]==packed,"actual native packed hold/reach mismatch")
        expected_pull=(0,19.62 if label=="inverted" else 0,0)
        pp=pulls[i*4:(i+1)*4]
        fail(pp[3]==inv,"native inverse mass passthrough mismatch")
        for actual,target in zip(pp[:3],expected_pull):
            err=abs(actual-target)
            fail(err<=1e-5,"native pose gravity pull mismatch")
            max_pull_error=max(max_pull_error,err)
        ll=lasts[i*8:(i+1)*8]
        fail(ll[:3]==(sign*pos[0],sign*pos[1],pos[2]),"actual restart world-space history mismatch")
        fail(ll[3:]==(0.0,)*5,"restart history awake/speed/known state mismatch")
    return {"pose":label,"native_device":adapter,"native_vendor":vendor,"owners":owners,"points":8,"cells":1,"readback_bytes":1124,"max_pull_error_m_s2":max_pull_error,"native_stiffness_pa":stiffness,"native_step_time_s":p[4],"q1_link_count":64,"q1_slope_components":192,"free_points":8,"native_prepare_dispatches":1,"native_cells_dispatches":1}


def audit(report, expected_sha, require_software):
    fail(re.fullmatch(r"[0-9a-f]{40}",expected_sha) is not None,"invalid independent engine SHA")
    fail(isinstance(report,dict) and report.get("mode")=="actual_native_vulkan_input_capture","not actual native capture mode")
    engine=report.get("engine")
    fail(isinstance(engine,dict) and engine.get("hash")==expected_sha and engine.get("build")=="custom_build" and engine.get("major")==4 and engine.get("minor")==8,"engine revision/build mismatch (stock engine refused)")
    fail(report.get("driver")=="vulkan" and report.get("renderer")=="forward_plus" and isinstance(report.get("display"),str) and report["display"].strip() and report["display"].lower()!="headless","not actual Vulkan Forward+ display")
    fail(report.get("passed") is True and report.get("failures")==[] and integer(report.get("checks"),"fixture checks")>0,"fixture did not pass")
    negative=report.get("negative")
    fail(isinstance(negative,dict) and negative.get("rejected") is True and negative.get("reason")=="The actual holder box must contain the complete flat slab base.","missing explicit actual wrong-holder refusal")
    captures=report.get("captures")
    fail(isinstance(captures,list) and len(captures)==2,"expected exactly two actual native captures")
    audited=[audit_capture(c,label,require_software) for c,label in zip(captures,("standing","inverted"))]
    fail(audited[0]["native_device"]==audited[1]["native_device"] and audited[0]["native_vendor"]==audited[1]["native_vendor"],"native adapter changed")
    fail(len(set(audited[0]["owners"]+audited[1]["owners"]))==6,"captured scene owners reused across independent fixtures")
    return {"mode":"actual_native_vulkan_independent_raw_audit","passed":True,"engine_sha":expected_sha,"device":audited[0]["native_device"],"captures":audited,"verified_captures":2,"verified_explicit_holder_refusals":1,"verified_prepare_dispatches":2,"verified_cells_dispatches":2,"verified_points_dispatches":0,"verified_show_dispatches":0,"total_native_staging_bytes":2248,"verified_free_points":16,"verified_q1_links":128,"scope":"Restart source validation only; no contact or point simulation, dynamic motion, native frame or visual acceptance."}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("capture",type=Path)
    p.add_argument("--engine-sha",required=True)
    p.add_argument("--require-software",action="store_true")
    a=p.parse_args()
    try:
        # Refuse duplicate keys and JSON NaN/Infinity rather than accepting a lax parser.
        def pairs(items):
            d={}
            for k,v in items:
                fail(k not in d,"duplicate JSON key")
                d[k]=v
            return d
        def bad_constant(v):
            raise Refusal("nonfinite JSON constant: "+v)
        fail(a.capture.stat().st_size<=4*1024*1024,"unexpected oversized native report")
        data=json.loads(a.capture.read_text(encoding="utf-8"),object_pairs_hook=pairs,parse_constant=bad_constant)
        print(json.dumps(audit(data,a.engine_sha,a.require_software),sort_keys=True,indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError, OverflowError, struct.error) as e:
        print(json.dumps({"mode":"native_input_audit_refused","passed":False,"reason":str(e)},sort_keys=True))
        return 1


if __name__=="__main__":
    sys.exit(main())
