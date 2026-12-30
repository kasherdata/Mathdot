"""Independent adversarial stress, not re-fitting audit.py thresholds.
A worst-subset RMS envelope is exact for ANY region of at least k samples, regardless of labels:
sqrt(mean of k largest squared pixel errors). Lack of anatomical information never proves quality.
"""
import json,numpy as np
from audit import render,variants,audit,gate,tone,rms
def topk(e,k):
 s=np.mean(e.astype(np.float64)**2,axis=-1).ravel()
 k=min(k,len(s));return float(np.sqrt(np.partition(s,len(s)-k)[-k:].mean()))
def frame_envelope(e,k):
 return max(topk(v,k) for v in e)
def envelope(ref,test):
 e=tone(test)-tone(ref)
 t=e[1:]-e[:-1]
 return {"spatial":{str(k):frame_envelope(e,k) for k in [1,4,16,64,256]},"temporal":{str(k):frame_envelope(t,k) for k in [1,4,16,64,256]}}
def execute():
 R,M,G,dx,exp=render("dense",811);V=variants(R,M,G,811,dx,exp)
 base=audit(R,V["baseline"],M,dx);B=envelope(R,V["baseline"])
 positive=audit(R,V["positive"],M,dx);P=envelope(R,V["positive"])
 rows=[];n=R.shape[0]
 for width in [1,2,4]:
  for delta in [.02,.08,.2,.5]:
   for mode in ["static","flicker"]:
    # Fixed upper-left background, no character or glint masks.
    test=V["positive"].copy();amp=np.ones(n) if mode=="static" else (1-2*(np.arange(n)%2))
    test[:,8:8+width,8:8+width,:]+=amp[:,None,None,None]*delta*np.array([1,.15,.1])[None,None,None,:]
    test=np.maximum(test,0)
    q=audit(R,test,M,dx);E=envelope(R,test)
    rows.append({"width":width,"delta":delta,"mode":mode,"rms_rel":q["linear_rms"]/base["linear_rms"],"gate":gate(q,base),"envelope_ratio":{a:{k:v/max(B[a][k],1e-12) for k,v in E[a].items()} for a in E}})
 # Missing-mask refusal; malformed shape isn't automatically meaningful.
 missing=dict(M);missing["glint"]=np.zeros_like(M["glint"])
 u=audit(R,V["positive"],missing,dx)
 return {"baseline_envelope":B,"positive_envelope":P,"challenge":rows,"missing_mask_gate":gate(u,base)}
if __name__=="__main__":print(json.dumps(execute(),indent=2))
