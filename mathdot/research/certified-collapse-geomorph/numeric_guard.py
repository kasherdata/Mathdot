import numpy as np,json
from fractions import Fraction
from guard import read,clean,intpos,sub,cross,dot
def run(k,t):
 P,A,F,C,T,maps,e=read(k,t);wave=np.load(f'{k}.{t}.waves.npz')['maps'];cur=F.copy();I=intpos(P);den=max(float(x).as_integer_ratio()[1]for x in P.ravel());out=[]
 for z,m in enumerate(wave):
  q=P[m];used=np.unique(cur);tri=cur[(m[cur]!=cur).any(1)]
  # One moved vertex per actual source triangle: exact local area is affine over a wave.
  sigma=Fraction(0);persistent_fail=0;collapse_fail=0;affected=0;max_eps=0
  for f in tri:
   moved=np.where(m[f]!=f)[0];assert len(moved)==1
   w=int(moved[0]);j=int(f[w]);target=int(m[j]);p=[I[int(i)]for i in f];r=[I[int(m[i])]for i in f]
   G=cross(sub(p[1],p[0]),sub(p[2],p[0]));g0=dot(G,G);g2=dot(G,cross(sub(r[1],r[0]),sub(r[2],r[0])));assert g0>0
   edge=sub(p[(w+1)%3],p[(w+2)%3]);L=cross(edge,G)
   # Per-axis integer-scaled rounding bound for endpoint-directed separate-rounded FP32 lerp:
   # relative u=2^-24, uniform |delta| <= u(max(|p|,|q|)+4|q-p|)+4*minsubnormal,
   # +4 integer units safely covers subnormal terms for any coordinate denominator <=2^149.
   eps=[(max(abs(x),abs(y))+4*abs(y-x)+(1<<24)-1)//(1<<24)+4 for x,y in zip(I[j],I[target])]
   E=sum(abs(a)*b for a,b in zip(L,eps));max_eps=max(max_eps,max(eps));affected+=1
   gone=r[0]==r[1]or r[0]==r[2]or r[1]==r[2]
   if gone:
    assert g2==0
    if g0<=2*E:collapse_fail+=1
    else:sigma=max(sigma,Fraction(2*E,g0))
   else:
    if min(g0,g2)<=2*E:persistent_fail+=1
  s=float(sigma);move=float(np.linalg.norm(q[used]-P[used],axis=1).max());attr=float(np.linalg.norm(A[m[used]]-A[used],axis=1).max())
  # Inflate for rounding of scalar snap boundary and rounded-position jump.
  sf=min(1.,float(np.nextafter(np.float32(s),np.float32(np.inf)))) if s else 0.
  # If 1-s rounds upward, choose representable lower cutoff.
  cutoff=float(np.nextafter(np.float32(1)-np.float32(sf),np.float32(0)));sf=1-cutoff
  # Actual F32 endpoint-directed model near cutoff and exact integer sign test of all affected triangles.
  a=np.float32(cutoff);R=P+(q-P)*a if a<=.5 else q+(P-q)*(np.float32(1)-a)
  XX=intpos(np.concatenate([P,R],0));n=len(P);negative=0
  for t0 in tri:
   u,v,w=map(int,t0);g=cross(sub(XX[v],XX[u]),sub(XX[w],XX[u]));h=cross(sub(XX[n+v],XX[n+u]),sub(XX[n+w],XX[n+u]));negative+=dot(g,h)<=0
  # Model projected movement of any matched point: f/z_min sqrt(1+(r/z_min)^2) world bound.
  # For actual cameras eye distance>=1.52 and source norm<.8, use z_min=.72, r=.8; actual AABB check separately.
  world=sf*move+np.sqrt(3)*max_eps/den;screen=270/.72*np.sqrt(1+(.8/.72)**2)*world
  out.append(dict(wave=z,affected=affected,persist_numeric_refuse=persistent_fail,collapse_numeric_refuse=collapse_fail,sigma=float(sigma),cutoff=cutoff,snap_world_m=world,ideal_remaining_m=sf*move,rounding_world_m=float(np.sqrt(3)*max_eps/den),snap_screen_bound_px=float(screen),snap_attr_vector=sf*attr,cutoff_nonpositive=negative))
  cur=clean(P,m[cur])
 assert np.array_equal(cur,T)
 print(json.dumps(dict(kind=k,tier=t,source_radius=float(np.linalg.norm(P,axis=1).max()),rows=out)),flush=True)
if __name__=='__main__':
 for k in ['carved','torus','lobes','seam']:
  for t in ['h2','h3']:run(k,t)

