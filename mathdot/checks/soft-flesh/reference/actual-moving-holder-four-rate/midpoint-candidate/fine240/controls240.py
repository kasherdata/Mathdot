"""Independent static, full-residual directional tangent and nonstationary work controls only."""
from pathlib import Path
import json, sys, hashlib, importlib.util
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from free_holder import *
from midpoint_holder import MidpointHolder
D = Path(__file__).resolve().parent.parent
TRACE = D/"four-rates/120hz.npz"
EXPECTED = "7627f67d477d23551cd80b366891d48eb26df3ec3328ba8c95a0f35ede992dc1"
QSHA = "131dcc061341c2682cef108416b9f86a3382930dcf4cee2a9439dcdcef91b8b5"
VSHA = "06d5fdfc2b047748e371138e84867e50c04df9ac94bb068ba66050ba17357e8c"
def arrsha(a): return hashlib.sha256(np.asarray(a,dtype="<f8").tobytes()).hexdigest()
for path,sha in [(D/"free_holder.py","b8230c31a4d4c476adf3abf04156b3cd8c1e2355523c99618b1e0a9fc12a4ff0"),(D/"side.py",SIDE_SHA),(D/"reference.py",REF_SHA),(D/"fixture-4.json",MESH_SHA),(TRACE,EXPECTED)]:
    pin(path,sha)
spec=importlib.util.spec_from_file_location("prior_side_exact",D/"side.py")
side=importlib.util.module_from_spec(spec); spec.loader.exec_module(side)
reference=side.load_reference(D/"reference.py")
model=MidpointHolder(side,D/"fixture-4.json",reference)
p=model.p
with np.load(TRACE,allow_pickle=False) as z:
    x_release=z["positions"][120].copy()
    v_release=z["velocities"][120].copy()
    need(z["times"][120]==1. and np.all(z["holder_translation"][120]==0), "source time")
need(arrsha(x_release)==QSHA and arrsha(v_release)==VSHA, "pinned release bytes")
a=np.zeros(3,dtype="<f8"); bb=model.bounds(a)
# Independent direct tet matrices from differences, not Pad.kinematics.
Dm=(p.X[p.t[:,1:]]-p.X[p.t[:,0,None]]).transpose(0,2,1)
Dm_inv=np.linalg.inv(Dm); volume=np.linalg.det(Dm)/6
Gd=np.zeros_like(p.G);Gd[:,1:]=Dm_inv;Gd[:,0]=-Gd[:,1:].sum(axis=1)
def DF(q):
    return (q[p.t[:,1:]]-q[p.t[:,0,None]]).transpose(0,2,1)@Dm_inv
def deviator(c):
    return c-np.einsum("tii,ab->tab",c,np.eye(3))/3.
def nh(F):
    J=np.linalg.det(F);L=np.log(J);it=np.linalg.inv(F).transpose(0,2,1)
    W=.5*p.mu*(np.sum(F**2,axis=(1,2))-3)-p.mu*L+.5*p.lam*L*L
    P=p.mu*F+(p.lam*L-p.mu)[:,None,None]*it
    return float(volume@W),P
def assemble(P):
    out=np.zeros_like(p.X)
    forces=np.einsum("tiA,taA,t->tai",P,Gd,volume,optimize=True)
    for j in range(4): np.add.at(out,p.t[:,j],forces[:,j])
    return out.ravel()
def direct_control(x,v,q,h,rc):
    dx=q-x; qm=x+.5*dx; v1=2*dx/h-v
    f0,f1,fm=DF(x),DF(q),DF(qm);db=deviator(f1.transpose(0,2,1)@f1-f0.transpose(0,2,1)@f0)
    E0,_=nh(f0); E1,_=nh(f1); _,pn=nh(fm)
    gm=assemble(model.eta/h*(fm@db));gn=assemble(pn)
    gi=p.md/h*(v1-v).ravel()
    gc=model.Ka@(qm-p.X).ravel();gf=TAU/h*(model.Ka@dx.ravel())
    rr=gi+gc+gf+gn+gm
    eI=.5*dot(p.md,v1.ravel()**2-v.ravel()**2)
    d0=(x-p.X).ravel();d1=(q-p.X).ravel()
    eCap=.5*(dot(d1,model.Ka@d1)-dot(d0,model.Ka@d0))
    DIf=TAU/h*dot(dx,model.Ka@dx.ravel())
    DMat=model.eta/(2*h)*float(volume@np.sum(db*db,axis=(1,2)))
    RNH=dot(gn,dx)-(E1-E0); work=dot(rr,dx)
    closure=eI+eCap+(E1-E0)+DIf+DMat+RNH-work
    need(DIf>=0 and DMat>=0,"independent dissipation signs")
    errors=dict(residual_N=mx((rr-rc)[p.free]),inertia_J=abs(dot(gi,dx)-eI),
          cap_J=abs(dot(gc,dx)-eCap),interface_J=abs(dot(gf,dx)-DIf),
          material_J=abs(dot(gm,dx)-DMat),closure_J=abs(closure))
    need(errors["residual_N"]<=ABS_FORCE,"independent residual error")
    need(max(v for k,v in errors.items() if k.endswith("_J"))<=ABS_WORK,"independent work error")
    return dict(errors=errors,interface_J=DIf,material_J=DMat,signed_NH_J=RNH)
rng=np.random.default_rng(0x4162)
results=[]
for hz in (240,):
    h=1./hz
    controls=model.s.interface_controls(h)
    row=dict(rate_hz=hz,interface_controls=controls,tests=[])
    for label,x,v in [("rest",p.X.copy(),np.zeros_like(p.X)),("actual_release",x_release,v_release)]:
        # Nonstationary admissible endpoint, not a time integration or predicted result.
        q=x+.2*h*v
        base,bad=model.midpoint_evaluate(q.ravel(),x,v,a,h,bb,True)
        need(base is not None,str(bad));res,H=base
        hf=H[p.free,:][:,p.free]
        errors=[]
        for i in range(8):
            d=np.zeros(p.ndof); d[p.free]=rng.uniform(-1.,1.,size=len(p.free))
            d/=mx(d); eps=1e-7*R
            plus,bp=model.midpoint_evaluate(q.ravel()+eps*d,x,v,a,h,bb,False)
            minus,bm=model.midpoint_evaluate(q.ravel()-eps*d,x,v,a,h,bb,False)
            need(plus is not None and minus is not None,str((bp,bm)))
            fd=(plus[0][p.free]-minus[0][p.free])/(2*eps)
            exact=hf@d[p.free]
            err=mx(fd-exact)/max(mx(exact),1e-12)
            need(err<1e-6,"complete nonsymmetric tangent finite difference")
            errors.append(err)
        row["tests"].append(dict(state=label,relative_tangent_errors=errors,
            tangent_skew_max_N_m=mx((hf-hf.T).data),independent_work=direct_control(x,v,q,h,res)))
    q,v,r=model.step(p.X.copy(),np.zeros_like(p.X),a,a,h)
    need(same_bytes(q,p.X) and same_bytes(v,np.zeros_like(v)),"zero state bytes")
    for k in ("stored_change_J","interface_physical_work_J","material_nominal_work_J","NH_endpoint_remainder_J","holder_actuator_work_J","residual_work_J","closure_J"):
        need(r[k]==0,"zero work "+k)
    row["zero_control"]=dict(q_sha256=arrsha(q),v_sha256=arrsha(v),stationarity_N=r["stationarity_N"],
       evaluations=r["evaluations"],iterations=r["iterations"], all_work_zero=True)
    results.append(row)
out=dict(scope="TEST-ONLY one 240Hz static step and independent nonstationary work/full-tangent controls, no dynamic trajectory",
         source=hashlib.sha256((Path(__file__).parent/"midpoint_holder.py").read_bytes()).hexdigest(),
         trace=EXPECTED, q_release=QSHA,v_release=VSHA,results=results,acceptance="HOLD trajectory and exact boundary controls")
print(json.dumps(out,indent=2,allow_nan=False))
