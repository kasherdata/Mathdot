"""Numerically integrated original bilinear cutout area per texel footprint.
Four quadrant cells, threshold breakpoints, Gauss-Legendre on each interval.
No native or exact-rounding claim; 16/32-node convergence and byte-quantization controls.
"""
import numpy as np,json
from experiment import source,sample,chains,fit_lut,render_case,quant,N,area8
from rh import rh_chain
def cell(a,b,c,d,T,n):
 # Vertical passing fraction at x, with breakpoints at both endpoint crossings and denominator zero.
 def cut(p,q):
  with np.errstate(divide="ignore",invalid="ignore"):r=(T-p)/(q-p)
  return np.where(np.isfinite(r),np.clip(r,0,1),0)
 with np.errstate(divide="ignore",invalid="ignore"):den=(c-a)/((b-a)-(d-c))
 den=np.where(np.isfinite(den),np.clip(den,0,1),0)
 br=np.sort(np.stack((np.zeros_like(a),np.ones_like(a),cut(a,b),cut(c,d),den)),axis=0)
 nodes,weights=np.polynomial.legendre.leggauss(n);total=np.zeros_like(a,dtype=float)
 for i in range(4):
  lo,hi=br[i],br[i+1]
  for x,w in zip(nodes,weights):
   q=lo+(hi-lo)*(x+1)*.5;top=a+(b-a)*q;bot=c+(d-c)*q
   with np.errstate(divide="ignore",invalid="ignore"):v=(T-top)/(bot-top)
   frac=np.where((top>=T)&(bot>=T),1.,np.where(top>=T,v,np.where(bot>=T,1-v,0.)))
   total+=(hi-lo)*w*.5*frac
 return total
def base_coverage(a,T,repeat,n):
 y,x=np.mgrid[:N,:N];q=[[sample(a,(x+dx/2)/N,(y+dy/2)/N,repeat) for dx in range(3)] for dy in range(3)]
 p=np.zeros((N,N),float)
 for i in range(2):
  for j in range(2):p+=cell(q[i][j],q[i][j+1],q[i+1][j],q[i+1][j+1],T,n)*.25
 return p
def run(kind):
 T=.5;repeat=kind!="irregular";base=source(kind);cs=chains(base,T,repeat);_,lut=fit_lut(base,cs["area"],T,repeat)
 p=base_coverage(base,T,repeat,16);q=base_coverage(base,T,repeat,32);assert np.isfinite(q).all() and q.min()>=-1e-9 and q.max()<=1+1e-9
 cs["coverage"]=rh_chain(quant(q));out=render_case(base,cs,lut,kind,T,33.6,16)
 return {"source_area8":area8(base,T),"gauss16_mean":float(p.mean()),"gauss32_mean":float(q.mean()),"convergence_max":float(np.max(abs(q-p))),"quantized_base_mean":float(quant(q).mean()/255),"rh_render":{k:out[k] for k in ["coverage_float","a2c_coverage","a2c_dither8","a2c_dither8_temporal"]}}
if __name__=="__main__":print(json.dumps({k:run(k) for k in ["wire","twigs","leaf"]},indent=2))
