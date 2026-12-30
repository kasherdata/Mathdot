"""Offline joint adjacent-mip phase/contrast bank, exact period-qualified alpha-only surface.
Static ordinary trilinear sampler at runtime; no new texture payload. Research only.
"""
import numpy as np,json,io,itertools,argparse
from PIL import Image
from experiment import source,chains,area_scale,area8,avg,quant,sample,fit_lut,render_case,grid,N
def period(base):
 ps=[]
 for axis in [0,1]:
  ps.append(next((p for p in [2,4,8,16,32,64,128] if np.array_equal(base,np.roll(base,p,axis=axis))),None))
 return ps
def bank(base,orig,l,th,target,u,v,ref):
 a0=orig[l];m0=sample(a0,u,v)>=th
 def iou(m):return (m&ref).sum()/max(1,(m|ref).sum())
 i0=iou(m0);e0=abs(area8(a0,th)-target);rows=[];seen=set()
 def add(a,dx,dy,g,force=False):
  h=a.tobytes()
  if h in seen:return
  e=abs(area8(a,th)-target);m=sample(a,u,v)>=th;io=iou(m)
  if not force and (e>max(e0+.005,.009) or io<i0-.015):return
  seen.add(h);rows.append(dict(a=a,dx=dx,dy=dy,g=g,area=area8(a,th),iou=float(io),field=sample(a,u,v)))
 add(a0,0,0,1,True)
 if l not in [2,3,4]:return rows
 d=2**(l-2)
 for dx,dy in itertools.product([-d,0,d],repeat=2):
  raw=np.roll(base,(dy,dx),(0,1))
  for j in range(l):raw=avg(raw)
  a=area_scale(raw,th,target)
  for g in [1,2,4,8]:add(quant(th+g*(a.astype(float)/255-th)),dx,dy,g)
 return rows
def optimize(base,orig,th):
 ps=period(base);target=area8(base,th)
 if any(p is None for p in ps) or max(ps)>32 or target>.25:return None,{"eligible":False,"period":ps,"target":target,"reason":"nonperiodic or not narrow authored mask"}
 y,x=np.mgrid[:128,:128];u=(x+.5)*ps[1]/(128*N);v=(y+.5)*ps[0]/(128*N);ref=sample(base,u,v)>=th
 B={l:bank(base,orig,l,th,target,u,v,ref) for l in range(1,6)}
 ts=np.linspace(0,1,9)
 def eval_pair(a,b):
  ea=[];ious=[]
  for t in ts:
   m=(a+(b-a)*t)>=th;ea.append(abs(float(m.mean())-target));ious.append(float((m&ref).sum()/max(1,(m|ref).sum())))
  return np.array(ea),np.array(ious)
 pairs={}
 for l in range(1,5):
  eb,ib=eval_pair(B[l][0]["field"],B[l+1][0]["field"]);vals={}
  for i,a in enumerate(B[l]):
   for j,b in enumerate(B[l+1]):
    e,io=eval_pair(a["field"],b["field"])
    # Source overlap cannot trade arbitrarily for area. Uniform-tail pair must not get worse.
    if np.any(io<ib-.015) or (l==4 and np.any(e>eb+.01)):continue
    vals[i,j]=(float(e.max()),float(e.mean()),float(io.mean()))
  pairs[l]=vals
 best=None;count=0
 for i,j,k in itertools.product(range(len(B[2])),range(len(B[3])),range(len(B[4]))):
  idx=[0,i,j,k,0];q=[pairs[l].get((idx[l-1],idx[l])) for l in range(1,5)]
  if any(v is None for v in q):continue
  count+=1;score=(max(v[0] for v in q[:3]),sum(v[1] for v in q[:3]),-sum(v[2] for v in q[:3]),sum(i>0 for i in idx))
  if best is None or score<best[0]:best=(score,idx)
 assert best is not None
 idx=best[1];out=list(orig)
 for l,i in zip(range(1,6),idx):out[l]=B[l][i]["a"]
 def desc(a):return {k:v for k,v in a.items() if k not in ["a","field"]}
 # Heldout finer periodic phase, different LOD fractions, no reselect.
 y,x=np.mgrid[:256,:256];u=(x+.317)*ps[1]/(256*N);v=(y+.719)*ps[0]/(256*N);ref=sample(base,u,v)>=th;val={}
 for l in range(1,5):
  vset={}
  for name,chain in [("original",orig),("joint",out)]:
   a,b=sample(chain[l],u,v),sample(chain[l+1],u,v);e=[];io=[]
   for t in np.linspace(0,1,33):
    m=a+(b-a)*t>=th;e.append(float(m.mean()-target));io.append(float((m&ref).sum()/max(1,(m|ref).sum())))
   vset[name]={"worst_abs":float(max(map(abs,e))),"min_signed":min(e),"mean_abs":float(np.mean(abs(np.array(e)))),"mean_iou":float(np.mean(io))}
  val[str(l)]=vset
 return out,{"eligible":True,"period":ps,"target":target,"banks":{str(l):len(B[l]) for l in B},"valid_paths":count,"selected":[desc(B[l][i]) for l,i in zip(range(1,6),idx)],"score":best[0],"validation":val}
def bc3(a):
 n=len(a);p=max(n,4);q=np.pad(a,((0,p-n),(0,p-n)),mode="edge");rgba=np.zeros((p,p,4),np.uint8);rgba[:,:,:3]=91;rgba[:,:,3]=q
 f=io.BytesIO();Image.fromarray(rgba).save(f,format="DDS",pixel_format="DXT5");f.seek(0)
 return np.asarray(Image.open(f).convert("RGBA"))[:n,:n,3].copy()
def execute(kind):
 base=source(kind);repeat=kind!="irregular";th=.5;cs=chains(base,th,repeat);target,curve=fit_lut(base,cs["area"],th,repeat);out,detail=optimize(base,cs["area"],th)
 if out is None:return detail
 cs["joint"]=out
 detail["render"]={str(size):render_case(base,cs,curve,kind,th,size,16) for size in [67.2,48,33.6,24,17.6]}
 detail["aniso"]={str(size):render_case(base,cs,curve,kind,th,size,16,4) for size in [67.2,33.6]}
 bc={k:[bc3(a) for a in seq] if k!="coverage" else seq for k,seq in cs.items()}
 _,bc_curve=fit_lut(base,bc["area"],th,repeat)
 detail["bc3"]={"quantized_mip_areas":{k:[area8(a,th) for a in v] for k,v in bc.items()},"render":{str(size):render_case(base,bc,bc_curve,kind,th,size,16) for size in [48,33.6,24]}}
 return detail
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("kind");a=p.parse_args();print(json.dumps(execute(a.kind),indent=2))
