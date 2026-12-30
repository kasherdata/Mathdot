import json, math
from pathlib import Path
from PIL import Image
p=Path(__file__).resolve().parent
d=json.loads((p/"data.json").read_text())
rows=json.loads((p/"mesh-results.json").read_text())
def linear(x): return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
out=[]
for transform in ("raw","srgb_to_linear"):
    prev={}
    for r in rows:
        im=Image.open(p/Path(r["file"]).name).convert("RGB")
        w,h=im.size
        assert w==h and w in (20,160)
        rate=w//20
        pix=[]
        for y in range(20):
            for x in range(20):
                c=[0.,0.,0.]
                for j in range(rate):
                    for i in range(rate):
                        q=im.getpixel((x*rate+i,y*rate+j))
                        for k in range(3):
                            v=q[k]/255
                            c[k]+=(linear(v) if transform=="srgb_to_linear" else v)/(rate*rate)
                pix.append(c)
        f=int(r["scene"])*4+int(r["pose"])
        truth=[x["ref"][2:5] for x in d["expected"][f*400:(f+1)*400]]
        e=sum((a-b)**2 for pp,tt in zip(pix,truth) for a,b in zip(pp,tt))/1200
        bg=[i for i,x in enumerate(d["expected"][f*400:(f+1)*400]) if x["ref"][0]<1e-8]
        bgerr=sum((pix[i][j]-truth[i][j])**2 for i in bg for j in range(3))/max(1,len(bg)*3)
        key=(r["mode"],r["scene"])
        m=None
        if int(r["pose"]) and key in prev:
            a,b=prev[key]
            m=math.sqrt(sum(((x-y)-(z-w))**2 for pp,qq,tt,ss in zip(pix,a,truth,b) for x,y,z,w in zip(pp,qq,tt,ss))/1200)
        prev[key]=(pix,truth)
        out.append({"transform":transform,"mode":r["mode"],"scene":r["scene"],"pose":r["pose"],"rgb_rms":math.sqrt(e),"background_rms":math.sqrt(bgerr),"motion_rms":m})
(p/"mesh-metrics.json").write_text(json.dumps(out,indent=2))
print(json.dumps(out))
