import sys,json,numpy as np
from shapes import *
name=sys.argv[1]; H=heights(); out={}
def dpv(P): # best slices along axis 0 for a grid of 3D points: smallest worst chord error
 n=P.shape[0];C=np.zeros((n,n))
 for a in range(n-1):
  for b in range(a+1,n):
   k=(np.arange(b-a+1)/(b-a))[:,None,None];C[a,b]=np.sqrt((((P[a:b+1]-(P[a]*(1-k)+P[b]*k)))**2).sum(-1).max())
 D=np.full((n,n),np.inf);pv=np.full((n,n),-1);D[0,0]=0
 for k in range(1,n):
  for b in range(k,n):
   a=np.arange(k-1,b);v=np.maximum(D[k-1,a],C[a,b]);u=np.argmin(v);D[k,b]=v[u];pv[k,b]=a[u]
 r={}
 for k in range(1,n):
  j=n-1;s=[j]
  for l in range(k,0,-1): j=pv[l,j];s.append(int(j))
  r[k]=(np.array(s[::-1]),D[k,n-1])
 return r
B=[128,512,2048]
if name in H:
 n,h=H[name]; sys.path.insert(0,'dot64' if n==64 else 'dot128')
 from probe import *; from pack import best_knots,cert_packed
 write(f'm/{name}.dense.bin',*hf_mesh(h,n)); nref=normal(grad_src(h).reshape(-1,2));g,q=profiles(h)
 out['additive_residual_mm']=1e3*float(np.abs(g[:,None]+q[None]-h).max())
 for b in B:
  kx,ky=best_knots(h,b);Z=(g[kx].astype(np.float16).astype(np.float32)[:,None]+q[ky].astype(np.float16).astype(np.float32)[None]).astype(float)
  e,a=cert_packed(h,kx,ky,Z,nref);t=2*(len(kx)-1)*(len(ky)-1)
  out[b]=dict(tris=t,knots=[len(kx),len(ky)],bound_mm=e*1e3,angle=a,ok=bool(e*1024<=.5 and a<=3)); write(f'm/{name}.dot{b}.bin',*hf_mesh(h,n,kx,ky,Z))
elif name=='jali_screen': write(f'm/{name}.dense.bin',*jali()); out['refused']='holes'
else:
 P=column(name=='column_round_ended_flutes');write(f'm/{name}.dense.bin',*chart_mesh(P));du=dpv(P);dv=dpv(P.transpose(1,0,2))
 for b in B:
  e,nu,nv=min((du[i][1]+dv[j][1],i,j) for i in du for j in dv if 2*i*j<=b)
  out[b]=dict(tris=2*nu*nv,knots=[nu+1,nv+1],bound_mm=e*1e3);write(f'm/{name}.dot{b}.bin',*chart_mesh(P,du[nu][0],dv[nv][0]))
json.dump(out,open(f'o/{name}.dot.json','w'));print(name,json.dumps(out)[:600])
