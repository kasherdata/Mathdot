"""Generate exact prior Mathdot synthetic alpha and integrated fractional scalar mask inputs.
Only source files from review/joint-cutout-mip-coverage pinned commit 9521ea83.
No proprietary assets. Output portable little-endian RLE + SHA256.
"""
import sys,json,hashlib,base64,struct,types
from pathlib import Path
import numpy as np
PIN={"experiment.py":"83d945b0b833d1ee8c306a127523f933da4d05a1","rh.py":"cd2fa1849243a34198748d9486841c9b2b79a97c","fractional_base.py":"2969570ce37474276b427db834795c40078fbbbb"}
def load_prior(files):
 for name,sha in PIN.items():
  raw=files[name]
  assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==sha
  m=types.ModuleType(name[:-3]);sys.modules[m.__name__]=m;exec(compile(raw,name,"exec"),m.__dict__)
 return [sys.modules[n] for n in ["experiment","rh","fractional_base"]]
def pack(raw):
 raw=bytes(raw);out=bytearray();i=0
 while i<len(raw):
  j=i+1
  while j<len(raw) and j-i<65535 and raw[j]==raw[i]:j+=1
  out+=struct.pack("<HB",j-i,raw[i]);i=j
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"rle_le_u16count_u8value":base64.b64encode(out).decode(),"rle_bytes":len(out)}
def make(files,kind,th=.5):
 exp,rh,frac=load_prior(files);a=exp.source(kind);coverage=exp.quant(frac.base_coverage(a,th,kind!="irregular",32))
 chain=rh.rh_chain(coverage)
 half=b"".join(np.ascontiguousarray(v,dtype="<f2").tobytes() for v in chain)
 return {"source_commit":"9521ea83c38a1cd91e2733a3b0874419a879bae1","kind":kind,"threshold":th,"width":256,"height":256,"alpha":pack(a.tobytes()),"coverage":pack(coverage.tobytes()),"coverage_mean":float(coverage.mean()/255),"rh_model_bytes":len(half),"rh_model_sha256":hashlib.sha256(half).hexdigest(),"rh_mip_sha256":[hashlib.sha256(np.ascontiguousarray(v,dtype="<f2").tobytes()).hexdigest() for v in chain]}
if __name__=="__main__":
 prior=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);files={p:(prior/p).read_bytes() for p in PIN}
 for kind,th in [("wire",.5),("wire_shift",.5),("twigs",.5),("leaf",.5),("leaf",.3)]:
  data=make(files,kind,th);name=kind+("_03" if th==.3 else "");(out/(name+".json")).write_text(json.dumps(data,separators=(",",":")));print(name,data["alpha"]["sha256"],data["coverage"]["sha256"])
