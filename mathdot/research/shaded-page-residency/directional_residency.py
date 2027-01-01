"""Original CPU test of light-dependent page residency on actual CC0 texture maps.
No screen renderer, actual GPU streaming, timing or game visibility claim.
"""
import numpy as np,json,argparse
from pathlib import Path
from PIL import Image,ImageDraw
parser=argparse.ArgumentParser()
parser.add_argument("asset_root",type=Path)
args=parser.parse_args()
N=256;T=64;P=N//T
names=["cobblestone_floor_01","wood_inlaid_stone_wall","wood_plank_wall","clay_roof_tiles_02","rough_plaster_brick_04","rock_3"]
def img(name,role,n):
    p=args.asset_root/name/(role+".jpg")
    mode="RGB" if role in ("diff","nor_gl") else "L"
    return np.asarray(Image.open(p).convert(mode).resize((n,n),Image.Resampling.LANCZOS),dtype=np.float64)/255
def srgb(x):
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def norm(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-10)
def up(x):
    one=x.ndim==2
    if one:x=x[...,None]
    out=[]
    for i in range(x.shape[-1]):
        f=Image.fromarray(x[:,:,i].astype(np.float32),mode="F")
        f=f.resize((N//4,N//4),Image.Resampling.BOX).resize((N,N),Image.Resampling.BILINEAR)
        out.append(np.asarray(f,dtype=np.float64))
    out=np.stack(out,axis=-1)
    return out[:,:,0] if one else out
def tiles(x):
    more=x.shape[2:]
    return x.reshape(P,T,P,T,*more).transpose(0,2,1,3,*range(4,4+len(more))).reshape(P*P,T*T,*more)
A=[];B=[];NF=[];NC=[];RF=[];RC=[]
for name in names:
    a=srgb(img(name,"diff",N))
    n=norm(img(name,"nor_gl",N)*2-1)
    r=img(name,"rough",N)
    A.append(tiles(a));B.append(tiles(up(a)));NF.append(tiles(n));NC.append(tiles(norm(up(n))));RF.append(tiles(r));RC.append(tiles(up(r)))
A,B,NF,NC,RF,RC=map(np.concatenate,(A,B,NF,NC,RF,RC))
count=len(A);capacity=count//4
luma=np.array([.2126,.7152,.0722])
# Full RGB local irradiance error tensor: per sample each color channel
# carries a 3-vector color * unit normal.
D=A[...,None]*NF[...,None,:]-B[...,None]*NC[...,None,:]
C=np.einsum("psci,pscj->pij",D,D)/(D.shape[1]*3)
raw=((A-B)**2).mean((1,2))+((NF-NC)**2).mean((1,2))+((RF-RC)**2).mean(1)
lum=((A-B)@luma)**2;lum=lum.mean(1)
trace=np.trace(C,axis1=1,axis2=2)/3
def shade(a,n,r,l,v,mode):
    nl=np.maximum(n@l,0)
    ambient=.08*a
    if mode=="lambert": return ambient+a*nl[...,None]
    nv=np.maximum(n@v,0)
    h=norm(l+v);nh=np.maximum(n@h,0)
    vh=max(0,float(v@h))
    alpha=np.maximum(r,.055)**2
    aa=alpha*alpha
    nd=aa/(np.pi*np.maximum((nh*nh*(aa-1)+1)**2,1e-9))
    k=(r+1)**2/8
    g=(nl/(nl*(1-k)+k+1e-9))*(nv/(nv*(1-k)+k+1e-9))
    fres=.04+.96*(1-vh)**5
    spec=np.minimum(nd*g*fres/(4*nl*nv+1e-6),32)*nl
    return ambient+a*nl[...,None]*.96+spec[...,None]
def choose(score):
    # Deterministic equal-size pages, no bandwidth/feedback policy.
    return np.argsort(-score,kind="stable")[:capacity]
def resid(e,w,sel):
    mask=np.ones(count);mask[sel]=0
    return float(np.sum(e*w*mask)/np.sum(w))
def out_image(x):
    # Actual source materials shaded in this analytical evaluator; same tone curve.
    im=np.clip(x,0,1)**(1/2.2)
    mat=[]
    for j in range(len(names)):
        t=im[j*P*P:(j+1)*P*P].reshape(P,P,T,T,3).transpose(0,2,1,3,4).reshape(N,N,3)
        mat.append(Image.fromarray((t*255+.5).astype(np.uint8)).resize((128,128)))
    grid=Image.new("RGB",(128*3,128*2))
    for j,m in enumerate(mat):grid.paste(m,(j%3*128,j//3*128))
    return grid
scores={mode:{k:[] for k in ("uniform","luma","raw","trace","directional","oracle")} for mode in ("lambert","ggx")}
swaps={k:[] for k in scores["lambert"]};picks={};best=None
bounded_scores={m:{k:[] for k in scores[m]} for m in scores}
bounded_swaps={m:{k:[] for k in scores[m]} for m in scores}
resident={m:{} for m in scores}
angles=range(24)
for frame in angles:
    ph=frame*2*np.pi/24
    elevation=[.28,.63,.9][frame%3]
    l=np.array([np.cos(ph)*np.sqrt(1-elevation**2),np.sin(ph)*np.sqrt(1-elevation**2),elevation])
    v=norm(np.array([.35*np.cos(ph*.5),.15,.9]))
    # Synthetic variable projected weights; compared identically.
    w=.6+.8*(.5+.5*np.sin(np.arange(count)*.25+ph))
    directional=np.einsum("i,pij,j->p",l,C,l)
    for mode in scores:
        high=shade(A,NF,RF,l,v,mode);coarse=shade(B,NC,RC,l,v,mode)
        e=((high-coarse)**2).mean((1,2))
        methods={"uniform":w,"luma":w*lum,"raw":w*raw,"trace":w*trace,"directional":w*directional,"oracle":w*e}
        for key,metric in methods.items():
            sel=choose(metric)
            scores[mode][key].append(resid(e,w,sel))
            if key not in resident[mode]:
                current=set(sel);replacements=0
            else:
                current=resident[mode][key].copy();replacements=0
                for _ in range(2):
                    victim=min(current,key=lambda i:(metric[i],i))
                    candidate=max(set(range(count))-current,key=lambda i:(metric[i],-i))
                    if metric[candidate] <= 1.1*metric[victim]:break
                    current.remove(victim);current.add(candidate);replacements+=1
            resident[mode][key]=current
            bounded_scores[mode][key].append(resid(e,w,list(current)))
            bounded_swaps[mode][key].append(replacements)
            if mode=="lambert":
                if key in picks:swaps[key].append(len(set(sel)-set(picks[key])))
                picks[key]=sel
        if mode=="lambert":
            old=choose(w*raw);new=choose(w*directional)
            improvement=resid(e,w,old)-resid(e,w,new)
            if best is None or improvement>best[0]:
                best=(improvement,frame,out_image(high),out_image(np.where(np.isin(np.arange(count),old)[:,None,None],high,coarse)),
                    out_image(np.where(np.isin(np.arange(count),new)[:,None,None],high,coarse)),out_image(np.where(np.isin(np.arange(count),choose(w*trace))[:,None,None],high,coarse)))
result={"provenance":"Poly Haven CC0 six actual maps, CPU analytical shading and synthetic projected page weights","names":names,"pages":count,"resident":capacity,"pagesize":T,"frames":24,
        "linear_light_rms":{m:{k:float(np.sqrt(np.mean(a))) for k,a in z.items()} for m,z in scores.items()},
        "bounded_rms":{m:{k:float(np.sqrt(np.mean(a))) for k,a in z.items()} for m,z in bounded_scores.items()},
        "bounded_mean_replacements":{m:{k:float(np.mean(a[1:])) for k,a in z.items()} for m,z in bounded_swaps.items()},
        "avg_page_swaps_unbounded":{k:float(np.mean(v)) for k,v in swaps.items()}, "best_display_frame":best[1]}
print(json.dumps(result,indent=2));Path("results.json").write_text(json.dumps(result,indent=2))
sheet=Image.new("RGB",(4*384,280),(18,18,18));d=ImageDraw.Draw(sheet)
for j,(label,img) in enumerate(zip(("Full fine source","Ordinary raw MSE","Directional tensor","Static shaded trace"),best[2:])):
    d.text((j*384+4,2),label,fill="white");sheet.paste(img,(j*384,24))
sheet.save("comparison.jpg",quality=94)
