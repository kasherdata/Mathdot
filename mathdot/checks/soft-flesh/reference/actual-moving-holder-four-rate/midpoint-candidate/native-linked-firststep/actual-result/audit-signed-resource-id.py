"""Test-only independent linked midpoint packet auditor; no reference injection.
Linked mode consumes real host directory only; self-control uses prior standalone packet.
No Godot API, native solver, C++ shim or reference material implementation imported.
"""
import argparse, hashlib, json, math, pathlib, subprocess
from fractions import Fraction
import numpy as np
P=pathlib.Path
R=.065; MU=700.; LAM=35000.-2*MU/3; RHO=1000.; TAU=.012; ETA=MU*TAU; H=1./60
TOL=2.9575e-6; ABSW=1e-10; REL=1e-8; ABSF=1e-8; AFF=1e-10
SHA_FIX="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
SHA_SEED="40b7224e236afc47de4464afef59d996d6114b9604c4466bc8eb99bc57446c80"
SHA_REF="e0d6de26574dee6c6cf4b4e7a9bfd85ea8f5389e56135dbcab342212dcb3e373"
SHA_BOUNDS="c95120154882262887e7aae772f1687577fa400b69f110f4cbbe797ad28c2b23"
SHA_ACCEPT="9309bb411d789bb5f383e93e86ac3d7d698e3978f7ee169480395b650f61bd89"
SHA_NODE="87074dca5e3934f270bf6a4c082d5b2ce09cad75c452a1f812748b106bb860c6"
SHA_OLD="2903124d80b42fff79e31dcf983139ff4b466c0ed77b76d05fbd5d8daad61873"
def need(x,msg):
 if not bool(x): raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def read(p,h=None):
 b=P(p).read_bytes()
 if h: need(sha(b)==h,"pinned SHA "+str(p))
 return b
def packet(b,n):
 need(len(b)==n*405*3*8,"packet length")
 z=np.frombuffer(b,dtype="<f8").reshape(n,405,3)
 need(np.isfinite(z).all(),"packet finite")
 return z
def same(x,y): return x.shape==y.shape and x.dtype==y.dtype and x.tobytes()==y.tobytes()
def mx(x): return float(np.max(np.abs(x),initial=0))
def sumdot(x,y): return math.fsum(float(a)*float(b) for a,b in zip(x.ravel(),y.ravel(),strict=True))
def close(a,b,tol=ABSW):
 need(np.isfinite(a) and np.isfinite(b) and abs(a-b)<=tol+REL*abs(b),"work/report agreement")
 return float(abs(a-b))
def F(x): return Fraction.from_float(float(x))
def bounds(X,q,cp,non,b,holder):
 # exact fractions: both original solver's mathematical box and represented actual holder.
 need(same(q[cp,2],X[cp,2]) and np.all(q[non,2]>0) and np.all(q[:,2]>=0),"cap and floor")
 cx,cy,hx,hy=holder
 for x,y,z in q:
  need(abs(F(x)+F(1.08*R))<F(.25) and abs(F(y))<F(.25),"frozen box")
  need(abs(F(x)-F(cx))<F(hx) and abs(F(y)-F(cy))<F(hy),"actual box footprint")
 need(np.all(q[:,0]>=b[0]) and np.all(q[:,0]<=b[1]) and np.all(q[:,1]>=b[2]) and np.all(q[:,1]<=b[3]),"represented frozen box bounds")
 p=q[cp,:2].reshape(-1)
 need(np.all(p>=b[4:166]) and np.all(p<=b[166:328]) and np.all(p>=b[328:490]) and np.all(p<=b[490:652]),"represented slide bounds")
 for i in cp:
  for a in (0,1):
   d=abs(F(q[i,a])-F(X[i,a]))
   need(d<F(1.10*R) and d<=F(.5*R),"exact original and supplemental slide")
def geometry_and_work(X,x,v0,q,v,m,fixture):
 t=np.asarray(fixture["tets"],int); faces=np.asarray(fixture["boundary"],int); cp=np.asarray(fixture["cap"],int)
 mask=np.zeros(len(X),bool);mask[cp]=True;free=np.ones(X.shape,bool);free[cp,2]=False
 # Independent element gradient via relative edges times original inverse;
 # absolute-coordinate formulation used elsewhere is mathematically equivalent.
 Dm=np.transpose(X[t[:,1:]]-X[t[:,0,None]],(0,2,1))
 det0=np.linalg.det(Dm);need(np.all(det0>0),"positive rest tets")
 vi=det0/6; inv=np.linalg.inv(Dm);grad=np.concatenate((-inv.sum(axis=1)[:,None,:],inv),axis=1)
 mass=np.zeros(len(X));np.add.at(mass,t.ravel(),np.repeat(vi*RHO/4,4))
 need(np.all(mass>0),"positive masses")
 capfaces=faces[np.all(mask[faces],axis=1)];dome=faces[np.any(~mask[faces],axis=1)]
 B=np.zeros((len(X),len(X)))
 for f in capfaces:
  a=.5*np.linalg.norm(np.cross(X[f[1]]-X[f[0]],X[f[2]]-X[f[0]]))
  B[np.ix_(f,f)]+=MU*.2/R*a/12*(np.eye(3)+1.)
 def cap(y):
  z=np.zeros_like(y);z[:,:2]=B@ y[:,:2];return z
 def defm(y):
  return np.transpose(y[t[:,1:]]-y[t[:,0,None]],(0,2,1))@inv
 def nh(y):
  z=np.linalg.det(y);need(np.all(z>.05),"det floor")
  l=np.log(z);return .5*MU*(np.sum(y*y,axis=(1,2))-3)-MU*l+.5*LAM*l*l, MU*y+(LAM*l-MU)[:,None,None]*np.linalg.inv(y).transpose(0,2,1)
 def dev(c):return c-np.trace(c,axis1=1,axis2=2)[:,None,None]*np.eye(3)/3
 def scatter(P):
  e=np.einsum("tia,tna,t->tni",P,grad,vi)
  o=np.zeros_like(X);np.add.at(o,t.ravel(),e.reshape(-1,3));return o
 def edge_ratio(y,fs):
  ed=np.unique(np.sort(fs[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0)
  z=np.linalg.norm(y[ed[:,1]]-y[ed[:,0]],axis=1)/np.linalg.norm(X[ed[:,1]]-X[ed[:,0]],axis=1)
  need(np.isfinite(z).all() and np.all(z>0) and z.max()<1.4,"all skin/dome gate")
  return float(z.max())
 def gm(y):
  z=np.linalg.det(defm(y));vr=float(np.dot(vi,z)/sum(vi))
  need(abs(vr-1)<=.03 and z.min()>.05,"volume/det gate")
  return dict(volume_ratio=vr,min_J=float(z.min()),max_skin=edge_ratio(y,faces),max_dome=edge_ratio(y,dome),min_z_m=float(y[~mask,2].min()),max_slide_m=mx(y[cp,:2]-X[cp,:2]))
 gs=[gm(y) for y in (x,q,m)]
 F0,F1,Fm,dF=map(defm,(x,q,m,q-x));dx=q-x
 e0,p0=nh(F0);e1,p1=nh(F1);em,pm=nh(Fm)
 dB=dev(F1.transpose(0,2,1)@F1)-dev(F0.transpose(0,2,1)@F0)
 pmat=ETA/H*(Fm@dB)
 need(max(mx(F1-F0-dF),mx(Fm-.5*(F0+F1)),mx(dB-dev(Fm.transpose(0,2,1)@dF+dF.transpose(0,2,1)@Fm)))<=AFF,"independent affine secants")
 fi=mass[:,None]/H*(v-v0);fn=scatter(pm);fc=cap(m-X);ff=TAU/H*cap(dx);fm=scatter(pmat)
 rr=fi+fn+fc+ff+fm;res=mx(rr[free]);need(res<TOL,"independent final stationarity")
 dK=.5*sumdot(mass[:,None]*np.ones_like(v),v*v-v0*v0)
 dCap=.5*(sumdot(q-X,cap(q-X))-sumdot(x-X,cap(x-X)))
 dNH=math.fsum(float(a)*float(b) for a,b in zip(vi,e1-e0,strict=True))
 DI=TAU/H*sumdot(dx,cap(dx));DM=ETA/(2*H)*math.fsum(float(a)*float(b) for a,b in zip(vi,np.sum(dB*dB,axis=(1,2)),strict=True))
 RNH=sumdot(fn,dx)-dNH;Wres=sumdot(rr,dx);Wbound=res*math.fsum(abs(float(a)) for a in dx[free]);matw=math.fsum(float(a)*float(b) for a,b in zip(vi,np.sum(pmat*dF,axis=(1,2)),strict=True))
 need(DI>=0 and DM>=0 and abs(Wres)<=Wbound+ABSW+REL*Wbound,"independent dissipation/work")
 closure=dK+dCap+dNH+DI+DM+RNH-Wres
 err=[close(sumdot(fi,dx),dK),close(sumdot(fc,dx),dCap),close(sumdot(ff,dx),DI),close(sumdot(fm,dx),matw),close(matw,DM),close(closure,0.)]
 # Independent represented Newton action for actual iteration0 qtrial=x.
 # Only meaningful if actual metadata confirms one Newton update and no backtrack.
 f0=-2*mass[:,None]/H*v0+scatter(p0)+cap(x-X)
 invT=np.linalg.inv(F0).transpose(0,2,1); l=np.log(np.linalg.det(F0))
 dnh=.5*(MU*dF+LAM*np.sum(invT*dF,axis=(1,2))[:,None,None]*invT-(LAM*l-MU)[:,None,None]*(invT@dF.transpose(0,2,1)@invT))
 dmat=ETA/H*(F0@dev(F0.transpose(0,2,1)@dF+dF.transpose(0,2,1)@F0))
 act=2*mass[:,None]/H**2*dx+(.5+TAU/H)*cap(dx)+scatter(dnh+dmat)
 ir=mx(f0[free]);lr=mx((act+f0)[free]);source=dict(initial_residual_N=ir,represented_newton_residual_N=lr,relative=lr/max(ir,1e-12))
 return gs,dict(residual_N=res,kinetic_change_J=dK,cap_change_J=dCap,NH_change_J=dNH,interface_work_J=DI,material_work_J=DM,NH_remainder_J=RNH,residual_work_J=Wres,residual_work_bound_J=Wbound,closure_J=closure,max_identity_error_J=max(err),linear=source)
def signed_ref_id(value):
 # Godot ObjectID sets bit 63 for RefCounted; Variant JSON carries signed int64.
 return type(value) is int and -(1<<63)<value<0 and ((value & ((1<<64)-1))>>24)&((1<<39)-1)!=0
def nonref_id(value):
 return type(value) is int and 0<value<(1<<63) and (value>>24)!=0
def live_rid(value):
 return type(value) is int and 1<=value>>32<=0x7ffffffe
def check_holder(h):
 need(all(nonref_id(h[k]) for k in ("shape_node_id","body_node_id")) and all(live_rid(h[k]) for k in ("body_rid","shape_rid")) and signed_ref_id(h["shape_resource_id"]),"actual holder identity")
 cx,cy,cz,hx,hy,hz=[h[k] for k in ("center_x_m","center_y_m","center_z_m","half_x_m","half_y_m","half_z_m")]
 need(cx==float(np.float32(-1.08*R)) and cy==0 and cz==float(np.float32(-.01)) and hx==hy==.25 and hz==float(np.float32(.01)) and F(cz)+F(hz)==0,"actual represented holder dimensions/top")
 return cx,cy,hx,hy
def check_linked(D,fixture,seed,q,v,m,q0,v0):
 receipt=read(D/"native-midpoint-firststep.json");j=json.loads(receipt)
 need(j["renderer"]=="forward_plus" and j["driver"]=="vulkan" and j["display"].lower()!="headless" and j["owner_tag"]==104 and j["dt"]==H and j["checks"]>0,"linked actual host header")
 for k,h in (("input_sha256",SHA_SEED),("bounds_sha256",SHA_BOUNDS),("fixture_sha256",SHA_FIX),("reference_sha256",SHA_REF)):need(j[k]==h,k)
 skin=fixture["skin"];mp={v:i for i,v in enumerate(skin)};idx=[mp[t[i]] for t in fixture["boundary"] for i in (0,2,1)]
 need(j["skin_ids"]==skin and j["indices"]==idx,"linked topology")
 captures=("primary-initial","primary-committed","sibling-initial","sibling-committed","rollback-before","rollback-after")
 suff=("qv.bin","surface.varbin","vertices.bin","indices.bin","normals.bin")
 candidates=("primary-candidate-qvqmid.bin","sibling-candidate-qvqmid.bin","rollback-candidate-qvqmid.bin")
 names={p+"-"+s for p in captures for s in suff}|set(candidates)
 need(set(j["receipts"])==names,"exact array receipts")
 blobs={n:read(D/n) for n in names}
 for n,b in blobs.items():need(j["receipts"][n]==dict(sha256=sha(b),bytes=len(b)),"receipt digest "+n)
 for f in candidates:need(blobs[f]==blobs[candidates[0]],"candidate sibling/rollback bytes")
 iq=q0.astype("<f8").tobytes()+v0.astype("<f8").tobytes()
 cq=q.astype("<f8").tobytes()+v.astype("<f8").tobytes()
 for p in captures:
  accepted=p.endswith("committed"); expect=cq if accepted else iq
  need(blobs[p+"-qv.bin"]==expect,"actual committed packet "+p)
  verts=blobs[p+"-vertices.bin"];expected=(q if accepted else q0)[skin].astype("<f4").tobytes()
  need(verts==expected,"direct exact binary32 skin "+p)
  need(blobs[p+"-indices.bin"]==np.asarray(idx,dtype="<i4").tobytes(),"clockwise indices")
  normals=np.frombuffer(blobs[p+"-normals.bin"],dtype="<f4")
  need(normals.size==len(skin)*3 and np.isfinite(normals).all(),"actual normal bytes")
  need(len(blobs[p+"-surface.varbin"])>0,"actual surface bytes")
 for x,y in (("primary-initial","sibling-initial"),("primary-initial","rollback-before"),("primary-initial","rollback-after"),("primary-committed","sibling-committed")):
  need(all(blobs[x+"-"+s]==blobs[y+"-"+s] for s in suff),"rollback/sibling complete bytes")
 h1=check_holder(j["primary_holder"]);h2=check_holder(j["sibling_holder"]);need(h1==h2,"same holder geometry")
 for key in ("shape_node_id","body_node_id","shape_resource_id","body_rid","shape_rid"):need(j["primary_holder"][key]!=j["sibling_holder"][key],"distinct holder ID "+key)
 for key in ("owner","mesh_id","initial_rid"):need(j["primary_"+key]!=j["sibling_"+key],"distinct sibling "+key)
 for p in ("primary","sibling","rollback"):
  s=j[p];need(s["abi_version"]==1 and s["residual_N"]<TOL and s["iterations"]==1 and s["backtracks"]==0,"raw packet cannot validate a multi-iteration/backtracked solve")
  need(live_rid(s["scratch_mesh_rid"]) and signed_ref_id(s["scratch_mesh_resource_id"]),"scratch IDs")
 for key in ("abi_version","iterations","evaluations","backtracks","swaps","residual_N","max_linear_residual_N","endpoint","midpoint"):
  need(j["primary"][key]==j["sibling"][key] and j["primary"][key]==j["rollback"][key],"exact statistics "+key)
 need(j["primary"]["scratch_mesh_rid"]!=j["primary_initial_rid"] and j["sibling"]["scratch_mesh_rid"]!=j["sibling_initial_rid"],"distinct replacement meshes")
 return j,h1,sha(receipt)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--seed-dir",type=P,required=True);ap.add_argument("--fixture",type=P,required=True);ap.add_argument("--geometry-js",type=P,required=True);mp=ap.add_mutually_exclusive_group(required=True);mp.add_argument("--linked-dir",type=P);mp.add_argument("--standalone-packet",type=P);ap.add_argument("--standalone-frames",type=P);ap.add_argument("--out",type=P);a=ap.parse_args()
 seed=read(a.seed_dir/"neutral-input-f64le.bin",SHA_SEED);ref=read(a.seed_dir/"neutral-firststep60-reference-f64le.bin",SHA_REF)
 b=np.frombuffer(read(a.seed_dir/"holder-bounds-f64le.bin",SHA_BOUNDS),dtype="<f8");need(b.shape==(652,),"bounds packet")
 accept=json.loads(read(a.seed_dir/"acceptance.json",SHA_ACCEPT))
 fixture=json.loads(read(a.fixture,SHA_FIX));read(a.geometry_js,SHA_NODE)
 X,x,v0=packet(seed,3);qr,vr,mr=packet(ref,3);need(same(X,np.asarray(fixture["v"],dtype="<f8")),"exact fixture rest")
 if a.linked_dir:
  need(a.out is not None and not a.out.exists(),"fresh audit output required")
  raw=read(a.linked_dir/"primary-candidate-qvqmid.bin")
 else:
  need(a.standalone_frames is not None and a.out is None,"selfcontrol only old explicit files, no output")
  raw=read(a.standalone_packet,SHA_OLD)
 q,v,m=packet(raw,3)
 error=[mx(q-qr),mx(v-vr),mx(m-mr)]
 need(all(e<=t for e,t in zip(error,[accept["first_step_max_absolute_position_component_m"],accept["first_step_max_absolute_velocity_component_m_s"],accept["first_step_max_absolute_true_midpoint_component_m"]],strict=True)),"predeclared empirical tolerances")
 need(same(m,x+.5*(q-x)) and mx(v-(2*(q-x)/H-v0))<=1e-12 and mx(q-x)>1e-5,"true midpoint, velocity, nonzero displacement")
 cp=np.asarray(fixture["cap"],int);non=np.setdiff1d(np.arange(405),cp)
 need(np.all(v[cp,2]==0) and np.all(v0[cp,2]==0),"exact cap normal velocity")
 if a.linked_dir:j,holder,metadata_sha=check_linked(a.linked_dir,fixture,seed,q,v,m,x,v0)
 else:j=None;holder=(float(np.float32(-1.08*R)),0.,.25,.25);metadata_sha=None
 for st in (x,q,m):bounds(X,st,cp,non,b,holder)
 gs,work=geometry_and_work(X,x,v0,q,v,m,fixture)
 need(work["linear"]["relative"]<=1e-8,"independent represented one-update residual")
 mismatch={}
 if j:
  for p in ("primary","sibling","rollback"):
   s=j[p];close(work["residual_N"],s["residual_N"],ABSF)
   need(s["max_linear_residual_N"]<=1e-8*max(work["linear"]["initial_residual_N"],1e-12),"reported linear residual")
   mismatch[p]={z:{k:abs(v-s[z][k]) for k,v in gs[i].items()} for z,i in [("endpoint",1),("midpoint",2)]}
 frames=[dict(label=k,positions=z.tolist()) for k,z in [("initial",x),("native_endpoint1",q),("native_midpoint1",m)]]
 if a.linked_dir:
  a.out.mkdir(exist_ok=False);fp=a.out/"actual-linked-frames.json";fp.write_text(json.dumps(frames,separators=(",",":"),allow_nan=False)+"\n")
 else:
  fp=a.standalone_frames;need(json.loads(read(fp))==frames,"actual standalone frames exact numeric source")
 got=subprocess.run(["node",str(a.geometry_js),str(a.fixture),str(fp),SHA_FIX,sha(fp.read_bytes())],check=True,capture_output=True,text=True)
 exact=json.loads(got.stdout);need(len(exact["frames"])==3 and exact["controls"]["all_pass"],"exact sampled geometry")
 out=dict(scope="ACTUAL_LINKED_FIRSTSTEP_AUDIT" if j else "STANDALONE_SELF_CONTROL_ONLY",result="PASS",packet_sha256=sha(raw),standalone_byte_equal=sha(raw)==SHA_OLD,metadata_sha256=metadata_sha,predeclared_errors=error,geometry=gs,work=work,geometry_stat_differences_diagnostic=mismatch,exact_geometry=exact,limits=["No continuous swept geometry, production, real-time, or visual acceptance.", "varbin not separately decoded; compared complete bytes rollback/sibling, raw vertices and indices exact.", "Single Newton update only; independent represented increment, not unrounded internal direction."])
 if j:(a.out/"linked-audit.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
 print(json.dumps(out,indent=2,allow_nan=False))
if __name__=="__main__":main()
