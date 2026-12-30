import numpy as np,subprocess,json
from study import *
def align(A,prior):
 # Cyclic relabel sampled ring without changing its geometry, choose minimal max angular jump,
 # then squared angular jump. Angle unwrap closest to prior independently.
 options=[]
 for i in range(len(A)):
  z=np.roll(A,-i);z=np.unwrap(z);z+=2*PI*round(np.mean(prior-z)/(2*PI));d=z-prior
  options.append((np.max(abs(d)),np.sum(d*d),z))
 return min(options,key=lambda a:a[:2])[2]
def new_angles(q,s,m,eye,B,mode):
 t,span,orth,ok,p,val=ring_support(q,s,eye,B);a,b,c,D,e,f=p
 if not ok.all():return np.broadcast_to(np.arange(m)*2*PI/m,(len(s),m)),False
 if mode=='linear':t=np.arctan2(c-a*f/D,b-a*e/D);span=np.full_like(t,PI)
 if mode=='ortho_registered':t=orth;span=np.full_like(t,PI)
 front=(D+e*np.cos(t+span*.5)+f*np.sin(t+span*.5))<(D+e*np.cos(t+span+(.5*(2*PI-span)))+f*np.sin(t+span+(.5*(2*PI-span))))
 out=[np.arange(m)*2*PI/m]
 for j in range(1,len(s)-1):
  first=m//2 if mode!='front' else (m-2 if front[j] else 2)
  second=m-first
  A=t[j]+np.r_[span[j]*np.arange(first)/first,span[j]+(2*PI-span[j])*np.arange(second)/second]
  out.append(align(A,out[-1]))
 out.append(align(np.arange(m)*2*PI/m,out[-1]));out=np.array(out)
 # Preserve unwrapped same cyclic order. Don't hide large twists; use all-strand fallback.
 return (out,True) if np.max(abs(np.diff(out,axis=0)))<PI/2 else (np.broadcast_to(np.arange(m)*2*PI/m,(len(s),m)),False)
def gen(q,s,m,eye,B,mode):
 import study
 old=study.ring_angles
 study.ring_angles=lambda *args:new_angles(q,s,m,eye,B,mode)
 try:return mesh(q,s,m,eye,B,'support')
 finally:study.ring_angles=old
def read(path):
 with open(path)as f:
  eye=f.readline();B=f.readline();models=[]
  while (line:=f.readline()):
   lab,nv,nt=line.split();nv=int(nv);nt=int(nt)
   xx=np.array([list(map(float,f.readline().split()))for i in range(nv)]);F=np.array([list(map(int,f.readline().split()))for i in range(nt)])
   models.append((lab,(xx[:,:3],xx[:,3:],F)))
 return eye,B,models
def run():
 for k in ['smooth','curl','cross']:
  for ci in range(3):
   for fr,t in enumerate(np.linspace(0,1,5)):
    eye,B=camera(ci,t);Q=[make(k,j,t)for j in range(5)]
    a,b,models=read(f'{k}.{ci}.{fr}.txt')
    models=[(l,z)for l,z in models if l in ['ref','uniform6','support6','native6','ribbon']]
    for m,n in [(4,32),(6,24),(8,16)]:
     S=[adapt(q,n,eye,B)for q in Q]
     for name in ['support_registered','linear','ortho_registered','front']:
      M=[gen(q,s,m,eye,B,name) for q,s in zip(Q,S)];P=join(M);models.append((name+str(m),P))
      print(json.dumps(dict(kind='counts',k=k,view=ci,frame=fr,m=m,method=name,eligible=sum(x[3]for x in M),tris=len(P[2]),verts=len(P[0]))),flush=True)
      if fr==2 and ci==0:
       for j,(q,s,a1) in enumerate(zip(Q,S,M)): print(json.dumps(dict(kind='cert',k=k,view=ci,frame=fr,m=m,method=name,lock=j,**cert(q,s,a1[-1],eye,B))),flush=True)
    with open(f'{k}.{ci}.{fr}.registered.txt','w')as f:
     f.write(a+b)
     for lab,(P,N,F)in models:f.write(f'{lab} {len(P)} {len(F)}\n');np.savetxt(f,np.concatenate([P,N],1),fmt='%.10g');np.savetxt(f,F,fmt='%d')
if __name__=='__main__':run()
