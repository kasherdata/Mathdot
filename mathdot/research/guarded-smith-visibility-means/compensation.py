import numpy as np,json
import sys
# Reuse definitions without rerunning previous witness body.
p=open('witness.py').read()
exec(p[:p.index('M=200000')])
exec(p[p.index('def radical(n):'):p.index('energy={}')] .split('def integrate')[0])
out={}
for rough in [.03,.1,.25,.5,.8,1.]:
 for nv in [.0001,.01,.05,.2,.5,.9,1.]:
  n=262144;a=rough*rough;phi=2*np.pi*np.arange(n)/n;y=radical(n);hz=np.sqrt((1-y)/(1+(a*a-1)*y));hx=np.sqrt(np.maximum(0,1-hz*hz))*np.cos(phi);lh=np.sqrt(1-nv*nv)*hx+nv*hz;nl=2*lh*hz-nv;valid=(lh>0)&(nl>0);nl=nl[valid];lh=lh[valid];hz=hz[valid]
  k=a/2;G1L=nl/(nl*(1-k)+k);G1V=nv/(nv*(1-k)+k);B=float(np.sum(G1L*G1V*lh/(hz*nv))/n)
  V=np.full_like(nl,nv);A=np.full_like(nl,a);d=dens(nl,V,A)
  vals={}
  for f0 in [.04,.5,1.]:
   F=f0+(1-f0)*(1-lh)**5;fac=4*lh/hz*F*nl;mult=1+f0*(1/B-1)
   vals[str(f0)]={j:float(np.sum(fac*.5/x)/n)*mult for j,x in d.items()}
  out[f'{rough}/{nv}']={'B':B,'compensated':vals}
print(json.dumps(out,indent=2))

