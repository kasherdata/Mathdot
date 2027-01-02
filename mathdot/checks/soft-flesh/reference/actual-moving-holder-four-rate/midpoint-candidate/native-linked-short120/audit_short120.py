"""Independent linked 120-step packet auditor, no solver input or engine invocation.
Selftest only uses frozen CPU comparator and never claims linked/render acceptance.
"""
import argparse, importlib.util, json, pathlib, subprocess, io
import numpy as np
from PIL import Image
P=pathlib.Path
BASE_SHA="886f664099cab726a1444047137c7fcc08713817da3f02c893a00602498871f4"
REF_SHA="994fe6e660b4a67f9b332ad185ceb7b9c00d1a31b66231182aa6c6d171d41178"
STEPS=120
EVEN=list(range(0,121,2))
SIZE=29160
def load_audit(path):
 import hashlib
 if hashlib.sha256(path.read_bytes()).hexdigest()!=BASE_SHA: raise ValueError("old independent auditor pin")
 spec=importlib.util.spec_from_file_location("old_audit",path)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def audit(args):
 a=load_audit(args.old_audit); need=a.need; sha=a.sha; read=a.read; same=a.same; mx=a.mx
 fixture=json.loads(read(args.fixture,a.SHA_FIX));read(args.geometry_js,a.SHA_NODE)
 X,x0,v0=a.packet(read(args.seed/"neutral-input-f64le.bin",a.SHA_SEED),3)
 need(same(X,np.asarray(fixture["v"],dtype="<f8")),"frozen rest")
 b=np.frombuffer(read(args.seed/"holder-bounds-f64le.bin",a.SHA_BOUNDS),dtype="<f8")
 acc=json.loads(read(args.seed/"acceptance.json",a.SHA_ACCEPT))
 rr=read(args.reference,REF_SHA);need(len(rr)==STEPS*SIZE,"frozen comparator packet length")
 ref=a.packet(rr,STEPS*3).reshape(STEPS,3,405,3)
 cp=np.asarray(fixture["cap"],int);non=np.setdiff1d(np.arange(405),cp)
 scope="REFERENCE_SELF_CONTROL_ONLY"; j=None
 holder=(float(np.float32(-1.08*a.R)),0.,.25,.25)
 if args.actual:
  scope="ACTUAL_LINKED_SHORT120_AUDIT"
  D=args.actual
  j=json.loads(read(D/"native-midpoint-short120.json"))
  need(j["renderer"]=="forward_plus" and j["driver"]=="vulkan" and j["display"].lower()!="headless" and j["owner_tag"]==104 and j["rate_hz"]==60 and j["dt"]==a.H and j["steps"]==120,"linked actual host header")
  need(j["input_sha256"]==a.SHA_SEED and j["bounds_sha256"]==a.SHA_BOUNDS and j["fixture_sha256"]==a.SHA_FIX and j["reference_sha256"]==REF_SHA,"same frozen inputs, comparator external")
  need(j["skin_ids"]==fixture["skin"],"actual skin topology")
  skin=fixture["skin"]; mp={v:i for i,v in enumerate(skin)}
  idx=np.asarray([mp[t[i]] for t in fixture["boundary"] for i in (0,2,1)],dtype="<i4")
  need(j["indices"]==idx.tolist(),"actual clockwise index topology")
  holder=a.check_holder(j["primary_holder"]);need(holder==a.check_holder(j["sibling_holder"]),"identical actual holder geometry")
  for k in ["shape_node_id","body_node_id","shape_resource_id","body_rid","shape_rid"]:need(j["primary_holder"][k]!=j["sibling_holder"][k],"distinct sibling holder "+k)
  for k in ("owner","mesh_id","initial_rid"):need(j["primary_"+k]!=j["sibling_"+k],"distinct siblings "+k)
  for k in ("primary_owner","sibling_owner","primary_mesh_id","sibling_mesh_id"):need(a.nonref_id(j[k]),"live Node ID")
  for k in ("primary_initial_rid","sibling_initial_rid"):need(a.live_rid(j[k]),"live initial RID")
  suff=("qv.bin","surface.varbin","vertices.bin","indices.bin","normals.bin")
  names={"primary-qvqmid.bin","sibling-qvqmid.bin","rollback-candidate60-qvqmid.bin"}|{f"{p}-{s}" for p in ("rollback-before59","rollback-after59") for s in suff}|{f"frame-{k:03d}-{s}" for k in EVEN for s in (*suff,"viewport.png")}
  names|={f"{p}-state-{k:03d}-{s}" for p in ("primary","sibling") for k in range(121) for s in suff}|{f"{p}-candidate-{k:03d}.bin" for p in ("primary","sibling") for k in range(1,121)}
  need(set(j["receipts"])==names,"receipt exact coverage")
  blobs={n:read(D/n) for n in names}
  for n,v in blobs.items():need(j["receipts"][n]==dict(sha256=sha(v),bytes=len(v)),"receipt "+n)
  raw=blobs["primary-qvqmid.bin"];need(len(raw)==STEPS*SIZE and raw==blobs["sibling-qvqmid.bin"],"fresh sibling entire trajectory exact")
  rows=a.packet(raw,STEPS*3).reshape(STEPS,3,405,3)
  need(blobs["rollback-candidate60-qvqmid.bin"]==raw[59*SIZE:60*SIZE],"rollback candidate equals step60")
  need(all(blobs["rollback-before59-"+s]==blobs["rollback-after59-"+s] for s in suff),"rollback full bytes")
  rb=j["rollback"];need(rb["step"]==60 and rb["before_revision"]==rb["after_revision"]==59 and rb["after_owner"]==rb["before_owner"]==j["primary_owner"] and rb["before_mesh_id"]==rb["after_mesh_id"]==j["primary_mesh_id"] and rb["before_rid"]==rb["after_rid"] and a.live_rid(rb["before_rid"]) and rb["discarded"] is True,"rollback identities/revision")
  need(len(j["step_stats"])==STEPS and len(j["sibling_step_stats"])==STEPS,"each actual stat row")
  need(len(j["render_frames"])==61,"all actual render samples")
  for p in ("primary","sibling"):
   seq=[j[p+"_initial_rid"]]+[u["scratch_mesh_rid"] for u in j["step_stats" if p=="primary" else "sibling_step_stats"]]
   need(all(a.live_rid(x) for x in seq) and len(set(seq))==121,"every committed mesh RID distinct")
 elif args.core_only:
  scope="ACTUAL_STANDALONE_CORE_SHORT120_AUDIT"
  raw=read(args.core_only/"primary.bin");need(len(raw)==STEPS*SIZE and raw==read(args.core_only/"sibling.bin"),"actual core twin packet exact")
  need(raw[:SIZE]==read(args.first_native),"bit-exact prior actual linked first-step")
  rows=a.packet(raw,STEPS*3).reshape(STEPS,3,405,3)
 else:
  need(args.self_control,"explicit self-control only");raw=rr;rows=ref
 frames=[dict(label="seed",positions=x0.tolist())]; stats=[]
 def check_skin(prefix,q,v):
  need(blobs[prefix+"-qv.bin"]==q.astype("<f8").tobytes()+v.astype("<f8").tobytes(),"exact committed q/v "+prefix)
  need(blobs[prefix+"-vertices.bin"]==q[skin].astype("<f4").tobytes(),"exact actual projected skin "+prefix)
  need(blobs[prefix+"-indices.bin"]==idx.tobytes(),"clockwise indices "+prefix)
  norm=np.frombuffer(blobs[prefix+"-normals.bin"],dtype="<f4").reshape(len(skin),3).astype(float)
  need(np.isfinite(norm).all() and np.all(np.sum(norm*norm,axis=1)>.9),"actual normal length "+prefix)
  expected=np.zeros((len(skin),3));xyz=q[skin].astype("<f4").astype(float);tri=idx.reshape(-1,3)
  area=np.cross(xyz[tri[:,2]]-xyz[tri[:,0]],xyz[tri[:,1]]-xyz[tri[:,0]])
  np.add.at(expected,tri.ravel(),np.repeat(area,3,axis=0));mag=np.linalg.norm(expected,axis=1);need(np.all(mag>0),"expected normal defined")
  need(np.all(np.sum(norm*expected/mag[:,None],axis=1)>.99),"actual outward area-weighted normals "+prefix)
  need(len(blobs[prefix+"-surface.varbin"])>0,"actual serialized surface")
 x,v0p=x0,v0; a.bounds(X,x,cp,non,b,holder)
 for i,(q,v,m) in enumerate(rows,1):
  qr,vr,mr=ref[i-1];errors=[mx(q-qr),mx(v-vr),mx(m-mr)]
  limits=[1e-6,.00012,.5e-6] if i==1 else [1e-5,.0005,1e-5]
  need(all(e<=t for e,t in zip(errors,limits,strict=True)),f"predeclared comparator row {i}")
  need(same(m,x+.5*(q-x)) and mx(v-(2*(q-x)/a.H-v0p))<=1e-12,f"true represented midpoint/velocity row {i}")
  need(np.all(v[cp,2]==0) and np.all(v0p[cp,2]==0),"fixed cap normal velocity")
  if i==1:need(mx(q-x)>1e-5,"nonzero release")
  for st in (q,m):a.bounds(X,st,cp,non,b,holder)
  gs,w=a.geometry_and_work(X,x,v0p,q,v,m,fixture)
  need(w["linear"]["relative"]<=1e-8,"independent represented one-update residual")
  if j:
   s=j["step_stats"][i-1]; sib=j["sibling_step_stats"][i-1]
   for u in (s,sib):
    need(u["step"]==u["revision"]==i and u["time_s"]==1+i/60 and u["abi_version"]==1 and u["iterations"]==1 and u["backtracks"]==0 and u["residual_N"]<a.TOL,"actual one-update stats+time")
    a.close(w["residual_N"],u["residual_N"],a.ABSF)
    need(u["max_linear_residual_N"]<=1e-8*max(w["linear"]["initial_residual_N"],1e-12),"actual linear residual")
    for name,t in (("endpoint",gs[1]),("midpoint",gs[2])):
     for key,value in t.items():a.close(u[name][key],value,1e-8)
    need(a.live_rid(u["scratch_mesh_rid"]) and a.signed_ref_id(u["scratch_mesh_resource_id"]),"actual step resource identities")
   for k in ("step","revision","time_s","abi_version","iterations","evaluations","backtracks","swaps","residual_N","max_linear_residual_N","endpoint","midpoint"):need(s[k]==sib[k],"exact sibling stats "+k)
  stats.append(dict(step=i,time_s=1+i/60,errors=errors,work=w,geometry=gs[1:]))
  frames.extend((dict(label=f"endpoint-{i}",positions=q.tolist()),dict(label=f"midpoint-{i}",positions=m.tolist())))
  x,v0p=q,v
 if j:
  for k in range(121):
   q,v=(x0,v0) if k==0 else rows[k-1,:2]
   p=f"primary-state-{k:03d}";sib=f"sibling-state-{k:03d}"
   check_skin(p,q,v)
   need(all(blobs[p+"-"+name]==blobs[sib+"-"+name] for name in suff),"full sibling actual committed readback "+p)
   if k:
    need(blobs[f"primary-candidate-{k:03d}.bin"]==raw[(k-1)*SIZE:k*SIZE]==blobs[f"sibling-candidate-{k:03d}.bin"],"individual actual candidate row")
  need(j["viewport_size"]==[960,540],"actual pinned viewport size")
  q59,v59,_=rows[58];check_skin("rollback-before59",q59,v59);check_skin("rollback-after59",q59,v59)
  for k,s in zip(EVEN,j["render_frames"],strict=True):
   q,v=(x0,v0) if k==0 else rows[k-1,:2];prefix=f"frame-{k:03d}"
   need(s["step"]==s["revision"]==k and s["time_s"]==1+k/60 and s["owner"]==j["primary_owner"] and s["mesh_id"]==j["primary_mesh_id"] and a.live_rid(s["rid"]) and s["frame_post_draw"] is True,"actual render sync/revision "+prefix)
   want=j["primary_initial_rid"] if k==0 else j["step_stats"][k-1]["scratch_mesh_rid"]
   need(s["rid"]==want,"actual committed render RID "+prefix)
   check_skin(prefix,q,v)
   need(all(blobs[prefix+"-"+name]==blobs[f"primary-state-{k:03d}-"+name] for name in suff),"render synchronized raw capture")
   im=Image.open(io.BytesIO(blobs[prefix+"-viewport.png"]));need(im.format=="PNG" and im.size==tuple(j["viewport_size"]) and im.mode in ("RGB","RGBA"),"actual PNG format")
   im.load(); px=np.asarray(im.convert("RGB"));need(px.max()>px.min() and px.std()>0,"nonuniform viewport")
  need(all(type(s["process_frame"]) is int for s in j["render_frames"]) and all(y["process_frame"]>x["process_frame"] for x,y in zip(j["render_frames"],j["render_frames"][1:])),"strictly increasing actual displayed frame counters")
  need(len({sha(blobs[f"frame-{k:03d}-viewport.png"]) for k in EVEN})>1,"changing frame bytes")
 need(not args.out.exists(),"fresh audit output")
 args.out.mkdir();fp=args.out/"positions-for-exact-geometry.json"
 fp.write_text(json.dumps(frames,separators=(",",":"),allow_nan=False)+"\n")
 if not args.self_control:
  g=subprocess.run(["node",str(args.geometry_js),str(args.fixture),str(fp),a.SHA_FIX,sha(read(fp))],capture_output=True,check=True,text=True)
  exact=json.loads(g.stdout);need(len(exact["frames"])==241 and exact["controls"]=={"controls":14,"all_pass":True} and all(f["tets"]==1536 and f["boundary_faces"]==512 and f["exact_positive_tets"] and f["exact_volume_closed"] and f["embedded_boundary"] and f["global_pl_injective_by_Lipman_Theorem1"] for f in exact["frames"]),"all endpoint/midpoint geometry")
 else:exact=None
 report=dict(scope=scope,result="PASS",raw_sha256=sha(raw),position_max_m=max(s["errors"][0] for s in stats),velocity_max_m_s=max(s["errors"][1] for s in stats),midpoint_max_m=max(s["errors"][2] for s in stats),max_residual_N=max(s["work"]["residual_N"] for s in stats),max_work_closure_J=max(abs(s["work"]["closure_J"]) for s in stats),steps=stats,exact_geometry=exact,limits=["Sampled states only; no continuous swept guarantee.","Neutral simulation and actual software renderer only; no hardware GPU or production performance/visual quality claim.","PNG bytes do not alone prove geometry, actual engine surface readbacks are independent conjunction."])
 (args.out/"audit.json").write_text(json.dumps(report,allow_nan=False,indent=2)+"\n")
 print(scope,"PASS",len(stats),"rows",len(frames),"sampled positions")
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("old-audit","geometry-js","seed","fixture","reference","out"):p.add_argument("--"+k,type=P,required=True)
 g=p.add_mutually_exclusive_group(required=True);g.add_argument("--actual",type=P);g.add_argument("--self-control",action="store_true");g.add_argument("--core-only",type=P);p.add_argument("--first-native",type=P)
 audit(p.parse_args())
