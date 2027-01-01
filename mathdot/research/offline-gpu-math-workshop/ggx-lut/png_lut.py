"""Convert fixed validated 64×64 LUT CSV to linear 16-bit RGB PNG (A=R, B=G, blue=0)."""
import csv, math, struct, zlib
from pathlib import Path
W=H=64
def chunk(tag,data):return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
def main():
    rows=list(csv.DictReader(open("ggx-lut.csv",newline="",encoding="utf-8")))
    if len(rows)!=W*H:raise ValueError("wrong table shape")
    pixels=[];clipped=0;max_quant_error=0.0
    for i,r in enumerate(rows):
        if (int(r["x"]),int(r["y"]))!=(i%W,i//W):raise ValueError("unordered table")
        vals=[float(r[k]) for k in ("A","B")]
        if any(not math.isfinite(v) or v<0 or v>1.001 for v in vals):raise ValueError("out-of-range value")
        q=[round(min(1.0,v)*65535) for v in vals]
        clipped+=sum(v>1 for v in vals)
        max_quant_error=max(max_quant_error,*[abs(v-a/65535) for v,a in zip(vals,q)])
        pixels.append(struct.pack(">HHH",*q,0))
    raw=b"".join(b"\x00"+b"".join(pixels[y*W:(y+1)*W]) for y in range(H))
    png=(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",W,H,16,2,0,0,0))+
         chunk(b"gAMA",struct.pack(">I",100000))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b""))
    Path("ggx-lut-linear16.png").write_bytes(png)
    print(f"PNG {W}x{H} RGB16, {len(png)} bytes, max encoding error {max_quant_error:.12g}, clipped channels {clipped}")
if __name__=="__main__":main()
