"""Independent calculated topology and state precision controls, no GPU use."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
for k in ("fixture","seed","firststep","output"):p.add_argument("--"+k,type=Path,required=True)
a=p.parse_args()
def read(p,h):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h;return b
f=json.loads(read(a.fixture,"df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"))
X,x,v0=np.frombuffer(read(a.seed,"40b7224e236afc47de4464afef59d996d6114b9604c4466bc8eb99bc57446c80"),dtype="<f8").reshape(3,405,3)
q,v,m=np.frombuffer(read(a.firststep,"2903124d80b42fff79e31dcf983139ff4b466c0ed77b76d05fbd5d8daad61873"),dtype="<f8").reshape(3,405,3)
T=np.array(f["tets"],int);faces=np.array(f["boundary"],int);cap=np.array(f["cap"],int)
free=np.ones((405,3),bool);free[cap,2]=False;ix=np.full((405,3),-1);ix[free]=np.arange(free.sum())
rows=[set([i]) for i in range(free.sum())]
for t in T:
 ids=ix[t].ravel();ids=ids[ids>=0]
 for i in ids:rows[i].update(ids)
forward=[];reverse=[]
for i,s in enumerate(rows):forward.append(max([forward[j]+1 for j in s if j<i],default=0))
reverse=[0]*len(rows)
for i in range(len(rows)-1,-1,-1):reverse[i]=max([reverse[j]+1 for j in rows[i] if j>i],default=0)
levels=lambda z:np.bincount(z).tolist()
assert sum(map(len,rows))==38954 and max(forward)+1==max(reverse)+1==122
R=.065;rho=1000.;mu=700.;lam=35000.-2*mu/3;h=1/60;tau=.012;eta=mu*.012
def residual(X,x,v0,q,v,m):
 D=np.transpose(X[T[:,1:]]-X[T[:,0,None]],(0,2,1));V=np.linalg.det(D)/6;inv=np.linalg.inv(D);grad=np.concatenate((-inv.sum(axis=1)[:,None,:],inv),axis=1);mass=np.zeros(405);np.add.at(mass,T.ravel(),np.repeat(V*rho/4,4))
 B=np.zeros((405,405));is_cap=np.zeros(405,bool);is_cap[cap]=True
 for t in faces[np.all(is_cap[faces],axis=1)]:
  area=.5*np.linalg.norm(np.cross(X[t[1]]-X[t[0]],X[t[2]]-X[t[0]]))
  B[np.ix_(t,t)]+=mu*.2/R*area/12*(np.eye(3)+1)
 def F(y):return np.transpose(y[T[:,1:]]-y[T[:,0,None]],(0,2,1))@inv
 def dev(y):return y-np.trace(y,axis1=1,axis2=2)[:,None,None]*np.eye(3)/3
 F0,F1,Fm=map(F,(x,q,m));J=np.linalg.det(Fm);assert np.all(J>.05)
 P=mu*Fm+(lam*np.log(J)-mu)[:,None,None]*np.linalg.inv(Fm).transpose(0,2,1)+eta/h*Fm@(dev(F1.transpose(0,2,1)@F1)-dev(F0.transpose(0,2,1)@F0))
 e=np.einsum("tia,tna,t->tni",P,grad,V);r=mass[:,None]/h*(v-v0);np.add.at(r,T.ravel(),e.reshape(-1,3))
 r[:,:2]+=B@(m-X)[:,:2]+tau/h*(B@(q-x)[:,:2])
 return float(np.abs(r[free]).max())
round32=lambda t:t.astype(np.float32).astype(np.float64)
all32=list(map(round32,(X,x,v0,q,v,m)));XX,xx,vv0,qq,vv,mm=all32
data={"scope":"calculated actual archived first-step state precision, no GPU arithmetic","structural_CSR_entries":sum(map(len,rows)),"dofs":len(rows),"forward_levels":levels(forward),"reverse_levels":levels(reverse),"exact_residual_N":residual(X,x,v0,q,v,m),"all_state_round32_residual_N":residual(*all32),"output_round32_residual_N":residual(X,x,v0,qq,vv,mm),"round32_rederive_v_mid_f64_residual_N":residual(XX,xx,vv0,qq,2*(qq-xx)/h-vv0,xx+.5*(qq-xx)),"q_round32_max_m":float(np.abs(q-qq).max()),"velocity_identity_error_m_s":float(np.abs(vv-(2*(qq-xx)/h-vv0)).max()),"strict_residual_bound_N":2.9575e-6}
a.output.write_text(json.dumps(data,indent=2)+"\n")
print({k:v for k,v in data.items() if not k.endswith("_levels")})
