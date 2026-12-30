import numpy as np,json
from study import *
import registered as reg
from registered import read
def gen(q,s,m,eye,B):
 # reimplement first-order support + visible front emphasis, avoiding exact root solve for vertices.
 t,span,orth,ok,p,val=ring_support(q,s,eye,B);a,b,c,D,e,f=p
 t=np.arctan2(c-a*f/D,b-a*e/D);sp=np.full_like(t,PI)
 front=(D+e*np.cos(t+sp*.5)+f*np.sin(t+sp*.5))<(D+e*np.cos(t+sp*1.5)+f*np.sin(t+sp*1.5))
 out=[np.arange(m)*2*PI/m]
 if not ok.all():return mesh(q,s,m,eye,B,'uniform')
 for j in range(1,len(s)-1):
  first=m-2 if front[j] else 2;second=m-first;A=t[j]+np.r_[PI*np.arange(first)/first,PI+PI*np.arange(second)/second]
  out.append(reg.align(A,out[-1]))
 out.append(reg.align(np.arange(m)*2*PI/m,out[-1]));out=np.array(out)
 if np.max(abs(np.diff(out,axis=0)))>=PI/2:return mesh(q,s,m,eye,B,'uniform')
 import study
 old=study.ring_angles;study.ring_angles=lambda *args:(out,True)
 try:return mesh(q,s,m,eye,B,'support')
 finally:study.ring_angles=old
def run():
 for k in ['smooth','curl','cross']:
  for ci in range(3):
   for fr,t in enumerate(np.linspace(0,1,5)):
    eye,B=camera(ci,t);Q=[make(k,j,t)for j in range(5)]
    a,b,M=read(f'{k}.{ci}.{fr}.registered.txt');M=[(l,z)for l,z in M if l in ['ref','front6','native6','uniform6']]
    M.append(('front_linear6',join([gen(q,adapt(q,24,eye,B),6,eye,B)for q in Q])))
    with open(f'{k}.{ci}.{fr}.linearfront.txt','w')as f:
     f.write(a+b)
     for lab,(P,N,F)in M:f.write(f'{lab} {len(P)} {len(F)}\n');np.savetxt(f,np.concatenate([P,N],1),fmt='%.10g');np.savetxt(f,F,fmt='%d')
if __name__=='__main__':run()
