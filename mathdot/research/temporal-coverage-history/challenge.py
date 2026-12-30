"""Independent negative/sensitivity controls for temporal coverage history.
No thresholds adjusted from primary experiment. Exact geometry/reference reused.
"""
import json,numpy as np
from experiment import scene,simulate,eval_metrics,excess,T,W,H
def run():
 out={}
 for seed in [37,93]:
  C,I,V,R,Cov,Rev,flat=scene("lighting",seed)
  case={}
  for label,revision,flag in [("known_revision",Rev,flat),("unknown_refusal",np.zeros_like(Rev),np.array([False,False,False])),("unsafe_missing_revision",np.zeros_like(Rev),flat)]:
   a,s=simulate(C,I,V,R,Cov,revision,flag,"direct_temporal");b,_=simulate(C,I,V,R,Cov,revision,flag,"direct")
   case[label]={"candidate":eval_metrics(R,a,Cov),"direct":eval_metrics(R,b,Cov),"candidate_stats":s,"post_transition_char_rms":float(np.sqrt(np.mean((a[T//2:T//2+4]-R[T//2:T//2+4])**2))),"excess":excess(R,a,b)}
  out["light"+str(seed)]=case
  C,I,V,R,Cov,Rev,flat=scene("noise",seed)
  for label,cv in [("exact",Cov),("r8_renormalized",np.round(Cov*255)/255)]:
   cv=cv/np.maximum(cv.sum(-1,keepdims=True),1e-12)
   a,s=simulate(C,I,V,R,cv,Rev,flat,"direct_temporal");b,_=simulate(C,I,V,R,cv,Rev,flat,"direct")
   out["noise"+str(seed)+label]={"candidate":eval_metrics(R,a,Cov),"direct":eval_metrics(R,b,Cov),"candidate_stats":s,"cov_max_error":float(np.max(abs(cv-Cov))),"excess":excess(R,a,b)}
  C,I,V,R,Cov,Rev,flat=scene("flat",seed)
  # Persistent sample-correlated shading residual; NOT independent noise and not content-stable quality proof.
  Y,X=np.mgrid[:H,:W]
  C=np.maximum(C+(.055*np.sin(.8*X+.65*Y))[None,:,:,None],1e-5)
  a,s=simulate(C,I,V,R,Cov,Rev,flat,"direct_temporal");b,_=simulate(C,I,V,R,Cov,Rev,flat,"direct")
  out["persistent"+str(seed)]={"candidate":eval_metrics(R,a,Cov),"direct":eval_metrics(R,b,Cov),"candidate_stats":s,"excess":excess(R,a,b)}
 return out
if __name__=="__main__":print(json.dumps(run(),indent=2))
