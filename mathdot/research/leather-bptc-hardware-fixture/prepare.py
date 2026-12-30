"""Prepare disposable BPTC GPU fixture from pinned predecessor, not a new fit.
Run in the predecessor's research directory after its documented CC0 fetch and BC7 codec build.
"""
import sys, json, hashlib, base64
from pathlib import Path
import numpy as np
import desktop as D
P=Path(sys.argv[1]); P.mkdir(parents=True,exist_ok=True)
OLD=Path(__file__).resolve().parent
# Prior actual payloads, never silently replace selected bits.
files=[("fabric_leather_01-stage1-packed-BC7-pair_BC7.json","8446d2eb7b60a54a513a8becb739b75647b49ad1"),("fabric_leather_01-stage2-bptc-packed-BC7-pair_BC7.json","a7895701387e2b49352c27d2ec52968970a28e45")]
def gitblob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def get(name,sha):
 b=(Path(D.HERE)/"results"/name).read_bytes();assert gitblob(b)==sha,(name,gitblob(b));return json.loads(b)
def unpack(q):
 b=base64.b64decode(q["base64"],validate=True);assert len(b)==q["bytes"] and hashlib.sha256(b).hexdigest()==q["sha256"];return b
def emit(name,levels,n,fmt):
 data=b"".join(levels);sz=n;block=8 if fmt.startswith("BC1") else 16
 assert len(levels)==n.bit_length()
 for b in levels:
  assert len(b)==(sz*sz*8 if fmt=="R16G16B16A16_SFLOAT" else ((sz+3)//4)**2*block),(name,sz,len(b));sz=max(1,sz//2)
 (P/(name+".bin")).write_bytes(data)
 return dict(file=name+".bin",width=n,mips=len(levels),format=fmt,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
def chain(src,mode):
 return [D.native_base(q,mode) for q in D.R.chain(src)]
assert D.BC7_AVAILABLE, "Build pinned predecessor BC7 encoder first; hardware fallback uses ordinary BC textures."
A=D.R.public("fabric_leather_01")
summary=get("fabric_leather_01-stage1-summary-summary.json","e743e3147f8b8ff88c37880d03fe65285259430e")
m=summary["models"]["BC7"]
manifest={"source":"b491c9af538a862a414a8f55c20d92012b96d674","tile":None,"scale":m["scale"],"center":m["center"],"coefficient":np.array(m["matrix"]).T.tolist(),"crops":[]}
# Strong normal-only stochastic detail control from the same prior fit, no retraining on heldouts.
D_train=[D.M.residual(A[y:y+128,x:x+128]) for x,y in [(0,0),(512,0),(0,512),(512,512)]]
F,_=D.B.spectral_field(D_train,32,count=128)
normal=D.tile_desktop(F,"normalBC5",True)
nref=summary["models"]["normalBC5"]
assert normal["scale"].tolist()==nref["scale"] and normal["center"].tolist()==nref["center"]
manifest["normal_tile"]=emit("normal_tile",[a[0] for a in normal["raws"]],32,"BC5_UNORM_BLOCK")
manifest["normal_scale"]=nref["scale"];manifest["normal_center"]=nref["center"]
# Native detail-normal mix control: actual tangent normal encoding, ordinary repeat without stochastic overlap.
slope=F[:,:,5:7].copy();slope[:,:,1]*=-1
xy=.5+.5*slope/np.sqrt(1+np.sum(slope*slope,axis=2,keepdims=True))
nativebits=[]
while True:
 _,_,bits=D.pillow_block(np.concatenate((xy,xy[:,:,1:2]),axis=2),"BC5");nativebits.append(bits)
 if len(xy)==1:break
 xy=D.B.mip(xy)
manifest["native_detail"]=emit("native_detail",nativebits,32,"BC5_UNORM_BLOCK")
for stage, (name,sha) in enumerate(files):
 pack=get(name,sha)
 tilebits=[unpack(x[0]) for x in pack["tile"]]
 tile=emit("tile",tilebits,32,"BC7_UNORM_BLOCK")
 if manifest["tile"] is not None: assert tile==manifest["tile"]
 manifest["tile"]=tile
 coords=[(256,256),(768,768)] if stage==0 else [(256,768),(768,256)]
 for i,(x,y) in enumerate(coords):
  src=A[y:y+128,x:x+128];bc=chain(src,"BC7-pair");old=pack["base"][i]
  assert len(old)==6
  for got,want in zip(bc[2:],old): assert list(got[2])==[unpack(q) for q in want],"regenerated base identity mismatch"
  key=f"s{stage}c{i}";modes={}
  for label,sl in [("full",0),("half",1),("low",2)]:
   modes[label]=[emit(key+"_"+label+str(j),[v[2][j] for v in bc[sl:]],128>>sl,f) for j,f in enumerate(["BC7_SRGB_BLOCK","BC7_UNORM_BLOCK"])]
  # Actual original uncompressed authored maps, mip chain in linear half (reference, not budget competitor).
  raw=D.R.chain(src)
  modes["reference"]=[emit(key+"_reference"+str(j),[np.ascontiguousarray(v[:,:,[0,1,2,7] if j==0 else [3,4,5,6]],dtype="<f2").tobytes() for v in raw],128,"R16G16B16A16_SFLOAT") for j in range(2)]
  # Full ordinary desktop BC1/BC5 fallback, independently encoded by same predecessor.
  plain=chain(src,"BC-planes")
  modes["fallback"]=[emit(key+"_fallback"+str(j),[v[2][j] for v in plain],128,f) for j,f in enumerate(["BC1_RGB_SRGB_BLOCK","BC5_UNORM_BLOCK","BC1_RGB_UNORM_BLOCK"])]
  manifest["crops"].append(dict(key=key,xy=[x,y],seed=631+i,modes=modes))
(P/"manifest.json").write_text(json.dumps(manifest,indent=2))
print("Prepared verified archived BC7 payload + full/half/BC fallback, no refit",len(manifest["crops"]))
