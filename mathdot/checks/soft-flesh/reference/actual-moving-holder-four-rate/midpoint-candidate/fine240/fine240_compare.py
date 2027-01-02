"""Independent pinned same-state 120→240 rate comparison; no reference truth claim."""
import numpy as np,json,hashlib
from pathlib import Path
c=Path(__file__).resolve().parent;D=c.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
Apath=c/"rate120/midpoint.npz";Bpath=c/"rate240/midpoint.npz"
assert sha(Apath)=="cff00ee69ccfd2a440e0eb60d5e6732053b98a171081a3ab2d82766d420eda18"
assert sha(Bpath)=="dcbf21bfef804ace6d3349a50323a28f6a829a5af885a466f263792895fd9499"
assert sha(D/"fixture-4.json")=="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
A=np.load(Apath,allow_pickle=False);B=np.load(Bpath,allow_pickle=False)
m=json.load(open(D/"fixture-4.json"));X=np.array(m["v"]);t=np.array(m["tets"])
mass=np.zeros(len(X));Dm=(X[t[:,1:]]-X[t[:,0,None]]).transpose(0,2,1)
np.add.at(mass,t.ravel(),np.repeat(np.linalg.det(Dm)/6*1000/4,4));mass/=mass.sum()
a=np.arange(121)*12;b=np.arange(121)*24
assert np.array_equal(A["times"][a],B["times"][b])
dq=A["positions"][a]-B["positions"][b];dv=A["velocities"][a]-B["velocities"][b]
def met(x):
    n=np.linalg.norm(x,axis=-1)
    return dict(max=float(n.max()),rms=float(np.sqrt(np.mean(n*n))))
r=dict(scope="120 relative 240 at121 common10Hz samples, not true error bound",sources=[sha(Apath),sha(Bpath)],q_all_m=met(dq),q_boundary_m=met(dq[:,np.unique(m["boundary"])]),q_cap_m=met(dq[:,np.array(m["cap"])]),q_com_m=met(np.einsum("i,tij->tj",mass,dq)),v_all_m_s=met(dv),v_com_m_s=met(np.einsum("i,tij->tj",mass,dv)),predicted_all_q_max_m=0.00001495)
print(json.dumps(r,indent=2))
