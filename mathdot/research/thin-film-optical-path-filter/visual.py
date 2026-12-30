from lookup import *
from PIL import Image
from io import BytesIO
from base64 import b64encode
def tone(x):
    v=np.maximum(x,0);v=v/(1+v)
    return np.rint(np.clip(np.where(v<.0031308,12.92*v,1.055*v**(1/2.4)-.055),0,1)*255).astype(np.uint8)
def blob(im):
    b=BytesIO();Image.fromarray(tone(im)).resize((145,145),Image.Resampling.LANCZOS).quantize(colors=72).save(b,format='PNG',optimize=True);return b64encode(b.getvalue()).decode()
def ring(p):
    N=200;y,x=np.mgrid[-1:1:complex(N),-1:1:complex(N)]
    rho=np.sqrt(x*x+y*y);major=.61;minor=.29
    mask=np.abs(rho-major)<minor;z=np.sqrt(np.maximum(0,minor*minor-(rho-major)**2))
    ax=x/np.maximum(rho,1e-9);ay=y/np.maximum(rho,1e-9)
    normal=np.stack([ax*(rho-major)/minor,ay*(rho-major)/minor,z/minor],axis=-1)
    mu=np.maximum(normal[...,2],.05);mask&=normal[...,2]>=.05
    angle=np.arctan2(y,x);d=150+530*(.5+.5*np.sin(3*angle+3*(rho-major)))*(.65+.35*normal[...,2])
    q=normal*2*mu[...,None]-np.array([0,0,1.])
    # Identical smooth, white HDR studio environment approximation, no roughness/BRDF integration.
    def spot(v,sharp,amp):
        v=np.asarray(v);v=v/np.linalg.norm(v);return amp*np.exp((np.sum(q*v,axis=-1)-1)*sharp)
    E=.19+spot([-.55,.6,.55],18,6)+spot([.65,-.3,.7],12,3)+spot([0,-.85,-.5],9,2)
    coords=np.flatnonzero(mask);a=mu.flatten()[coords];t=d.flatten()[coords]
    vals=[]
    train=np.array([.06,.18,.32,.48,.68,.84,1.]);strength,f=fit_native(train,airy(p,train,np.full_like(train,350.)))
    fitted=native(a,strength,f);exact=np.concatenate([airy(p,a[j:j+1200],t[j:j+1200]) for j in range(0,len(a),1200)])
    tab=table_point(p,17,257,'optical').astype(np.float16);candidate=point_lookup(p,tab,a,t,'optical')
    for R in [fitted,exact,candidate]:
        out=np.zeros((N*N,3))+.018;out[coords]=R*E.flatten()[coords,None]+.012
        vals.append(out.reshape(N,N,3))
    return vals
def filter_strip(p):
    N=200;x=np.linspace(180,1000,N);y=np.linspace(.16,.98,N);d=np.broadcast_to(x,(N,N));mu=np.broadcast_to(y[:,None],d.shape)
    tau=optical_tau(p,mu,d);half=optical_tau(p,mu,np.full_like(d,100.))
    a=mu.flatten();t=tau.flatten();w=half.flatten()
    # High-density visual reference evaluated via converged independent harmonic formula (K64), not brute force per displayed pixel.
    ref=np.concatenate([harmonics(p,a[j:j+750],t[j:j+750],w[j:j+750],64)[0] for j in range(0,len(a),750)])
    raw,integ,res,dc=dense_tables(p,33,4097);tab=raw[:,::8].astype(np.float16);g=res[:,::8].astype(np.float16);dd=dc.astype(np.float16)
    mean=bilinear(tab,a,t/(2*p[1]*DMAX));candidate=lookup_average(p,g,a,t,w,'residual',dd)
    return [v.reshape(N,N,3)*2.0 for v in [mean,ref,candidate]]
def visual():
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="880" height="760" viewBox="0 0 880 760"><rect width="880" height="760" fill="#222"/><g fill="#eee" font-family="sans-serif">','<text x="12" y="23" font-size="18">Synthesized coated rings and optical-thickness filtering (same geometry/exposure)</text><text x="12" y="43" font-size="13">Smooth white environment approximation; interference Fresnel only, not a full native renderer.</text>']
    for j,l in enumerate(['Fitted fixed clearcoat','Spectral Airy reference','Optical-path 17×257 LUT']):out.append(f'<text x="{12+j*288}" y="68" font-size="14">{l}</text>')
    for i,pi in enumerate([2,3,5]):
        for j,im in enumerate(ring(PROFILES[pi])):out.append(f'<image x="{12+j*288}" y="{79+i*162}" width="145" height="145" href="data:image/png;base64,{blob(im)}"/>')
        out.append(f'<text x="162" y="{112+i*162}" font-size="12">{PROFILES[pi][0]}</text>')
    for j,l in enumerate(['Mean-thickness only','Uniform box spectral','DC-residual filtered LUT']):out.append(f'<text x="{12+j*288}" y="573" font-size="14">{l}</text>')
    for j,im in enumerate(filter_strip(PROFILES[2])):out.append(f'<image x="{12+j*288}" y="585" width="145" height="145" href="data:image/png;base64,{blob(im)}"/>')
    out.append('<text x="12" y="748" font-size="12">Synthetic uniform ±100nm thickness footprint; exact mean/variance alone is not a general texture distribution.</text>')
    out.append('</g></svg>');return ''.join(out)
if __name__=='__main__':print(visual())
