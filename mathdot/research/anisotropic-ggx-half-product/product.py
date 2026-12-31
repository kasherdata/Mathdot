from test import *
# Source-shaped represented half V/H/F dot controls; no area-light A term, no direct compensation/light multipliers.
def dot_half(u,v):
 return H(np.sum(H(u*v),axis=-1,dtype=H))
def G_half(ax,ay,V,L,NV,NL):
 def le(v):return H(np.sqrt(H(np.sum(H(v*v),axis=-1,dtype=H))))
 a=H(NL*le(np.stack([H(ax*V[:,0]),H(ay*V[:,1]),NV],axis=-1)))
 b=H(NV*le(np.stack([H(ax*L[:,0]),H(ay*L[:,1]),NL],axis=-1)))
 return np.minimum(H(H(.5)/H(a+b)),H(CAP))
def G_full(r,a,V,L,NV,NL,typ):
 alpha=typ(r)**2;aspect=np.sqrt(typ(1)-typ(a)*typ(.9));ax=alpha/aspect;ay=alpha*aspect
 def le(v):return np.sqrt((ax*typ(v[:,0]))**2+(ay*typ(v[:,1]))**2)
 v=np.sqrt(le(V)**2+typ(NV)**2);l=np.sqrt(le(L)**2+typ(NL)**2)
 return typ(.5)/(typ(NL)*v+typ(NV)*l)
def full_D(r,a,h):
 r,a,h=F(r),F(a),F(h);alpha=r*r;aspect=np.sqrt(F(1)-a*F(.9));ax=alpha/aspect;ay=alpha*aspect
 s=(h[:,0]/ax)**2+(h[:,1]/ay)**2+h[:,2]**2
 inv=F(1)/s
 return (inv*inv)/(F(np.pi)*ax*ay)
rng=np.random.default_rng(8232);n=120000
r=H(10**rng.uniform(-4,0,n));a=H(rng.uniform(-1,1,n));theta=np.arctan(D(r)**2*10**rng.uniform(-1,1,n));ph=rng.uniform(0,2*np.pi,n)
N=np.stack([np.sin(theta)*np.cos(ph),np.sin(theta)*np.sin(ph),np.cos(theta)],axis=1)
T=np.stack([np.cos(theta)*np.cos(ph),np.cos(theta)*np.sin(ph),-np.sin(theta)],axis=1)
B=np.cross(N,T);phi=rng.uniform(0,2*np.pi,n);t=T*np.cos(phi)[:,None]+B*np.sin(phi)[:,None]
angle=rng.uniform(0,1.45,n);V=H(N*np.cos(angle)[:,None]+t*np.sin(angle)[:,None]);L=H(N*np.cos(angle)[:,None]-t*np.sin(angle)[:,None])
# Force physically realizable symmetric half directions normal at some controls, not arbitrary inconsistent H.
# Actual half normalize V+L may have implementation precision choices; represented H here rounds input sum and F32 normalization.
h=F(H(V+L));h=H(h/np.linalg.norm(h,axis=1)[:,None])
valid=(V[:,2]>0)&(L[:,2]>0)&(h[:,2]>0)&(np.linalg.norm(F(h),axis=1)>0)
r,a,V,L,h=r[valid],a[valid],V[valid],L[valid],h[valid]
NL=L[:,2];NV=np.maximum(V[:,2],H(.0001))
cosLH=np.clip(dot_half(L,h),H(0),H(1));f0=np.where(np.arange(len(r))%2,H(.04),H(.8))
m=H(H(1)-cosLH);m2=H(m*m);Fres=H(f0+H(H(H(1)-f0)*H(H(m2*m2)*m)))
gg=G_half(*params_half(r,a),V,L,NV,NL);G=G_full(r,a,V,L,NV,NL,F)
ref=reference(r,a,h[:,0],h[:,1],h[:,2],False)*D(NL)*D(Fres)*G_full(r,a,V,L,NV,NL,D)
src=H(H(H(NL*H(source_half(r,a,h[:,0],h[:,1],h[:,2])))*Fres)*gg).astype(D)
cap=H(H(H(NL*H(promoted_ratio(r,a,h[:,0],h[:,1],h[:,2])))*Fres)*gg).astype(D)
d=full_D(r,a,h)
prod_d=F(F(F(d*F(NL))*F(Fres))*F(gg));prod_dg=F(F(F(d*F(NL))*F(Fres))*G)
ok=np.isfinite(ref)&(ref<=CAP)&(ref>=0)
wanted=H(np.minimum(ref,CAP)).astype(D)
for label,p in [('source',src),('D_cap',cap),('D32_product',H(prod_d).astype(D)),('D32_G32_product',H(prod_dg).astype(D))]:
 print(label,'valid_target',np.sum(ok),'unrepresentable_target',np.sum(~ok),'source_or_candidate_invalid_on_valid',np.sum(~np.isfinite(p[ok])))
 for lo,hi in [(0,.01),(.01,.05),(.05,.125),(.125,1.0001)]:
  msk=ok&(r>=lo)&(r<hi);describe(label,p,wanted,msk)
 if label=='D32_G32_product':
  # On actual final range overflow: refuse, not silently add new radiance saturation semantics.
  print('final representability refused',np.sum(~np.isfinite(prod_dg)|(prod_dg>CAP)))
# Deterministic H=N, V=L=N, Fresnel .04 representative
for rr in [.005,.01,.02,.03,.05,.1]:
 v=H(rr);h=H([[0,0,1]]);d=full_D(H([v]),H([.95]),h)[0]
 ref=d*float(H(.04))*.25
 print('aligned dielectric',rr,'D32',d,'physical product',ref,'capped D product',min(d,CAP)*float(H(.04))*.25)
# Include actual later multipliers in represented finite positive scalar channels.
# Existing accumulated light values fixed random typical, test final cast only, no general scene sum.
d=full_D(r,a,h)
energy=H(rng.uniform(1,1.8,len(r)))
light=H(10**rng.uniform(-2,1,len(r)))
atten=H(10**rng.uniform(-4,0,len(r)))
coat=H(rng.uniform(.15,1,len(r)));amount=H(rng.uniform(.1,1,len(r)));acc=H(rng.uniform(0,10,len(r)))
# Each product explicitly rounded to match separate half operations, source parentheses.
brdf=H(H(H(H(energy*NL)*H(source_half(r,a,h[:,0],h[:,1],h[:,2])))*Fres)*gg)
src_fin=H(acc+H(H(H(H(brdf*light)*atten)*coat)*amount)).astype(D)
rr=reference(r,a,h[:,0],h[:,1],h[:,2],False)*D(energy)*D(NL)*D(Fres)*G_full(r,a,V,L,NV,NL,D)*D(light)*D(atten)*D(coat)*D(amount)+D(acc)
candidate=F(F(F(F(F(F(F(F(d*F(energy))*F(NL))*F(Fres))*G)*F(light))*F(atten))*F(coat))*F(amount))+F(acc)
ok=np.isfinite(rr)&(rr<=CAP)&(rr>=0)
want=H(np.minimum(rr,CAP)).astype(D)
out=np.where(r<H(.125),H(candidate).astype(D),src_fin)
print('full-light scalar channel valid represented',np.sum(ok),'unrepresentable',np.sum(~ok),'source invalid',np.sum(~np.isfinite(src_fin[ok])),'promoted gate invalid',np.sum(~np.isfinite(out[ok])),'candidate invalid',np.sum(~np.isfinite(H(candidate)[ok])))
for lo,hi in [(0,.01),(.01,.05),(.05,.125),(.125,1.0001)]:
  msk=ok&(r>=lo)&(r<hi);describe('full_source',src_fin,want,msk);describe('full_promoted_gate',out,want,msk)
