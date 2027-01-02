#!/usr/bin/env python3
"""Ordinary Blender comparison only; frozen inputs/previous successes untouched.
Run wrapper with python3; five isolated Blender workers. No user-PC use."""
import argparse, base64, hashlib, json, pathlib, subprocess, sys, tempfile
CAP=16*1024*1024
NAMES=["A_base","B_tall_lean","C_short_broad","D_upper_broad","E_fuller_mid"]
SETTINGS={"surface_deform":"strict exact-rest bind; no delayed pose bind","smooth_factor":.25,"smooth_iterations":2,"shrinkwrap_method":"NEAREST_SURFACEPOINT","shrinkwrap_mode":"OUTSIDE_SURFACE","shrinkwrap_offset_m":.008,"rest_parity_m":.000002}
def digest(b): return hashlib.sha256(b).hexdigest()
def raw(packet,length):
    b=base64.b64decode(packet["base64"],validate=True)
    if len(b)!=length or packet["bytes"]!=length or digest(b)!=packet["sha256"]: raise ValueError("invalid packet")
    return b
def pack(a):
    b=a.astype("<f4",copy=False).tobytes()
    return {"bytes":len(b),"sha256":digest(b),"base64":base64.b64encode(b).decode("ascii")}
def read(path):
    b=pathlib.Path(path).read_bytes()
    if not 0<len(b)<=CAP: raise ValueError("exchange bound")
    return json.loads(b),digest(b)
def write(path,obj):
    b=json.dumps(obj,separators=(",",":"),allow_nan=False).encode()
    if not 0<len(b)<=CAP: raise ValueError("output bound")
    with open(path,"xb") as f:f.write(b)
def load_export(path):
    d,h=read(path)
    if d["schema"]!="mathdot_exact_native_mannequin_pose_export_v1" or d["float_format"]!="little_endian_f32_xyz_i32_indices" or len(d["matrix"])!=250 or len(d["bodies"])!=5 or d["offset_m"]!=.008 or d["body_gap_m"]!=.005 or d["accepted_views"]!=0: raise ValueError("wrong exact exchange")
    if len({(r["body"],r["pose"],r["outfit"]) for r in d["matrix"]})!=250 or any(r["mask_enabled"] for r in d["matrix"]): raise ValueError("matrix invalid")
    return d,h
def worker(args):
    import bpy
    import numpy as np
    d,h=load_export(args.input)
    x=next(b for b in d["bodies"] if b["name"]==args.body)
    def verts(packet,n):return np.frombuffer(raw(packet,n*12),dtype="<f4").reshape(n,3).copy()
    def ix(packet,n):return np.frombuffer(raw(packet,n*12),dtype="<i4").reshape(n,3).copy()
    rb=x["rest_body"];rg=x["rest_shirt"]
    V=verts(rb["xyz_f32le"],3618);F=ix(rb["tri_i32le"],7232)
    S=verts(rg["xyz_f32le"],604);G=ix(rg["tri_i32le"],1117)
    for z,n in ((rb,3618),(rg,604)):
        raw(z["bones_i32le"],n*8*4);raw(z["weights_f32le"],n*8*4)
    anchors=np.frombuffer(raw(x["chart_faces_i32le"],604*4),dtype="<i4")
    bary=verts(x["chart_bary_f32le"],604)
    if np.any(anchors<0) or np.any(anchors>=7232) or not np.all((bary==0)|(bary==1)) or not np.all(bary.sum(1)==1):raise ValueError("chart invalid")
    ids=F[anchors,np.argmax(bary,axis=1)].astype("<i4")
    if digest(ids.tobytes())!=d["anchor_ids_sha256"]:raise ValueError("anchor identity")
    def obj(name,v,i):
        m=bpy.data.meshes.new(name);m.from_pydata(v.tolist(),[],i[:,::-1].tolist());m.update()
        o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);return o
    def evaluate(o,i):
        bpy.context.view_layer.update()
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        try:
            if len(me.polygons)!=len(i) or any(tuple(p.vertices)!=tuple(t[::-1]) for p,t in zip(me.polygons,i)):raise ValueError("evaluated triangle identity changed")
            v=np.empty((len(me.vertices),3),dtype="<f4");me.vertices.foreach_get("co",v.ravel())
            if not np.isfinite(v).all():raise ValueError("nonfinite geometry")
            return v
        finally:ev.to_mesh_clear()
    body=obj("immutable_exported_body",V,F)
    cloth=obj("surface_deform_shirt",S,G)
    bpy.context.view_layer.objects.active=cloth;cloth.select_set(True)
    sd=cloth.modifiers.new("ordinary_surface_deform","SURFACE_DEFORM");sd.target=body
    bind={"ok":False,"reason":"unattempted"}
    try:
        bpy.context.view_layer.update()
        if not np.array_equal(evaluate(body,F),V):raise ValueError("body not exact rest before bind")
        bpy.ops.object.surfacedeform_bind(modifier=sd.name)
        rest=evaluate(cloth,G)
        parity=float(np.linalg.norm(rest.astype(float)-S.astype(float),axis=1).max())
        bind={"ok":bool(sd.is_bound) and parity<=SETTINGS["rest_parity_m"],"bound_at_exact_rest":bool(sd.is_bound),"max_rest_vertex_error_m":parity}
        if not bind["ok"]:bind["reason"]="strict Blender bind/rest parity refusal; never rebind"
    except Exception as e:
        bind={"ok":False,"reason":"strict bind exception: "+str(e)}
    # Delete failed modifier before any pose, preventing delayed bind.
    if not bind["ok"]:cloth.modifiers.remove(sd)
    def chain(o):
        sm=o.modifiers.new("limited_smooth","SMOOTH");sm.factor=.25;sm.iterations=2
        sw=o.modifiers.new("outward_shrinkwrap","SHRINKWRAP");sw.target=body;sw.wrap_method="NEAREST_SURFACEPOINT";sw.wrap_mode="OUTSIDE_SURFACE";sw.offset=.008
        return sm,sw
    if bind["ok"]:sm,sw=chain(cloth)
    independent=obj("bounded_lbs_shirt_shrinkwrap",S,G);chain(independent)
    # In-memory target coordinates are loaded verbatim from each exported
    # pose, not recomputed or changed by the fit. Avoid shape-key blending
    # roundoff; restore exact imported rest after all evaluations.
    def posed_body(packet):
        P=verts(packet,3618);body.data.vertices.foreach_set("co",P.ravel());body.data.update()
        if not np.array_equal(evaluate(body,F),P):raise ValueError("Blender evaluated body differs from exact export")
        return P
    def success(v,body_packet):
        if v.shape!=(604,3):raise ValueError("garment vertex count changed")
        return {"state":"candidate_geometry_only","xyz_f32le":pack(v),"body_xyz_sha256":body_packet["sha256"]}
    def refused(reason):return {"state":"refused","reason":reason}
    rows=[]
    for p in x["poses"]:
        r={"pose":p["pose"],"withheld":p["withheld"],"frozen_valid":p["frozen_valid"],"methods":{}}
        if not p["frozen_valid"]:
            r["state"]="blocked_body";rows.append(r);continue
        for kind,field,valid in (("native","native_body_xyz_f32le","native_body_valid"),("frozen","frozen_body_xyz_f32le","frozen_body_valid_actual")):
            if not p[valid]:
                r["methods"][kind]={"state":"blocked_body"};continue
            packet=p[field];P=posed_body(packet);methods={}
            if bind["ok"]:
                if not sd.is_bound:raise ValueError("ordinary bind lost before pose")
                sm.show_viewport=False;sw.show_viewport=False
                methods["surface_deform"]=success(evaluate(cloth,G),packet)
                sm.show_viewport=True;sw.show_viewport=True
                methods["surface_deform_smooth_shrink"]=success(evaluate(cloth,G),packet)
                if not sd.is_bound:raise ValueError("ordinary bind lost during pose")
            else:
                methods["surface_deform"]=refused(bind["reason"])
                methods["surface_deform_smooth_shrink"]=refused(bind["reason"])
            if kind=="native":
                # Conventional chain from the exact old LBS shirt. No
                # Surface Deform dependency, no frozen mixed-method path.
                posed=verts(p["bounded_lbs_shirt_xyz_f32le"],604)
                independent.data.vertices.foreach_set("co",posed.ravel());independent.data.update()
                methods["bounded_lbs_smooth_shrink"]=success(evaluate(independent,G),packet)
            if not np.array_equal(evaluate(body,F),P):raise ValueError("body modified by garment evaluation")
            r["methods"][kind]=methods
        rows.append(r)
    body.data.vertices.foreach_set("co",V.ravel());body.data.update()
    if len(rows)!=10 or not np.array_equal(evaluate(body,F),V):raise ValueError("body rest or pose denominator changed")
    write(args.output,{"name":args.body,"export_sha256":h,"blender_version":bpy.app.version_string,"strict_bind":bind,"poses":rows})
def wrapper(args):
    d,h=load_export(args.input);result=[]
    if pathlib.Path(args.output).exists():raise ValueError("fresh output required")
    with tempfile.TemporaryDirectory(prefix="mathdot-blender-baseline-",dir=str(pathlib.Path(args.output).resolve().parent)) as td:
        for name in NAMES:
            out=str(pathlib.Path(td)/(name+".json"))
            cmd=[args.blender,"--background","--factory-startup","--disable-autoexec","--python-exit-code","2","--python",str(pathlib.Path(__file__).resolve()),"--","--worker","--input",str(pathlib.Path(args.input).resolve()),"--output",out,"--body",name]
            p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
            log=p.stdout
            # Reject native modifier warning even if Blender reports bound
            # later. Never count a deferred bind as a valid baseline.
            warning="Target contains invalid polygons" in log
            if p.returncode or not pathlib.Path(out).exists():raise RuntimeError(name+" worker failed: "+log[-4000:])
            row,_=read(out)
            if row["name"]!=name or row["export_sha256"]!=h or len(row["poses"])!=10:raise ValueError("worker identity")
            row["bind_warning_invalid_polygons"]=warning
            row["worker_log_sha256"]=digest(log.encode())
            row["worker_log_tail"]=log[-3000:]
            if warning:
                row["strict_bind"]["ok"]=False
                row["strict_bind"]["reason"]="native modifier invalid-polygon warning; strict refusal"
                for pose in row["poses"]:
                    for methods in pose["methods"].values():
                        for m in ("surface_deform","surface_deform_smooth_shrink"):
                            if m in methods:methods[m]=refused_warning()
            result.append(row)
    write(args.output,{"schema":"mathdot_ordinary_blender_pose_candidates_v1","export_sha256":h,"historical_report_sha256":d["historical_report_sha256"],"engine_commit":d["engine_commit"],"settings":SETTINGS,"matrix":d["matrix"],"bodies":result,"accepted_views":0})
def refused_warning():return {"state":"refused","reason":"strict native invalid-polygon bind warning"}
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",required=True);parser.add_argument("--output",required=True)
    parser.add_argument("--blender",default="blender");parser.add_argument("--worker",action="store_true");parser.add_argument("--body",choices=NAMES)
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    ns=parser.parse_args(argv)
    if ns.worker:worker(ns)
    else:wrapper(ns)
