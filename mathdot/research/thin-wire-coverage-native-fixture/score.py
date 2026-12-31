"""Score actual hardware readbacks, never manufacture native results.
Run on PC capture folder(s); CPU mode provides deterministic explicit mask expectations only.
"""
import json,sys,re,gzip,base64,hashlib,argparse
from pathlib import Path
import numpy as np
from PIL import Image
VALS=[0.,.01,.0625,.125,.136,.25,.5,.75,1.]
def hash32(h):
 h=(h^(h>>16))*0x7feb352d&0xffffffff
 h=(h^(h>>15))*0x846ca68b&0xffffffff
 return h^(h>>16)
def bayer(x,y):
 q=x&7;r=y&7;a=0
 for i in range(3):a+=((((q>>i)^(r>>i))&1)*2+((r>>i)&1))*4**(2-i)
 return (a+.5)/64
def expected(x,y,c,n,mode,seed):
 z=np.float32(c)*np.float32(n)
 k=int(np.floor(z+.5)) if mode=="explicit_nearest" else int(np.floor(z)+(bayer(x,y)<z-np.floor(z)))
 h=hash32(((x*0x9e3779b1)^(y*0x85ebca77)^(0 if mode=="explicit_same_phase" else seed))&0xffffffff)
 off=h&(n-1);step=1 if h&8==0 else 3
 return np.array([((j-off)*pow(step,-1,n)%n)<k for j in range(n)],bool)
def cpu():
 out={}
 for n in [4,8]:
  modes={}
  for mode in ["explicit_nearest","explicit_dither","explicit_same_phase"]:
   vals=[];viol=0
   for a in VALS:
    counts=[]
    for y in range(64):
     for x in range(64):
      m=expected(x,y,a,n,mode,137);k=int(m.sum());counts.append(k)
      z=np.float32(a)*np.float32(n)
      allowed=[int(np.floor(z+.5))] if mode=="explicit_nearest" else [int(np.floor(z)),int(np.ceil(z))]
      viol+=int(k not in allowed)
    vals.append({"alpha":a,"mean_fraction":float(np.mean(counts)/n),"counts":np.bincount(counts,minlength=n+1).tolist()})
   union=[];over=[]
   for y in range(64):
    for x in range(64):
     a=expected(x,y,.5,n,mode,137);b=expected(x,y,.5,n,mode,977)
     union.append((a|b).mean());over.append((a&b).mean())
   modes[mode]={"swatches":vals,"mask_count_violations":viol,"half_overlap_union":float(np.mean(union)),"half_mask_intersection":float(np.mean(over))}
  out[str(n)]=modes
 return out
def mask_packet(kind):
 d=json.loads((Path(__file__).parent/"data"/(kind+".json")).read_text())
 v=d["alpha"];raw=gzip.decompress(base64.b64decode(v["gzip_base64"]))
 assert len(raw)==v["bytes"] and hashlib.sha256(raw).hexdigest()==v["sha256"]
 return np.frombuffer(raw,np.uint8).reshape(256,256)/255.,float(d["threshold"])
def bilinear(a,u,v):
 x=u*256-.5;y=v*256-.5;ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);fx=x-ix;fy=y-iy
 return ((a[iy%256,ix%256]*(1-fx)+a[iy%256,(ix+1)%256]*fx)*(1-fy)+(a[(iy+1)%256,ix%256]*(1-fx)+a[(iy+1)%256,(ix+1)%256]*fx)*fy)
def wire_reference(kind,w,h,size,frame):
 a,T=mask_packet(kind);Y,X=np.mgrid[:h,:w];R=np.zeros((h,w),float)
 cx=w/2-(frame*.7549)%1;cy=h/2-(frame*.5698)%1;c=np.cos(.12);s=np.sin(.12)
 for dy in range(8):
  for dx in range(8):
   px=X+(dx+.5)/8-cx;py=Y+(dy+.5)/8-cy;u=(c*px+s*py)/size+.5;v=(-s*px+c*py)/size+.5
   R+=((u>=0)&(u<1)&(v>=0)&(v<1)&(bilinear(a,2*u,2*v)>=T))/64
 return R
def rd_frames(root):
 res={};manifest_files=list(root.glob("*.manifest.json"))
 for path in manifest_files:
  m=json.loads(path.read_text());n,w,h=m["samples"],m["width"],m["height"];mode,test=m["mode"],m["test"]
  rows=[];wire_errors=[]
  for name in m["files"]:
   a=np.fromfile(root/(name+".samples.f32"),"<f4");assert a.size==w*h*n*8;v=a.reshape(h,w,n,8)
   r=np.fromfile(root/(name+".resolved.rgba16f"),"<f2").astype(float).reshape(h,w,4)
   assert np.isfinite(v).all() and np.isfinite(r).all()
   assert np.array_equal(v[...,5],np.broadcast_to(np.arange(n),(h,w,n))) and np.all(v[...,6]==n) and np.all(v[...,7]==1)
   color=v[...,:4];depth=v[...,4];explicit=mode.startswith("explicit_");hard=mode.startswith("hard_")
   err=np.max(abs(color.mean(2)-r))
   rr={"name":name,"resolve_mean_max_abs":float(err),"resolve_half_tolerance_pass":bool(err<=.002),"depth_unique":np.unique(depth).tolist()}
   if test=="swatch":
    sw=[]
    for j,c in enumerate(VALS):
     cx=10+j%3*22;cy=10+j//3*22;sl=(slice(cy-5,cy+6),slice(cx-5,cx+6));a=color[sl];z=depth[sl];selected=a[...,0]>.0001
     # For near-zero alpha, depth identifies selected samples independently of RGB.
     drawn=z<.9 if mode!="hw_no_depth" else selected
     k=drawn.sum(2);item={"alpha":c,"fraction":float(drawn.mean()),"rgb_mean":float(a[...,0].mean()),"selected_red_mean":float(a[...,0][drawn].mean()) if drawn.any() else None,"selected_depth_error":float(np.max(abs(z[drawn]-.2))) if drawn.any() else 0.,"count_histogram":np.bincount(k.ravel(),minlength=n+1).tolist()}
     if explicit:
      expect=np.array([[expected(x,y,c,n,mode,137) for x in range(cx-5,cx+6)] for y in range(cy-5,cy+6)])
      item["mask_mismatch"]=int(np.sum(drawn!=expect))
      item["color_mismatch"]=int(np.sum(abs(a[...,0]-expect.astype(float))>.002))
     sw.append(item)
    rr["swatches"]=sw
   elif test in ["overlap","overlap_constant"]:
    red=color[...,0]>.999;green=color[...,1]>.999;blue=color[...,2]>.999
    if explicit or hard:
     expected_z=np.where(red,.2,np.where(blue,.4,np.where(green,.6,1.)))
     rr["depth_color_inconsistency"]=int(np.sum(abs(depth-expected_z)>1e-5))
     rr["nonbinary_sample_colors"]=int(np.sum(np.any((color[...,:3]>.002)&(color[...,:3]<.998),axis=-1)))
    rr.update(red=float(red.mean()),green=float(green.mean()),blue=float(blue.mean()),union=float((depth<.9).mean()),rgb_mean=color[...,:3].mean((0,1,2)).tolist())
    if test=="overlap_constant" and explicit:
     # Inner 48x48 excludes geometry boundary. Independent K-high sample masks from layer seeds.
     ex_a=np.array([[expected(x,y,.5,n,mode,137) for x in range(8,56)] for y in range(8,56)])
     ex_b=np.array([[expected(x,y,.5,n,mode,977) for x in range(8,56)] for y in range(8,56)])
     rr["expected_mask_mismatch"]=int(np.sum(red[8:56,8:56]!=ex_a)+np.sum(green[8:56,8:56]!=(ex_b&~ex_a)))
     rr["inner_union"]=float((depth[8:56,8:56]<.9).mean())
   else:
    rr.update(color_sum=float(r[...,0].sum()),sample_depth_coverage=float((depth<.9).mean()),selected_depth_error=float(np.max(abs(depth[depth<.9]-.2))) if np.any(depth<.9) else 0.)
    if test in ["wire","shadow_proxy"]:
     size=float(re.search(r"-size([^-]+)-",name).group(1));frame=int(re.search(r"-f(\d+)$",name).group(1))
     truth=wire_reference(m["kind"],w,h,size,frame);cov=(depth<.9).mean(2);e=r[...,0]-truth
     rr.update(reference_area=float(truth.sum()),reference_appearance_ratio=float(r[...,0].sum()/max(truth.sum(),1e-12)),reference_mask_ratio=float(cov.sum()/max(truth.sum(),1e-12)),reference_appearance_rms=float(np.sqrt(np.mean(e*e))),reference_mask_rms=float(np.sqrt(np.mean((cov-truth)**2))))
     wire_errors.append(e)
   rows.append(rr)
  res[path.name]={"manifest":m,"frames":rows,"wire_temporal_residual":float(np.sqrt(np.mean(np.diff(np.array(wire_errors),axis=0)**2))) if len(wire_errors)>1 else None}
 # Exact draw-order parity for explicit/hard pairs when both saved. Hardware blend path not assumed.
 pairs=[]
 for name,a in res.items():
  m=a["manifest"]
  if m["test"] not in ["overlap","overlap_constant"] or m["reverse"]!="0":continue
  key=name.replace("-rev0-","-rev1-")
  if key not in res:continue
  b=res[key]["manifest"];counts=[]
  for f,g in zip(m["files"],b["files"]):
   f0=np.fromfile(root/(f+".samples.f32"),"<f4");f1=np.fromfile(root/(g+".samples.f32"),"<f4")
   counts.append(int(np.count_nonzero(f0!=f1)))
  pairs.append({"a":name,"b":key,"word_mismatches":counts})
 return {"captures":res,"order_comparison":pairs}
PAT=re.compile(r"^(?P<kind>.+?)-(?P<test>single|constant|overlap|shadow|shadow_clear)-s(?P<n>\d+)-(?P<mode>.+?)-size(?P<size>[^-]+)-bc(?P<bc>\d)-rev(?P<rev>\d)-f(?P<frame>\d+)\.png$")
def linear(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def native_frames(root):
 rows={};images={}
 for p in root.glob("*.png"):
  m=PAT.match(p.name)
  if not m:continue
  q=m.groupdict();a=np.asarray(Image.open(p).convert("RGB"),dtype=float)/255
  z=linear(a)
  if q["mode"]=="reference":
   assert z.shape[:2]==(1024,1024),p
   z=z.reshape(128,8,128,8,3).mean((1,3))
  elif z.shape[:2]!=(128,128):raise ValueError(p)
  images[p.name]=(q,z)
  rec={"info":q,"linear_rgb_sum":z.sum((0,1)).tolist()}
  if q["test"]=="constant":
   sw=[]
   for j,c in enumerate(VALS):
    x=28+j%3*36;y=28+j//3*36
    sw.append({"target_alpha":c,"encoded_rgb_mean":a[y-5:y+6,x-5:x+6].mean((0,1)).tolist(),"linear_rgb_mean":z[y-5:y+6,x-5:x+6].mean((0,1)).tolist()})
   rec["swatches"]=sw
  rows[p.name]=rec
 for name,(q,z) in images.items():
  if q["mode"]=="reference":continue
  if q["test"] in ["single","overlap","shadow"]:
   match=next((r for p,(m,r) in images.items() if m["mode"]=="reference" and all(m[k]==q[k] for k in ["kind","test","size","rev","frame"])),None)
   if match is not None:
    rows[name]["reference_linear_rms"]=float(np.sqrt(np.mean((z-match)**2)))
    if q["test"]=="single":rows[name]["reference_area_ratio"]=float(z[...,0].sum()/max(match[...,0].sum(),1e-12))
  if q["test"] in ["shadow","shadow_clear"]:
   # Matched clear receiver capture; not guaranteed exact shadow ground truth.
   clean=next((a for p,(m,a) in images.items() if m["test"]=="shadow_clear" and all(m[k]==q[k] for k in ["kind","mode","n","size","bc","rev"])),None)
   if clean is not None:rows[name]["darkening_relative_clear"]=float(np.maximum(clean-z,0).mean())
  if q["test"]=="overlap" and q["rev"]=="0":
   target=name.replace("-rev0-","-rev1-")
   if target in images:rows[name]["reverse_order_rms"]=float(np.sqrt(np.mean((z-images[target][1])**2)))
 # Matched temporal residual error for sequences where high-resolution reference is available.
 seq={}
 for name,(q,z) in images.items():
  if q["mode"]=="reference" or q["test"]!="single":continue
  match=next((r for p,(m,r) in images.items() if m["mode"]=="reference" and all(m[k]==q[k] for k in ["kind","test","size","rev","frame"])),None)
  if match is None:continue
  key=tuple(q[k] for k in ["kind","test","n","mode","size","bc","rev"])
  seq.setdefault(str(key),[]).append((int(q["frame"]),z-match))
 temporal={k:float(np.sqrt(np.mean(np.diff(np.array([a for _,a in sorted(v,key=lambda q:q[0])]),axis=0)**2))) for k,v in seq.items() if len(v)>1}
 return {"pictures":rows,"temporal_residual":temporal}
def main():
 p=argparse.ArgumentParser();p.add_argument("--cpu",action="store_true");p.add_argument("--rd");p.add_argument("--native");a=p.parse_args()
 q={}
 if a.cpu:q["cpu_model"]=cpu()
 if a.rd:q["rd_actual"]=rd_frames(Path(a.rd))
 if a.native:q["native_actual"]=native_frames(Path(a.native))
 print(json.dumps(q,indent=2,allow_nan=False))
if __name__=="__main__":main()
