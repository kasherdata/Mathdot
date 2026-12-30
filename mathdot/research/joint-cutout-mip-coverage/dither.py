"""Targeted 4/8-sample coverage-count rounding and adaptive threshold observation."""
import json
from experiment import source,chains,fit_lut,render_case
from adaptive import adaptive
def run(kind,th=.5):
 repeat=kind!="irregular";b=source(kind);cs=chains(b,th,repeat);_,lut=fit_lut(b,cs["area"],th,repeat)
 out={"base":render_case(b,cs,lut,kind,th,33.6,16),"aniso":render_case(b,cs,lut,kind,th,33.6,16,4)}
 if kind in ["wire","wire_shift"]:
  d=adaptive(b,cs["area"],3,th);cv=dict(lut[3]);cv["nodes"]=[t for t,q in d["q"]];cv["q"]=[q for t,q in d["q"]]
  # This is an unqualified diagnostic whenever any continuous segment is unresolved.
  cv["eligible"]=True;lc=list(lut);lc[3]=cv
  out["adaptive_unqualified"]=render_case(b,cs,lc,kind,th,33.6,16)["threshold"]
  out["adaptive_all_segments_certain"]=d["certain_segments"]==d["total_segments"]
 return out
if __name__=="__main__":
 for k,t in [("wire",.5),("wire_shift",.5),("twigs",.5),("grass",.5),("leaf",.5),("irregular",.5)]:
  print(json.dumps({k:run(k,t)}),flush=True)
