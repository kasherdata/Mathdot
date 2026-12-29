from full import *
from layer import *
from PIL import Image
from io import BytesIO
from base64 import b64encode
def swatch(m,light,fit,mode):
    N=192;y,x=np.mgrid[-1:1:complex(N),-1:1:complex(N)]
    # Original analytically folded velvet height field with sharp ridges and gradual drape.
    phase=5*x+.45*np.sin(2.5*y)+.2*y*y
    zx=1.75*5*np.cos(phase)+.18*x
    zy=1.75*np.cos(phase)*(.45*2.5*np.cos(2.5*y)+.4*y)+.1*np.cos(4*y)
    normals=np.stack([-zx,-zy,np.ones_like(x)],axis=-1);normals/=np.linalg.norm(normals,axis=-1,keepdims=True)
    T=np.stack([np.ones_like(x),np.zeros_like(x),zx],axis=-1);T/=np.linalg.norm(T,axis=-1,keepdims=True);B=np.cross(normals,T)
    vv=np.array([0,0,1.]);ll=np.asarray(light,dtype=float);ll/=np.linalg.norm(ll)
    tolocal=lambda d:np.stack([np.sum(T*d,axis=-1),np.sum(B*d,axis=-1),np.sum(normals*d,axis=-1)],axis=-1).reshape(-1,3)
    V=tolocal(vv);L=tolocal(ll);ok=(V[:,2]>1e-5)&(L[:,2]>1e-5);g=geom(V[ok],L[ok]);nv,nl=g[3:5]
    basecol=np.array([.19,.035,.076]);sheenc=np.array([.65,.22,.13]);s=max(sheenc);tint=sheenc*.65;s=max(tint)
    # Exact and candidate direction albedo interpolation, solely for fixed-display comparison.
    mu=np.unique(np.concatenate([np.linspace(1e-5,1,241),np.geomspace(1e-5,.05,61)]))
    ef=E_full(m,mu);cheap=energy_mix(m,mu)
    if mode=='baseline':
        term=fit['ggx_amp']*ggx(g,fit['rough'],fit['anis'])+fit['rim_amp']*rim(g,fit['rim'])
        e1=np.interp(nv,mu,ef);e2=np.interp(nl,mu,ef)
    elif mode=='full':
        term=full(m,g);e1=np.interp(nv,mu,ef);e2=np.interp(nl,mu,ef)
    elif mode=='full_lut':
        table=gtable(m,128,'quarter','sqrt');term=full(m,g,'ls',lambda v:glookup(v,table,'quarter','sqrt'))
        ec=E_full(m,mu,table=table,ndfmode='ls');e1=np.interp(nv,mu,ec);e2=np.interp(nl,mu,ec)
    elif mode=='cheap_bound':
        term=sheen(m,g,'ls');e1=energy_upper(m,nv,'table');e2=energy_upper(m,nl,'table')
    else:term=sheen(m,g,'ls');e1=np.interp(nv,mu,cheap);e2=np.interp(nl,mu,cheap)
    layer=np.maximum(0,1-s*np.maximum(e1,e2))
    lit=nl[:,None]/PI*basecol[None,:]*layer[:,None]+term[:,None]*tint[None,:]
    col=np.tile(basecol*.085,(N*N,1));col[ok]+=lit*3.3
    # Shared tiny decorative thread variation; no actual weave model.
    th=(.92+.08*np.sin(330*x)*np.sin(215*y)).reshape(-1,1);col*=th
    c=np.clip(col.reshape(N,N,3),0,1);out=np.rint(np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)*255).astype(np.uint8)
    b=BytesIO();Image.fromarray(out).resize((96,96),Image.Resampling.LANCZOS).quantize(colors=64).save(b,format='PNG',optimize=True);return b64encode(b.getvalue()).decode()
def visual():
    m=2.51;train=sample(25000,17);fit=fit_baselines(train,full(m,train)[:,None])[0]
    modes=['baseline','full','full_lut','cheap_bound','cheap_exact'];labels=['Fitted GGX/rim','Full Charlie ref.','Full mask LUT','Bounded cheap sheen','Cheap exact budget']
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="540" viewBox="0 0 1080 540"><rect width="1080" height="540" fill="#222"/><g font-family="sans-serif" fill="#eee">','<text x="10" y="22" font-size="18">Synthetic folded burgundy cloth, same normals / color / exposure / light</text><text x="10" y="42" font-size="13">Directional sheen only; shared ambient and decorative texture. No true fibers, cast shadows, IBL or complete character render.</text>']
    for j,label in enumerate(labels):out.append(f'<text x="{10+j*214}" y="65" font-size="13">{label}</text>')
    for i,L in enumerate([[-.82,.10,.55],[.65,-.3,.70]]):
        for j,mode in enumerate(modes):
            out.append(f'<image x="{10+j*214}" y="{74+i*225}" width="192" height="192" href="data:image/png;base64,{swatch(m,L,fit,mode)}"/>')
        out.append(f'<text x="10" y="{284+i*225}" font-size="14">Light direction {L}</text>')
    out.append('</g></svg>');return ''.join(out)
if __name__=='__main__':print(visual())
