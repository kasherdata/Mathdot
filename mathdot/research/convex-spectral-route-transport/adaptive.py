from routes import *

def adaptive(N,b,x,f,U,W,s,ns,minspan):
 cache={};out={};shared=0;guardwork=0;endpointwork=0;unfold_calls=0
 def tr(i):
  nonlocal endpointwork
  if i not in cache:
   cache[i]=trace(N,b,x,f,U,W,s,ns[i]);endpointwork+=len(N)*len(cache[i][0])
  return cache[i]
 def rec(lo,hi):
  nonlocal shared,guardwork,unfold_calls
  if hi-lo+1<minspan:
   for j in range(lo,hi+1):out[j]=tr(j)
   return
  r0,r1=tr(lo),tr(hi)
  records,reason=prepare(N,b,x,f,U,W,s,np.array([ns[lo],ns[hi]]),r0,r1)
  if records is not None:
   guardwork+=2*len(N)*len(records);unfold_calls+=1
   for j in range(lo,hi+1):
    if j in cache:out[j]=cache[j];continue
    L,p,d,e=evaluate(records,r0[1],N,x,U,W,s,ns[j]);out[j]=(r0[0],r0[1],L,p,d,e,True);shared+=1
   return
  # identical path but conservative numeric refusal could consume guard work (none in ordinary fixture);
  # include upper bound visits for any failed candidate check.
  if r0[0]==r1[0] and r0[1]==r1[1]:guardwork+=2*len(N)*len(r0[0])
  mid=(lo+hi)//2
  rec(lo,mid);rec(mid,hi)
 rec(0,len(ns)-1)
 return out,endpointwork,guardwork,shared,unfold_calls
def run():
 results=[]
 for name,sh in SHAPES.items():
  N,b,*_=sh
  for mn,mat in MATS.items():
   ns=mat(np.linspace(.4,.7,31));n0=na=ng=nb=bg=share=shareb=bad=0
   for i in range(90):
    x,f,U,W,s=entry(sh);base=[trace(N,b,x,f,U,W,s,n) for n in ns];n0+=len(N)*sum(len(r[0]) for r in base)
    o,w,g,k,uc=adaptive(N,b,x,f,U,W,s,ns,4);na+=w;ng+=g;share+=k
    whole,why=prepare(N,b,x,f,U,W,s,np.array([ns[0],ns[-1]]),base[0],base[-1])
    if whole is None:nb+=len(N)*sum(len(r[0]) for r in base)
    else:nb+=2*len(N)*len(whole);bg+=2*len(N)*len(whole);shareb+=len(ns)-2
    for j,r in o.items():
     z=base[j]
     if r[:2]!=z[:2] or abs(r[2]-z[2])>1e-8:bad+=1
     if (r[4] is None)!=(z[4] is None) or (r[4] is not None and np.linalg.norm(r[4]-z[4])>1e-8):bad+=1
   print(name,mn,'baseline',n0,'adaptive traversal ratio',na/n0,'incl 2 endpoint guard checks',(na+ng)/n0,'whole band incl guard',(nb+bg)/n0,'shared wavelengths',share,'whole',shareb,'bad',bad)
   results.append([n0,na,ng,nb,bg,share,shareb,bad])
 print('TOTAL',np.sum(results,0))
if __name__=='__main__':run()
