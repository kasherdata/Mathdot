"""Encode the fixed 32x32 validated Vulkan table as a linear RGB16 PNG."""
import csv, math, struct,zlib,hashlib
from pathlib import Path
W=H=32
def chunk(tag,data):return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
def main():
 rows=list(csv.DictReader(open("ggx-vulkan.csv",newline="",encoding="utf-8")))
 if len(rows)!=W*H:raise ValueError("wrong LUT shape")
 pix=[];clipped=0;max_error=0.0
 for i,r in enumerate(rows):
  if (int(r["x"]),int(r["y"]))!=(i%W,i//W):raise ValueError("unordered table")
  v=[float(r[k]) for k in ("A","B")]
  if any(not math.isfinite(x) or x<0 or x>1.001 for x in v):raise ValueError("bad finite-sample result")
  q=[round(min(1,x)*65535) for x in v];clipped+=sum(x>1 for x in v);max_error=max(max_error,*[abs(x-y/65535) for x,y in zip(v,q)])
  pix.append(struct.pack(">HHH",*q,0))
 raw=b"".join(b"\0"+b"".join(pix[y*W:(y+1)*W]) for y in range(H))
 png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",W,H,16,2,0,0,0))+chunk(b"gAMA",struct.pack(">I",100000))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b"")
 Path("ggx-vulkan-linear16.png").write_bytes(png)
 print("PNG bytes",len(png),"clipped",clipped,"max_quant_error",max_error,"sha256",hashlib.sha256(png).hexdigest())
if __name__=="__main__":main()
