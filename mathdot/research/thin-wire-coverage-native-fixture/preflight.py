"""Pure-memory scorer self-test; synthetic records only, explicitly NOT native readback."""
import numpy as np,json
import score
class File:
 def __init__(self,name,text=None):self.name=name;self.text=text
 def read_text(self):return self.text
class Root:
 def __init__(self,meta):self.meta=meta
 def glob(self,p):return [File(k,json.dumps(v)) for k,v in self.meta.items()]
 def __truediv__(self,name):return File(name)
def records(n):
 v=np.zeros((64,64,n,8),np.float32);v[...,4]=1;v[...,5]=np.arange(n);v[...,6]=n;v[...,7]=1
 return v
def swatch(n,mode):
 v=records(n)
 for j,c in enumerate(score.VALS):
  x=10+j%3*22;y=10+j//3*22
  for yy in range(y-5,y+6):
   for xx in range(x-5,x+6):
    choose=score.expected(xx,yy,c,n,mode,137)
    v[yy,xx,choose,:4]=1;v[yy,xx,choose,4]=.2
 return v
def overlap(n,mode):
 v=records(n)
 for y in range(8,56):
  for x in range(8,56):
   a=score.expected(x,y,.5,n,mode,137);b=score.expected(x,y,.5,n,mode,977)
   v[y,x,b&~a,1]=1;v[y,x,b&~a,3]=1;v[y,x,b&~a,4]=.6
   v[y,x,a,0]=1;v[y,x,a,3]=1;v[y,x,a,4]=.2
 return v
def run():
 data={};meta={}
 def add(name,n,mode,test,rev,v,corrupt_resolve=False):
  data[name+".samples.f32"]=v.ravel()
  r=v[...,:4].mean(2).astype(np.float16)
  if corrupt_resolve:r[0,0,0]=1
  data[name+".resolved.rgba16f"]=r.ravel()
  meta[name+".manifest.json"]={"samples":n,"width":64,"height":64,"mode":mode,"test":test,"reverse":str(rev),"files":[name]}
 good=swatch(8,"explicit_dither");add("good",8,"explicit_dither","swatch",0,good)
 bad=good.copy();bad[32,32,0,0]=1-bad[32,32,0,0];bad[32,32,0,4]=.2 if bad[32,32,0,0] else 1
 add("bad",8,"explicit_dither","swatch",0,bad,True)
 for mode in ["explicit_dither","explicit_same_phase"]:
  v=overlap(8,mode)
  add(mode+"-rev0-f00",8,mode,"overlap_constant",0,v)
  add(mode+"-rev1-f00",8,mode,"overlap_constant",1,v.copy())
 old=score.np.fromfile
 try:
  score.np.fromfile=lambda p,dtype:data[p.name].astype(dtype,copy=False)
  r=score.rd_frames(Root(meta))
 finally:score.np.fromfile=old
 c=r["captures"];g=c["good.manifest.json"]["frames"][0];bad=c["bad.manifest.json"]["frames"][0]
 assert sum(x["mask_mismatch"] for x in g["swatches"])==0
 assert sum(x["color_mismatch"] for x in g["swatches"])==0
 assert g["resolve_half_tolerance_pass"]
 assert sum(x["mask_mismatch"] for x in bad["swatches"])==1
 assert sum(x["color_mismatch"] for x in bad["swatches"])==1
 assert not bad["resolve_half_tolerance_pass"]
 for k in ["explicit_dither","explicit_same_phase"]:
  q=c[k+"-rev0-f00.manifest.json"]["frames"][0]
  assert q["expected_mask_mismatch"]==0 and q["depth_color_inconsistency"]==0
 assert all(sum(x["word_mismatches"])==0 for x in r["order_comparison"])
 return {"synthetic_count_checks":9*121*8,"corrupted_mask_detected":True,"corrupted_resolve_detected":True,"order_pair_count":len(r["order_comparison"]),"overlap_inner_union":{k:c[k+"-rev0-f00.manifest.json"]["frames"][0]["inner_union"] for k in ["explicit_dither","explicit_same_phase"]}}
if __name__=="__main__":print(json.dumps(run(),indent=2))
