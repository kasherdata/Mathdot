"""Score actual readbacks; exact pointwise metrics are diagnostic only for stochastic candidate.
No post-hoc gate retuning. Save linear RGB distributions and consistent tone-mapped comparison PNG.
"""
import sys,json
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(sys.argv[1]); N=256
def read(path):
 q=np.fromfile(path,dtype="<f2").astype(np.float64)
 assert q.size==N*N*4 and np.isfinite(q).all(),path
 return q.reshape(N,N,4)
def metric(a,b):
 d=a-b
 # Quantiles per RGB channel vs same raw authored map; 1st..99th.
 Q=np.linspace(.01,.99,99)
 return {"rms":float(np.sqrt(np.mean(d*d))),"quantile_mae":float(np.mean(abs(np.quantile(a,Q,axis=(0,1))-np.quantile(b,Q,axis=(0,1))))),"mean_delta":float(np.mean(d)),"p99_abs":float(np.quantile(abs(d),.99))}
def luminance(q):return q@np.array([.2126,.7152,.0722])
def normal(q):
 xy=2*q[:,:,:2]-1;z=np.sqrt(np.maximum(0,1-(xy*xy).sum(2)));n=np.dstack((xy,z));return n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-12)
def display(q):
 q=np.maximum(q,0);q=q/(1+q);q=np.where(q<=.0031308,12.92*q,1.055*q**(1/2.4)-.055);return (np.clip(q,0,1)*255+.5).astype(np.uint8)
M=["reference","full","half","low","native05","native10","normal","candidate","fallback"]
groups={}
for path in P.glob("*-reference-light.rgba16f"):
 key=path.name[:-len("-reference-light.rgba16f")];ref=read(path)[:,:,:3];Nref=read(P/(key+"-reference-normal.rgba16f"));Rref=read(P/(key+"-reference-color.rgba16f"))
 result={};tiles=[]
 for mode in M:
  p=P/(key+"-"+mode+"-light.rgba16f")
  if not p.exists():continue
  light=read(p)[:,:,:3];n=read(P/(key+"-"+mode+"-normal.rgba16f"));c=read(P/(key+"-"+mode+"-color.rgba16f"))
  angle=np.rad2deg(np.arccos(np.clip((normal(n)*normal(Nref)).sum(2),-1,1)))
  result[mode]={"lighting":metric(light,ref),"albedo":metric(c[:,:,:3],Rref[:,:,:3]),"normal_deg_p99":float(np.quantile(angle,.99)),"roughness_rms":float(np.sqrt(np.mean((n[:,:,2]-Nref[:,:,2])**2))),"ao_rms":float(np.sqrt(np.mean((c[:,:,3]-Rref[:,:,3])**2)))}
  tiles.append(display(light))
 groups[key]=result
 Image.fromarray(np.concatenate(tiles,axis=1)).save(P/(key+"-comparison.png"))
# motion: compare difference between adjacent pan captures. Not equivalent to temporal frame pacing.
motion=[]
pan_keys={}
for key in groups:
 prefix,pan=key.rsplit("-p",1);pan_keys[(prefix,float(pan))]=key
for (prefix,pan),key in pan_keys.items():
 if pan!=0:continue
 next_key=next((v for (a,b),v in pan_keys.items() if a==prefix and abs(b-.00390625)<1e-7),None)
 if next_key is None:continue
 d={}
 for mode in groups[key]:
  if mode not in groups[next_key]:continue
  a=luminance(read(P/(key+"-"+mode+"-light.rgba16f"))[:,:,:3]);b=luminance(read(P/(next_key+"-"+mode+"-light.rgba16f"))[:,:,:3]);d[mode]=float(np.sqrt(np.mean((b-a)**2)))
 if d.get("reference",0)>0:
  motion.append({"key":key,"rms_delta":d,"ratio":{k:v/d["reference"] for k,v in d.items()}})
(P/"readback_metrics.json").write_text(json.dumps({"groups":groups,"motion":motion,"panel_order":M},indent=2))
print("Scored",len(groups),"groups; compare image panels in mode order (missing modes omitted), no native timing inferred.")
