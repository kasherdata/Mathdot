"""Existing MathdotCoverageMask.prepare_linear CPU representation parity model.
Exact sums of original scalar bytes, final IEEE binary16 conversion; no native call.
"""
import numpy as np,json
from experiment import source,chains,fit_lut,render_case
def rh_chain(a):
 z=a.astype(np.float64)/255;out=[z.astype(np.float16).astype(np.float64)]
 while len(z)>1:
  z=(z[::2,::2]+z[1::2,::2]+z[::2,1::2]+z[1::2,1::2])*.25
  out.append(z.astype(np.float16).astype(np.float64))
 return out
def run(kind):
 th=.5;repeat=kind!="irregular";base=source(kind);cs=chains(base,th,repeat);_,lut=fit_lut(base,cs["area"],th,repeat)
 rh=rh_chain(cs["coverage"][0]);meta={"bytes":sum(v.size*2 for v in rh),"base_scalar_bytes":cs["coverage"][0].size,"levels":[float(v.mean()) for v in rh]}
 a=render_case(base,cs,lut,kind,th,33.6,16);cs["coverage"]=rh;b=render_case(base,cs,lut,kind,th,33.6,16)
 modes=["coverage_float","a2c_coverage","a2c_dither8","a2c_dither8_temporal"]
 return {"metadata":meta,"R8_coverage":{k:a[k] for k in modes},"RH_exact_byte_average_model":{k:b[k] for k in modes}}
if __name__=="__main__":
 print(json.dumps({k:run(k) for k in ["wire","twigs","grass","leaf"]},indent=2))
