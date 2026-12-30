import numpy as np,json
import study
from study import shape,cams,edge,D,normals,res,bounds,assemble
# Same perimeter vertex set, triangle count and source samples, choose internal connectivity only.
def variants(C,lv,p,cam,i,j):
 u,v=lv[i,j];du=D//u;dv=D//v;o=edge(lv,p,i,j);groups=[]
 for a in range(u):
  for b in range(v):
   x,y=a*du,b*dv;A=(x,y);B=(x+du,y);C0=(x+du,y+dv);E=(x,y+dv);r=[o[0]//u if b==0 else 1,o[1]//v if a==u-1 else 1,o[2]//u if b==v-1 else 1,o[3]//v if a==0 else 1]
   if max(r)==1:groups.append([[[A,B,C0],[A,C0,E]],[[A,B,E],[B,C0,E]]]);continue
   loop=[]
   for f,g,n in zip([A,B,C0,E],[B,C0,E,A],r):
    for t in range(n):loop.append(((f[0]*(n-t)+g[0]*t)//n,(f[1]*(n-t)+g[1]*t)//n))
   ctr=(x+du//2,y+dv//2);cc=[ctr]
   for dx,dy in [(du//4,0),(-du//4,0),(0,dv//4),(0,-dv//4)]:
    q=(ctr[0]+dx,ctr[1]+dy)
    if x<q[0]<x+du and y<q[1]<y+dv and q not in cc:cc.append(q)
   groups.append([[[q,f,g]for f,g in zip(loop,loop[1:]+loop[:1])]for q in cc])
 T=np.concatenate([t for g in groups for t in g]);uv=T/D;nb,fb=normals(C,uv);P,Q,E=res(C,uv);a,b=bounds(P,Q,E,cam);err=np.minimum(a,b);out=[];start=0
 # First minimize true geometric facet proof (strictly better only if other quality acceptable).
 for g in groups:
  n=len(g[0]);m=len(g);sf=fb[start:start+n*m].reshape(m,n).max(1);sn=nb[start:start+n*m].reshape(m,n).max(1);sp=err[start:start+n*m].reshape(m,n).max(1)
  combined=np.maximum.reduce([sf/20,sn/3,sp]);q=int(np.argmin(combined));out.extend(g[q]);start+=n*m
 assert start==len(T)
 return np.array(out,int)
if __name__=='__main__':
 for k in ['organic','ribbed','blade','crease']:
  C,p,c,_=shape(k)
  for z,cam in enumerate(cams(k)):
   for budget in [16,48]:
    old=np.load(f'{k}.{z}.{budget}.hybrid_normal.npz');lv=old['lv']
    def fn(lv,p,i,j):return variants(C[i,j],lv,p,cam,i,j)
    study.tris=fn;P,N,F,o=assemble(C,p,c,lv,cam)
    assert len(F)==len(old['F'])
    np.savez(f'{k}.{z}.{budget}.hybrid_diagonal.npz',P=P,N=N,F=F,lv=lv)
    print(json.dumps(dict(kind=k,frame=z,budget=budget,method='hybrid_diagonal',**o)),flush=True)

