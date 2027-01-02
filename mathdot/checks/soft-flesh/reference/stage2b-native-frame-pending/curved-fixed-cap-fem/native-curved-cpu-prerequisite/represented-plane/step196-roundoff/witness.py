import json, numpy as np, mpmath as mp, hashlib
from pathlib import Path
base=Path("soft0700");mesh=base/"fixture-4.json"
raw=base/"measured.npz"
assert hashlib.sha256(raw.read_bytes()).hexdigest()=="37480df49beed3bd87b4287634f42d41b74b393ff89f6454c5ca435dbe37ad3c"
j=json.loads(mesh.read_text());X=np.asarray(j["v"],float);tet=np.asarray(j["tets"],int)
def arr(name,log):
 p=next(s for s in log.splitlines() if s.startswith(name+","))
 return np.asarray([float(x) for x in p.split(",")[1:]],float).reshape(405,3)
log=(base/"diagnostic.log").read_text();u=arr("RAW_U",log);z=arr("RAW_Z",log);g=arr("RAW_G",log)
with np.load(raw,allow_pickle=False) as r:x=r["positions"][-1];v=r["velocities"][-1]
dt=1/60;mu=700.;lam=35000.-2*mu/3.;visc=mu*.012/dt;rho=1000.
def det(a):
 return a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])+a[2]*(a[3]*a[7]-a[4]*a[6])
def mul(a,b):
 c=[0.]*9
 for i in range(3):
  for j in range(3):
   for k in range(3):c[3*i+j]+=a[3*i+k]*b[3*k+j]
 return c
def tr(a):return [a[3*j+i] for i in range(3) for j in range(3)]
def dev(a):
 t=(a[0]+a[4]+a[8])/3.;a=a.copy();a[0]-=t;a[4]-=t;a[8]-=t;return a
def F64(ids,G,q):
 out=[0.]*9
 for a in range(4):
  for i in range(3):
   for k in range(3):out[3*i+k]+=float(q[ids[a],i])*G[a][k]
 return out
mp.mp.dps=70
M=mp.mpf
def Fmp(ids,G,q):
 return [sum(M(float(q[ids[a],i]))*M(G[a][k]) for a in range(4)) for i in range(3) for k in range(3)]
def energy(F,cp):
 J=det(F);l=mp.log(J)
 C=dev(mul(tr(F),F));dc=[C[k]-M(cp[k]) for k in range(9)]
 return M(.5*mu)*(sum(c*c for c in F)-3)-M(mu)*l+M(.5*lam)*l*l+M(.25*visc)*sum(c*c for c in dc)
mass=[0.]*405;EU=mp.mpf(0);EZ=mp.mpf(0);maxGerr=0.
for ids in tet:
 D=[float(X[ids[b+1],a]-X[ids[0],a]) for a in range(3) for b in range(3)]
 d=det(D);iv=1./d;vol=d/6.
 a=D
 inv=[(a[4]*a[8]-a[5]*a[7])*iv,(a[2]*a[7]-a[1]*a[8])*iv,(a[1]*a[5]-a[2]*a[4])*iv,(a[5]*a[6]-a[3]*a[8])*iv,(a[0]*a[8]-a[2]*a[6])*iv,(a[2]*a[3]-a[0]*a[5])*iv,(a[3]*a[7]-a[4]*a[6])*iv,(a[1]*a[6]-a[0]*a[7])*iv,(a[0]*a[4]-a[1]*a[3])*iv]
 G=[[0.]*3]+[inv[3*k:3*k+3] for k in range(3)]
 for a in range(1,4):
  for k in range(3):G[0][k]-=G[a][k]
 for i in ids:mass[i]+=rho*vol/4.
 Fp=F64(ids,G,x);cp=dev(mul(tr(Fp),Fp))
 EU+=M(vol)*energy(Fmp(ids,G,u),cp);EZ+=M(vol)*energy(Fmp(ids,G,z),cp)
for i in range(405):
 for k in range(3):
  pred=float(x[i,k])+dt*float(v[i,k]);m=mass[i]/(dt*dt)
  EU+=M(.5)*M(m)*(M(float(u[i,k]))-M(pred))**2;EZ+=M(.5)*M(m)*(M(float(z[i,k]))-M(pred))**2
diff=EZ-EU;gd=sum(M(float(g[i,k]))*(M(float(z[i,k]))-M(float(u[i,k]))) for i in range(405) for k in range(3))
print("U exact-real energy",mp.nstr(EU,60));print("Z exact-real energy",mp.nstr(EZ,60));print("Delta",mp.nstr(diff,60));print("gd exact represented",mp.nstr(gd,60));print("Armijo gap",mp.nstr(diff-M(1e-4)*gd,60));print("changed coords",np.count_nonzero(u!=z),"maxdelta",np.max(abs(z-u)))
