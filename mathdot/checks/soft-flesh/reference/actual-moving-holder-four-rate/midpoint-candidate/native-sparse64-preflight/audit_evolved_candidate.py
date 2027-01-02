"""Independent candidate trajectory audit, never solver input.
Uses unchanged linked first-step independent numerical/geometry functions.
"""
import argparse,hashlib,importlib.util,json,pathlib,subprocess,numpy as np
P=pathlib.Path
p=argparse.ArgumentParser()
for k in ("old-audit","geometry-js","seed","fixture","reference","dense","candidate","sibling","out"):p.add_argument("--"+k,type=P,required=True)
a=p.parse_args()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(a.old_audit)=="886f664099cab726a1444047137c7fcc08713817da3f02c893a00602498871f4"
spec=importlib.util.spec_from_file_location("oracle",a.old_audit);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert digest(a.reference)=="994fe6e660b4a67f9b332ad185ceb7b9c00d1a31b66231182aa6c6d171d41178" and digest(a.dense)=="4cb08d3fb31ca9d8983a2a08f724105581bbc27c1b0877da987af46f8605950e"
seed=m.read(a.seed/"neutral-input-f64le.bin",m.SHA_SEED);X,x,v0=m.packet(seed,3)
fixture=json.loads(m.read(a.fixture,m.SHA_FIX));m.read(a.geometry_js,m.SHA_NODE)
assert m.same(X,np.asarray(fixture["v"],dtype="<f8"))
bb=np.frombuffer(m.read(a.seed/"holder-bounds-f64le.bin",m.SHA_BOUNDS),dtype="<f8")
ref=m.packet(a.reference.read_bytes(),360).reshape(120,3,405,3)
dense=m.packet(a.dense.read_bytes(),360).reshape(120,3,405,3)
raw=a.candidate.read_bytes();assert len(raw)==3499200 and raw==a.sibling.read_bytes()
rows=m.packet(raw,360).reshape(120,3,405,3)
cp=np.asarray(fixture["cap"],int);non=np.setdiff1d(np.arange(405),cp);holder=(float(np.float32(-1.08*m.R)),0.,.25,.25)
stats=[];frames=[dict(label="seed",positions=x.tolist())];m.bounds(X,x,cp,non,bb,holder)
for i,(q,v,z) in enumerate(rows,1):
 errs=[[m.mx(u-w) for u,w in zip((q,v,z),cmp[i-1],strict=True)] for cmp in (ref,dense)]
 limits=[1e-6,.00012,.5e-6] if i==1 else [1e-5,.0005,1e-5]
 assert all(all(e<=t for e,t in zip(em,limits,strict=True)) for em in errs),("trajectory",i,errs)
 assert m.same(z,x+.5*(q-x)) and m.mx(v-(2*(q-x)/m.H-v0))<=1e-12
 assert np.all(v[cp,2]==0) and np.all(v0[cp,2]==0)
 for t in (q,z):m.bounds(X,t,cp,non,bb,holder)
 gs,w=m.geometry_and_work(X,x,v0,q,v,z,fixture)
 assert w["linear"]["relative"]<=1e-8,(i,w["linear"])
 stats.append(dict(step=i,reference_errors=errs[0],dense_errors=errs[1],work=w,geometry=gs[1:]))
 frames.extend((dict(label=f"endpoint-{i}",positions=q.tolist()),dict(label=f"midpoint-{i}",positions=z.tolist())))
 x,v0=q,v
assert not a.out.exists();a.out.mkdir()
fp=a.out/"positions-for-exact-geometry.json";fp.write_text(json.dumps(frames,separators=(",",":"),allow_nan=False)+"\n")
g=json.loads(subprocess.run(["node",str(a.geometry_js),str(a.fixture),str(fp),m.SHA_FIX,digest(fp)],capture_output=True,check=True,text=True).stdout)
assert len(g["frames"])==241 and g["controls"]=={"controls":14,"all_pass":True} and all(f["tets"]==1536 and f["boundary_faces"]==512 and f["exact_positive_tets"] and f["exact_volume_closed"] and f["embedded_boundary"] and f["global_pl_injective_by_Lipman_Theorem1"] for f in g["frames"])
r=dict(scope="independent actual evolved standalone GMRES candidate; not linked production",result="PASS",packet_sha256=hashlib.sha256(raw).hexdigest(),max_ref_errors=[max(s["reference_errors"][i] for s in stats) for i in range(3)],max_dense_errors=[max(s["dense_errors"][i] for s in stats) for i in range(3)],max_linear_relative=max(s["work"]["linear"]["relative"] for s in stats),max_residual_N=max(s["work"]["residual_N"] for s in stats),max_work_closure_J=max(abs(s["work"]["closure_J"]) for s in stats),steps=stats,exact_geometry=g)
(a.out/"audit.json").write_text(json.dumps(r,indent=2,allow_nan=False)+"\n");print({k:v for k,v in r.items() if k not in ("steps","exact_geometry")})
