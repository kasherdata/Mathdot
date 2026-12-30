"""Follow-up only: contrast correction contribution bound, not full history quality bound."""
import numpy as np,json
from experiment import scene,simulate,eval_metrics,excess
def run():
 out={}
 for seed in [37,93]:
  C,I,V,R,Cov,Rev,flat=scene("noise",seed);b,_=simulate(C,I,V,R,Cov,Rev,flat,"direct")
  q={}
  for budget in [None,.005,.01,.02]:
   a,s=simulate(C,I,V,R,Cov,Rev,flat,"direct_temporal",coverage_budget=budget,noise_bound=.055)
   q[str(budget)]={"metric":eval_metrics(R,a,Cov),"stats":s,"excess_vs_direct":excess(R,a,b)}
  out[str(seed)]=q
 return out
if __name__=="__main__":print(json.dumps(run(),indent=2))
