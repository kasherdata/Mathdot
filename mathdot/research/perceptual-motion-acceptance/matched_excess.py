"""Independent matched-location regional excess bound (no refitting original gates).
For d_i = candidate squared RGB error - baseline squared RGB error, any >=k-sample region
has MSE regression <= mean of k largest d_i. Positive part provides a simple nonnegative cap.
Apply independently to each frame and to screen temporal error. Not a perceptual theorem.
"""
import json,numpy as np
from audit import render,variants,tone
def excess(a,b,k):
 A=np.mean(a.astype(np.float64)**2,axis=-1);B=np.mean(b.astype(np.float64)**2,axis=-1)
 d=(A-B).ravel();k=min(k,len(d));return float(np.sqrt(max(0.,np.partition(d,len(d)-k)[-k:].mean())))
def envelope(ref,test,base):
 C=tone(test)-tone(ref);B=tone(base)-tone(ref)
 D=C[1:]-C[:-1];E=B[1:]-B[:-1]
 return {name:{str(k):max(excess(c,b,k) for c,b in zip(C1,B1)) for k in [1,4,16,64,256]} for name,(C1,B1) in {"spatial":(C,B),"temporal":(D,E)}.items()}
def execute():
 rows={}
 for family,seed in [("portrait",411),("dense",811),("dark",1337),("ordinary",2718)]:
  R,M,G,dx,exp=render(family,seed);V=variants(R,M,G,seed,dx,exp)
  rows[family]={k:envelope(R,v,V["baseline"]) for k,v in V.items()}
 R,M,G,dx,exp=render("dense",811);V=variants(R,M,G,811,dx,exp)
 sparse=[]
 for width in [1,2,4]:
  for delta in [.02,.08,.2,.5]:
   for mode in ["static","flicker"]:
    test=V["positive"].copy();amp=np.ones(R.shape[0]) if mode=="static" else (1-2*(np.arange(R.shape[0])%2))
    test[:,8:8+width,8:8+width,:]+=amp[:,None,None,None]*delta*np.array([1,.15,.1])[None,None,None,:]
    test=np.maximum(test,0)
    sparse.append({"width":width,"delta":delta,"mode":mode,"envelope":envelope(R,test,V["baseline"])})
 # Analytic bound test random subsets at several cardinalities, no claim proof needs samples.
 rng=np.random.default_rng(3851);viol=0;checks=0
 for _ in range(100):
  a=rng.normal(size=(128,3));b=rng.normal(size=(128,3));d=np.mean(a*a-b*b,axis=1)
  for k in [1,4,16,64]:
   M=np.partition(d,128-k)[-k:].mean()
   for i in range(20):
    sub=rng.choice(128,rng.integers(k,129),replace=False);viol+=int(d[sub].mean()>M+1e-12);checks+=1
 return {"original":rows,"sparse":sparse,"random_bound_checks":checks,"violations":viol}
if __name__=="__main__":print(json.dumps(execute(),indent=2))
