"""Freeze actual RGBA16F packed levels and per-query exact raw scalar taps."""
import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from witness import textures,phi,mips,halfup,lights,N,levels
F=np.float32
rng=np.random.default_rng(65591)
d0=F(.15);D=F(.7)
maps=[[],[],[],[]];metadata=[];queries=[]
def pack(levels):
    return b''.join(np.asarray(a,dtype='<f2').tobytes() for a in levels).hex()
def taps(uv,lod):
    lo=int(np.floor(lod));hi=min(lo+1,levels-1);a=F(lod-F(lo));out={}
    for lev,lw in [(lo,F(1)-a),(hi,a)]:
        sz=N>>lev;p=uv*F(sz)-F(.5);ij=np.floor(p).astype(int);f=p-ij.astype(F)
        for y in [0,1]:
            for x in [0,1]:
                pos=(int((ij[0]+x)%sz),int((ij[1]+y)%sz),lev)
                w=F(F(F(lw)*(f[0] if x else F(1)-f[0]))*(f[1] if y else F(1)-f[1]))
                if w>0:out[pos]=F(out.get(pos,F(0))+w)
    return out
for li,fam in enumerate(['root_stripe','fixed_classes','correlated_random']):
    n,m=textures(fam);pyrp=mips(m[...,None]);pyrv=mips(phi(n));pyrj=mips(m[...,None]*phi(n))
    v1=(phi(n)*m[...,None]).sum((0,1))/m.sum();B=[j-p*v1 for j,p in zip(pyrj,pyrp)]
    mat=np.concatenate([b.reshape(-1,8) for b in B]);_,_,U=np.linalg.svd(mat,full_matrices=False);U=U.T[:,:2]
    vh=v1.astype(F);uh=U.astype(F);Vh=[v.astype(np.float16).astype(float) for v in pyrv]
    Ph=[p.astype(np.float16).astype(float) for p in pyrp];Zh=[(b@U).astype(np.float16).astype(float) for b in B]
    Rj=[halfup(np.linalg.norm(np.concatenate([p-ph,j-(ph*vh.astype(float)+zh@uh.astype(float).T)],axis=-1),axis=-1))[...,None] for p,ph,j,zh in zip(pyrp,Ph,pyrj,Zh)]
    maps[0].append(pack([v[...,:4] for v in Vh]));maps[1].append(pack([v[...,4:] for v in Vh]));maps[2].append(pack([np.concatenate([p,z,r],axis=-1) for p,z,r in zip(Ph,Zh,Rj)]))
    _,_,L0,L=lights(40);L0=L0.astype(F);L=L.astype(F)
    static0=float(L0[0]);staticL=L[0].astype(float);static_pyr=[static0*(float(d0)+float(D)*p[...,0])+np.einsum('i,yxi->yx',staticL,float(d0)*v+float(D)*j) for p,v,j in zip(pyrp,pyrv,pyrj)]
    maps[3].append(pack([np.concatenate([s[...,None],np.zeros(s.shape+(3,))],axis=-1) for s in static_pyr]))
    metadata.append(dict(v1=list(map(float,vh)),U0=list(map(float,uh[:,0])),U1=list(map(float,uh[:,1])),family=fam))
    for k in range(40):
        uv=rng.random(2).astype(F);lod=F(rng.uniform(0,levels-1))
        if k==0:uv=np.array([.5,.5],F);lod=F(5)
        elif k==1:uv=np.array([0,1],F);lod=F(0)
        elif k==2:uv=np.array([.125,.5],F);lod=F(2)
        elif k==3:uv=np.array([.9999999,.0000001],F);lod=F(4.999999)
        static=k<8
        l0=static0 if static else float(L0[k]);l=staticL if static else L[k].astype(float)
        tt=[]
        for (x,y,lev),weight in taps(uv,lod).items():
            p=pyrp[lev][y,x,0];v=pyrv[lev][y,x];j=pyrj[lev][y,x]
            target=l0*(float(d0)+float(D)*p)+np.dot(l,float(d0)*v+float(D)*j)
            tt.append(dict(x=x,y=y,mip=lev,weight=float(weight),raw=float(target)))
        queries.append(dict(uv=list(map(float,uv)),lod=float(lod),layer=li,L0=l0,L=list(map(float,l)),d0=float(d0),delta=float(D),taps=tt,static=static,mismatch=False,family=fam))
    q=queries[-1].copy();q['mismatch']=True;q['static']=False
    uv=np.array([3.5/N,5.5/N],F);lod=F(0);l0=q['L0'];l=np.array(q['L']);tt=[]
    for (x,y,lev),weight in taps(uv,lod).items():
        p=pyrp[lev][y,x,0];v=pyrv[lev][y,x];j=pyrj[lev][y,x]
        target=l0*(float(d0)+float(D)*p)+np.dot(l,float(d0)*v+float(D)*j)
        tt.append(dict(x=x,y=y,mip=lev,weight=float(weight),raw=float(target)))
    q['uv']=list(map(float,uv));q['lod']=float(lod);q['taps']=tt;queries.append(q)
Path('fixture.json').write_text(json.dumps(dict(size=N,mips=levels,maps=maps,metadata=metadata,queries=queries),separators=(',',':'),allow_nan=False))
print('queries',len(queries),'layers',len(metadata),'mips',levels,'unique taps max',max(len(q['taps']) for q in queries),'map bytes',sum(len(s)//2 for a in maps for s in a))
