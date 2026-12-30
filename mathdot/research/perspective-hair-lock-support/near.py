import numpy as np,json
from study import *
from registered import gen
def run():
 # examine actual very close macro locks, not a full hairstyle; crop with valid z.
 for k in ['smooth','curl','cross']:
  for fr,t in enumerate(np.linspace(0,1,5)):
   q=make(k,2,t);center=q(np.array([.45]))[0,0];az=.4+.5*t
   eye=center+np.array([.22*np.cos(az),.22*np.sin(az),.04]);Z=unit(center-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);B=np.stack([X,Y,Z],1)
   s=np.linspace(0,1,193);th,sp,ort,ok,p,val=ring_support(q,s,eye,B);a,b,c,D,e,f=p
   li=np.arctan2(c-a*f/D,b-a*e/D)
   for label,o in [('ortho',ort),('linear',li)]:
    er=np.maximum(val(th)-val(o),val(o+PI)-val(th+sp))*FOCAL
    print(json.dumps(dict(k=k,t=t,mode=label,ring_count=len(s),accepted=int(ok.sum()),errmax=float(er[ok].max()),errp95=float(np.percentile(er[ok],95)),max_width=float(np.max((val(th)-val(th+sp))*FOCAL)))),flush=True)
   ref=mesh(q,np.linspace(0,1,193),64,eye,B,'uniform');R=[('ref',ref[:3])]
   for m,n in [(4,32),(6,24),(8,16)]:
    s=adapt(q,n,eye,B)
    for method in ['uniform','ortho','support']:R.append((method+str(m),mesh(q,s,m,eye,B,method)[:3]))
    for method in ['linear','support_registered','front']:R.append((method+str(m),gen(q,s,m,eye,B,method)[:3]))
   with open(f'{k}.{fr}.near.txt','w')as f:
    f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
    for lab,(P,N,F) in R:f.write(f'{lab} {len(P)} {len(F)}\n');np.savetxt(f,np.concatenate([P,N],1),fmt='%.10g');np.savetxt(f,F,fmt='%d')
if __name__=='__main__':run()
