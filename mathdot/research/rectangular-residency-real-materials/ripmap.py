from pathlib import Path
import json, numpy as np
from PIL import Image
import sys
root=Path(sys.argv[1] if len(sys.argv)>1 else 'showcase_staging/assets/textures')
rng=np.random.default_rng(39010)
# Four scalar maps, each independently approximated by 8-byte BC4 blocks.
# Represent original 128-square interior with a 4-texel periodic guard on each side.
# This is a best-case tiled page experiment: no virtual page crossings, actual PBR/HW costs absent.
D=128; g=4
variants={'iso':(64,64),'wide':(120,32),'tall':(32,120)}
def resize(arr,w,h):
    return np.stack([np.asarray(Image.fromarray(x.astype(np.float32)).resize((w,h),Image.Resampling.BOX)) for x in arr])
def decode_bc4(arr):
    q=np.rint(np.clip(arr,0,1)*255).astype(np.float64)/255
    C,H,W=q.shape
    b=q.reshape(C,H//4,4,W//4,4).transpose(0,1,3,2,4).reshape(C,H//4,W//4,16)
    lo=b.min(-1);hi=b.max(-1)
    levels=np.stack([hi,lo,*[(hi*(7-k)+lo*k)/7 for k in range(1,7)]],axis=-1)
    idx=np.abs(b[...,None]-levels[...,None,:]).argmin(-1)
    d=np.take_along_axis(levels,idx,axis=-1)
    return d.reshape(C,H//4,W//4,4,4).transpose(0,1,3,2,4).reshape(C,H,W)
def filtered(arr,uv,foot,sz,guard):
    # Same 8x8 box footprint integration over all variants. Arbitrary rotated axes.
    w,h=sz; x=uv[:,0]*w-.5+guard; y=uv[:,1]*h-.5+guard
    l,s,angle=foot; co,si=np.cos(angle),np.sin(angle)
    t=(np.arange(8)+.5)/8-.5; xx,yy=np.meshgrid(t,t)
    dx=(l*xx.ravel()*co-s*yy.ravel()*si)*w/D;dy=(l*xx.ravel()*si+s*yy.ravel()*co)*h/D
    x=x[:,None]+dx;y=y[:,None]+dy
    x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); ax=x-x0;ay=y-y0
    # evaluate source as periodic; padded decoded variants use actual border and wrap if needed.
    if guard:
        x0=(x0-guard)%w+guard; y0=(y0-guard)%h+guard
        x1=x0+1;y1=y0+1
    else:
        x0%=w;y0%=h;x1=(x0+1)%w;y1=(y0+1)%h
    a=arr[:,y0,x0]*(1-ax)*(1-ay)+arr[:,y0,x1]*ax*(1-ay)+arr[:,y1,x0]*(1-ax)*ay+arr[:,y1,x1]*ax*ay
    return a.mean(-1)
def fit(a,w,h):
    # explicit guard drawn from periodically tiled interior: equal native block payload including border.
    z=resize(a,w,h);z=np.pad(z,((0,0),(g,g),(g,g)),mode='wrap');return decode_bc4(z)
def load(p):
    rgb=np.asarray(Image.open(p/'diff.jpg').convert('RGB').resize((256,256),Image.Resampling.LANCZOS))/255
    rough=np.asarray(Image.open(p/'rough.jpg').convert('L').resize((256,256),Image.Resampling.LANCZOS))/255
    nr=np.asarray(Image.open(p/'nor_gl.jpg').convert('RGB').resize((256,256),Image.Resampling.LANCZOS))/255
    return np.stack([rgb@np.array([.2126,.7152,.0722]),rough,nr[...,0],nr[...,1]])
train=[(a,b,np.deg2rad(ang)) for a,b in [(1,1),(1,4),(1,8),(2,8)] for ang in (0,45,90,135)]
test=[(a,b,np.deg2rad(ang)) for a,b in [(1,1),(1,3),(1,6),(2,10)] for ang in (15,30,60,75,105,120,150,165)]
errors={k:[] for k in variants}; chosen=[]; oracle=[]; records=[]; choices={k:0 for k in variants}
for p in sorted(root.iterdir()):
    if not p.is_dir():continue
    full=load(p);asset=[]
    for y in (0,128):
      for x in (0,128):
        a=full[:,y:y+128,x:x+128];f={k:fit(a,*sz) for k,sz in variants.items()}
        uv=rng.random((192,2));te_uv=rng.random((256,2));tr={k:[] for k in variants};ts={k:[] for k in variants}
        for desc,coords,m in [(train,uv,tr),(test,te_uv,ts)]:
          for foot in desc:
            ref=filtered(a,coords,foot,(D,D),0)
            for k,sz in variants.items():m[k].append(float(np.mean((filtered(f[k],coords,foot,sz,g)-ref)**2)))
        # Select fixed page orientation according to offline mean, require 10% train gain over ordinary.
        scores={k:np.mean(v) for k,v in tr.items()};best=min(scores,key=scores.get)
        if scores[best]>.9*scores['iso']:best='iso'
        choices[best]+=1
        for k,v in ts.items():errors[k].extend(v)
        chosen.extend(ts[best]);oracle.extend(np.min(np.stack(list(ts.values())),axis=0));asset.append((np.mean(ts['iso']),np.mean(ts[best])))
        records.append({'asset':p.name,'page':[x,y],'choice':best,'train_mse':scores,'heldout_mse':{k:float(np.mean(v)) for k,v in ts.items()}})
    print(p.name, np.sqrt(np.mean([v[0] for v in asset])), np.sqrt(np.mean([v[1] for v in asset])),flush=True)
result={'variants':{k:{'size':v,'bytes_per_channel':(v[0]+8)*(v[1]+8)//2} for k,v in variants.items()},'pages':len(records),'heldout_cases':len(chosen),'train_per_page':len(train),'heldout_per_page':len(test),'choices':choices,'rms':{**{k:float(np.sqrt(np.mean(v))) for k,v in errors.items()},'offline_choice':float(np.sqrt(np.mean(chosen))),'oracle':float(np.sqrt(np.mean(oracle)))},'records':records}
print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2));Path(__file__).with_name('results.json').write_text(json.dumps(result,indent=2))
