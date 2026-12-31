"""Independent BC5 gameplay visibility proxy. Required assets: frozen fixture manifest and maps.
Run python gate.py path/to/bc5-normal-hardware-fixture output_dir
"""
from pathlib import Path
import hashlib, json, numpy as np, sys
from PIL import Image,ImageDraw
root=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((root/'manifest.json').read_text())
def decode(raw,n):
    # BC4 palette integer model validated against Pillow in parent artifact.
    m=max(4,n); dst=np.zeros((m,m,2),np.float64)
    pos=0
    for j in range(0,m,4):
      for i in range(0,m,4):
        for ch in range(2):
            a,b=raw[pos],raw[pos+1];bits=int.from_bytes(raw[pos+2:pos+8],'little');pos+=8
            pal=[a,b]+([( (7-k)*a+k*b)//7 for k in range(1,7)] if a>b else [((5-k)*a+k*b)//5 for k in range(1,5)]+[0,255])
            for k in range(16):dst[j+k//4,i+k%4,ch]=pal[(bits>>(3*k))&7]/255.
    assert pos==len(raw)
    return dst[:n,:n]
def read(name,q):
    r=(root/'assets'/name/q).read_bytes();meta=manifest[name]['files'][q]
    assert len(r)==meta['bytes'] and hashlib.sha256(r).hexdigest()==meta['sha256'],(name,q,len(r))
    n=128;p=0;ls=[]
    while n:
      if q=='source.rg8':
        sz=2*n*n;ls.append(np.frombuffer(r[p:p+sz],np.uint8).reshape(n,n,2).astype(float)/255.)
      else:
        sz=max(n,4)**2;ls.append(decode(r[p:p+sz],n))
      p+=sz;n//=2
    assert p==len(r)
    return ls
def sample(a,u,v):
    n=len(a);x=np.clip(u*n-.5,0,n-1);y=np.clip(v*n-.5,0,n-1)
    i=x.astype(int);j=y.astype(int);fx=(x-i)[...,None];fy=(y-j)[...,None]
    ii=np.minimum(i+1,n-1);jj=np.minimum(j+1,n-1)
    return (1-fy)*((1-fx)*a[j,i]+fx*a[j,ii])+fy*((1-fx)*a[jj,i]+fx*a[jj,ii])
def norm(a):
    xy=a*2-1.;z=np.sqrt(np.maximum(0,1-(xy**2).sum(axis=-1,keepdims=True)))
    v=np.concatenate((xy,z),axis=-1); return v/np.maximum(1e-15,np.linalg.norm(v,axis=-1,keepdims=True))
def unit(a):return a/np.linalg.norm(a)
def shade(normals,color,rough,angle):
    l=unit(np.array([np.cos(angle)*.68,np.sin(angle)*.68,.73]))
    v=unit(np.array([.18,-.1,.98]));h=unit(l+v)
    nl=np.clip(normals@l,0,1);nv=np.clip(normals@v,0,1);nh=np.clip(normals@h,0,1);hv=np.clip(h@v,0,1)
    alpha2=rough**4
    d=alpha2/(np.pi*(1+(alpha2-1)*nh**2)**2)
    # exact correlated Smith visibility, isotropic dielectric GGX proxy, ordinary Lambert.
    vis=.5/np.maximum(1e-10,nl*np.sqrt(nv*nv*(1-alpha2)+alpha2)+nv*np.sqrt(nl*nl*(1-alpha2)+alpha2))
    fres=.04+.96*(1-hv)**5
    rad=.22*np.array(color)+2.7*nl[...,None]*(np.array(color)[None,None,:]/np.pi+d[...,None]*vis[...,None]*fres)
    mapped=rad/(1+rad)
    srgb=np.where(mapped<=.0031308,12.92*mapped,1.055*mapped**(1/2.4)-.055)
    return srgb
cols=[(.24,.10,.04),(.115,.067,.036),(.033,.064,.12),(.30,.29,.25)]
tiers=['godot_cpu.bc5','exhaustive.bc5','source.rg8'];names=list(manifest);maps={}
for name in names:
    maps[name]={}
    for q in tiers:
      try:maps[name][q]=read(name,q)
      except (FileNotFoundError,AssertionError) as e:
        if q!='source.rg8':raise
        print('SOURCE_REFUSED',name,str(e))
print('Verified exact BC5 payloads:',len(names)*2)
sizes=[128,64,32]; angles=np.deg2rad([-65,-20,25,70,115]);roughs=[.60,.25]
records={}
def render(name,q,size,rough,angle):
    # fixed full authored patch sampled at literal display width; exact integer mip.
    lod=int(np.log2(128/size)); a=maps[name][q][lod]
    u,v=np.meshgrid((np.arange(size)+.5)/size,(np.arange(size)+.5)/size)
    return shade(norm(sample(a,u,v)),cols[names.index(name)],rough,angle)
for rough in roughs:
    sheet=Image.new('RGB',(560,4*172+30),'#252525');d=ImageDraw.Draw(sheet);d.text((4,4),'Roughness %.2f | native -> exact | 128px, 64px, 32px (1:1)'%rough,fill='white')
    for j,name in enumerate(names):
      y=30+j*172;d.text((4,y),name,fill='white');x=4
      for size in sizes:
        for q in tiers[:2]:
          d.text((x,y+17),'native' if q==tiers[0] else 'exact',fill='white')
          frames=[render(name,q,size,rough,a) for a in angles]
          sheet.paste(Image.fromarray(np.rint(np.clip(frames[2],0,1)*255).astype(np.uint8)),(x,y+32));x+=size+4
        x+=7
        a=np.stack([render(name,tiers[0],size,rough,t) for t in angles]);b=np.stack([render(name,tiers[1],size,rough,t) for t in angles]);diff=abs(a-b)
        row={'pair_rms_code':float(np.sqrt(np.mean(diff**2))*255),'pair_max_code':float(diff.max()*255),'pair_frac_pixel_gt5':float(np.mean(diff.max(-1)>5/255))}
        if tiers[2] in maps[name]:
          r=np.stack([render(name,tiers[2],size,rough,t) for t in angles]);row.update(native_rms_code=float(np.sqrt(np.mean((a-r)**2))*255),exact_rms_code=float(np.sqrt(np.mean((b-r)**2))*255))
        records[f'{name}:{size}:{rough}']=row
    sheet.save(out/f'rough_{rough:.2f}.png')
# motion sheet at 64 pixels: actual adjacent frames (no spatial magnification)
sheet=Image.new('RGB',(5*70+140,8*72+26),'#252525');d=ImageDraw.Draw(sheet);d.text((4,4),'R=.60, 64px, moving light -65,-20,25,70,115 degrees',fill='white')
for j,name in enumerate(names):
  for k,q in enumerate(tiers[:2]):
    y=25+(j*2+k)*72;d.text((4,y+12),name+'\n'+('native' if k==0 else 'exact'),fill='white')
    for i,a in enumerate(angles):
      rgb=render(name,q,64,.6,a);sheet.paste(Image.fromarray(np.rint(rgb*255).astype(np.uint8)),(140+i*70,y))
sheet.save(out/'motion.png')
(out/'metrics.json').write_text(json.dumps(records,indent=2))
print(json.dumps(records,indent=2))
