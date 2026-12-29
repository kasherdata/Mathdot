import numpy as np,json
M=2**18; N=4096
PI=np.pi
PHI=(np.arange(N)+.5)*2*PI/N-PI
DTH=2*PI/N
ETA=1.55
MUS=[0.,.25,.5,.8,.95]
TAUS=[(.05,.05,.05),(.15,.45,1.2),(.6,1.2,2.5),(1.8,3.2,6.)]
ROUGH=[.025,.10,.25,.45]
def vdot(a,b):return np.sum(a*b,axis=-1)
def refr(d,n,n1,n2):
    cosi=-vdot(d,n);ratio=n1/n2;k=1-ratio*ratio*(1-cosi*cosi)
    out=ratio*d+(ratio*cosi-np.sqrt(np.maximum(k,0)))[...,None]*n
    return out,cosi,np.sqrt(np.maximum(k,0)),(k>=0)&(cosi>0)
def fres(ci,ct,n1,n2):
    rs=(n1*ci-n2*ct)/(n1*ci+n2*ct)
    rp=(n2*ci-n1*ct)/(n2*ci+n1*ct)
    return .5*(rs*rs+rp*rp)
def geometric_reference(mu,eta=ETA,m=M):
    # Explicit 3D ray entry, internal cylinder chord, exit refraction. No angular inverse used.
    h=(np.arange(m)+.5)*2/m-1
    s=np.sqrt(1-mu*mu)
    P=np.stack([-np.sqrt(1-h*h),h,np.zeros(m)],axis=-1)
    D=np.broadcast_to([s,0,mu],P.shape)
    Dt,ci,ct,ok=refr(D,P,1,eta)
    chord=-2*vdot(P[...,:2],Dt[...,:2])/vdot(Dt[...,:2],Dt[...,:2])
    exit=P+chord[...,None]*Dt
    n=np.concatenate([exit[...,:2],np.zeros((m,1))],axis=-1)
    n=n/np.linalg.norm(n,axis=-1,keepdims=True)
    Dout,xi,xt,ok2=refr(Dt,-n,eta,1)
    trans=(1-fres(ci,ct,1,eta))*(1-fres(xi,xt,eta,1))
    assert np.all(ok&ok2) and np.all(chord>0)
    assert np.max(np.abs(Dout[:,2]-mu))<1e-12
    angle=np.arctan2(Dout[:,1],Dout[:,0])
    idx=np.clip(np.floor((angle+PI)/DTH).astype(int),0,N-1)
    return idx,trans,chord/2
def histogram(mu,tau,ref):
    idx,energy,path=ref
    return np.stack([np.bincount(idx,weights=energy*np.exp(-t*path),minlength=N)/(len(idx)*DTH) for t in tau],axis=-1)
def periodic_blur(value,sigma):
    # Exact discrete circular Gaussian filtering in Fourier space, normalized DC.
    freqs=np.fft.fftfreq(N,d=1./N)
    return np.fft.ifft(np.fft.fft(value,axis=0)*np.exp(-.5*freqs**2*sigma*sigma)[:,None],axis=0).real
def analytic(mu,tau,phi=PHI,eta=ETA):
    s=np.sqrt(1-mu*mu);st=np.sqrt(1-(mu/eta)**2)
    e=eta*st/s
    c=np.sqrt(np.maximum(0,(1+np.cos(phi))*.5))
    den=np.sqrt((e-c)**2+np.maximum(0,1-c*c))
    a=e*c-1
    valid=a>0
    ci=np.maximum(a/den,0)*s
    ct=(e-c)/den*st
    F=fres(ci,ct,1,eta)
    # half-angle inverse Jacobian for h uniform on [-1,1]; outside smooth support return zero.
    density=np.where(valid,.25*e*(e-c)*a/(den**3),0)
    p=(e-c)/den/st
    return density[:,None]*(1-F[:,None])**2*np.exp(-p[:,None]*np.asarray(tau)[None,:])
def gauss(mu,tau,sig,k,eta=ETA):
    x,w=np.polynomial.hermite.hermgauss(k)
    out=np.zeros((N,3))
    for a,b in zip(x,w):
        out+=b*analytic(mu,tau,PHI+np.sqrt(2)*sig*a,eta)/np.sqrt(PI)
    return out
# Godot Lambert BACKLIGHT complement with card normal aligned with observer's perpendicular view,
# light propagation to observer at phi=0. Amplitude tuned independently per RGB.
BACK=1-np.maximum(0,-np.cos(PHI))
WIDTH=np.geomspace(.02,2.,180)
G=np.exp(-PHI[:,None]**2/(2*WIDTH[None,:]**2))
G+=np.exp(-(PHI[:,None]+2*PI)**2/(2*WIDTH[None,:]**2))+np.exp(-(PHI[:,None]-2*PI)**2/(2*WIDTH[None,:]**2))
GG=np.sum(G*G,axis=0)
def baseline(ref,mode,mu=0):
    if mode=='none':return np.zeros_like(ref)
    if mode=='back':
        s=np.sqrt(1-mu*mu); nl=np.maximum(0,-s*np.cos(PHI));lh2=(1-(s*s*np.cos(PHI)+mu*mu))*.5
        shapes=[1-nl]
        for rough in [.25,.5,.75,1.]:
            fd=2*lh2*rough-.5
            diffuse=nl*(1+fd*(1-s)**5)*(1+fd*(1-nl)**5)
            shapes.append(1-diffuse)
        candidates=[shape[:,None]*(shape@ref/np.dot(shape,shape))[None,:] for shape in shapes]
        return min(candidates,key=lambda x:np.linalg.norm(ref-x))
    # Oracle-tune a Gaussian per RGB channel to this exact reference; deliberately strong comparator.
    cor=G.T@ref;fit=cor**2/GG[:,None]
    i=np.argmax(fit,axis=0)
    return G[:,i]*(cor[i,np.arange(3)]/GG[i])[None,:]
def metric(a,ref):
    d=a-ref
    dc=np.sum(ref,axis=0)*DTH
    ae=np.sum(a,axis=0)*DTH
    return dict(rel_L2=float(np.linalg.norm(d)/np.linalg.norm(ref)),rel_peak=float(np.max(np.abs(d))/np.max(ref)),energy=float(np.max(np.abs(ae-dc)/dc)),L1=float(np.sum(np.abs(d))*DTH/np.sum(dc)),neg=float(np.min(a)))
def evaluate():
    rows=[];smooth=[]
    for mu in MUS:
        refgeom=geometric_reference(mu)
        for j,tau in enumerate(TAUS):
            hist=histogram(mu,tau,refgeom)
            # Smooth-model integrated energy check, histogram quantization affects local high frequencies.
            an=analytic(mu,tau);sref=periodic_blur(hist,.004);sana=periodic_blur(an,.004)
            smooth.append(dict(mu=mu,tau=j,metric=metric(sana,sref)))
            for sig in ROUGH:
                ref=periodic_blur(hist,sig)
                methods={m:metric(baseline(ref,m,mu),ref) for m in ['none','back','gauss_fit']}
                methods['smooth']=metric(an,ref)
                for k in [3,5,9,17,33]:
                    methods['GH'+str(k)]=metric(gauss(mu,tau,sig,k),ref)
                rows.append(dict(mu=mu,tau=j,sigma=sig,methods=methods,ref_energy=(np.sum(ref,axis=0)*DTH).tolist()))
    convergence=[]
    for mu in [.0,.8,.95]:
        lo=geometric_reference(mu,m=M);hi=geometric_reference(mu,m=M*4)
        for j,tau in enumerate(TAUS):
            a=periodic_blur(histogram(mu,tau,lo),.025);b=periodic_blur(histogram(mu,tau,hi),.025)
            convergence.append(dict(mu=mu,tau=j,metric=metric(a,b)))
    return dict(eta=ETA,sample_count=M,bin_count=N,mu=MUS,tau=TAUS,roughness=ROUGH,rows=rows,smooth=smooth,reference_convergence=convergence)

# Per-material fixed tau, axial/azimuth coordinates with held-out tests.
def build_table(tau,sig,rows,cols,warp):
    # Domain intentionally mu <= .95; one-half azimuth via symmetry.
    end=np.arctanh(.95)
    coords=np.linspace(0,1,rows)
    mus=.95*coords if warp=='uniform' else np.tanh(end*coords)
    phi=np.linspace(0,PI,cols)
    array=[]
    for mu in mus:
        val=np.maximum(periodic_blur(analytic(mu,tau),sig),0)
        array.append(np.stack([np.interp(phi,PHI,val[:,j]) for j in range(3)],axis=-1))
    return np.asarray(array,dtype=np.float16)
def eval_table(tab,mu,warp):
    if mu>.95:return None
    nr,nc,_=tab.shape
    z=(mu/.95 if warp=='uniform' else np.arctanh(mu)/np.arctanh(.95))*(nr-1)
    i=int(np.floor(z));j=min(nr-1,i+1);t=z-i
    tmp=tab[i].astype(float)*(1-t)+tab[j].astype(float)*t
    return np.stack([np.interp(np.abs(PHI),np.linspace(0,PI,nc),tmp[:,c]) for c in range(3)],axis=-1)
def test_lut():
    held=[.017,.137,.31,.59,.72,.87,.925,.949]
    geom={mu:geometric_reference(mu) for mu in held}
    rows=[]
    for jj,tau in enumerate(TAUS):
      for sig in ROUGH:
        for nr,nc in [(16,129),(32,257),(64,513)]:
          for warp in ['uniform','atanh']:
            tab=build_table(tau,sig,nr,nc,warp)
            for mu in held:
                ref=periodic_blur(histogram(mu,tau,geom[mu]),sig)
                rows.append(dict(mu=mu,tau=jj,sigma=sig,size=[nr,nc],warp=warp,metric=metric(eval_table(tab,mu,warp),ref)))
    return dict(rows=rows,held=held)

# No angle/trigonometric or log at shader lookup; precomputation uses inverse warp.
def build_table_fast(tau,sig,rows,cols,warp):
    c=np.linspace(0,1,rows);tmax=.95/np.sqrt(1-.95**2)
    if warp=='slope':m=c*tmax;mus=m/np.sqrt(1+m*m)
    elif warp=='sqrt':mus=.95*(1-(1-c)**2)
    else:mus=np.tanh(np.arctanh(.95)*c)
    phi=2*np.arcsin(np.linspace(0,1,cols))
    array=[]
    for mu in mus:
        val=np.maximum(periodic_blur(analytic(mu,tau),sig),0)
        array.append(np.stack([np.interp(phi,PHI,val[:,j]) for j in range(3)],axis=-1))
    return np.asarray(array,dtype=np.float16)
def eval_fast(tab,mu,warp):
    if mu>.95:return None
    nr,nc,_=tab.shape
    if warp=='slope':a=(mu/np.sqrt(1-mu*mu))/(.95/np.sqrt(1-.95**2))
    elif warp=='sqrt':a=1-np.sqrt(1-mu/.95)
    else:a=np.arctanh(mu)/np.arctanh(.95)
    z=a*(nr-1);i=int(np.floor(z));j=min(nr-1,i+1);t=z-i;tmp=tab[i].astype(float)*(1-t)+tab[j].astype(float)*t
    u=np.sqrt(np.maximum(0,(1-np.cos(PHI))*.5))
    return np.stack([np.interp(u,np.linspace(0,1,nc),tmp[:,c]) for c in range(3)],axis=-1)
def test_lut_fast(sizes=((16,129),(32,257)),warps=('slope','sqrt','atanh')):
    held=[.017,.137,.31,.59,.72,.87,.925,.949]
    geom={mu:geometric_reference(mu) for mu in held};rows=[]
    for jj,tau in enumerate(TAUS):
      for sig in ROUGH:
        for nr,nc in sizes:
          for warp in warps:
            tab=build_table_fast(tau,sig,nr,nc,warp)
            for mu in held:
                ref=periodic_blur(histogram(mu,tau,geom[mu]),sig)
                rows.append(dict(mu=mu,tau=jj,sigma=sig,size=[nr,nc],warp=warp,metric=metric(eval_fast(tab,mu,warp),ref)))
    return dict(rows=rows,held=held)

def ellipse_reference(mu,ratio,eta=ETA,m=M):
    h=(np.arange(m)+.5)*2/m-1
    s=np.sqrt(1-mu*mu)
    a=1.;b=ratio
    P=np.stack([-np.sqrt(1-h*h)*a,h*b,np.zeros(m)],axis=-1)
    metric=np.array([1/a**2,1/b**2,0])
    normal=P*metric;normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    D=np.broadcast_to([s,0,mu],P.shape)
    Dt,ci,ct,ok=refr(D,normal,1,eta)
    chord=-2*vdot(P*metric,Dt)/vdot(Dt*metric,Dt)
    exit=P+chord[...,None]*Dt;n=exit*metric;n/=np.linalg.norm(n,axis=-1,keepdims=True)
    Dout,xi,xt,ok2=refr(Dt,-n,eta,1)
    trans=np.where(ok&ok2,(1-fres(ci,ct,1,eta))*(1-fres(xi,xt,eta,1)),0)
    angle=np.arctan2(Dout[:,1],Dout[:,0])
    idx=np.clip(np.floor((angle+PI)/DTH).astype(int),0,N-1)
    return (idx,trans,chord/(2*a)),float(np.mean(~ok2))
def evaluate_ellipse():
    rows=[]
    for mu in [.0,.5,.8]:
      for ratio in [.6,.8,1.,1.25,1.6]:
        geo,tir=ellipse_reference(mu,ratio)
        for j,tau in enumerate(TAUS):
          ref=periodic_blur(histogram(mu,tau,geo),.10)
          candidate=gauss(mu,tau,.10,9)
          rows.append(dict(mu=mu,ratio=ratio,tau=j,tir=tir,metric=metric(candidate,ref)))
    return rows

from PIL import Image,ImageDraw
from io import BytesIO
from base64 import b64encode
def to_srgb(x):
    x=np.clip(x,0,1)
    return np.where(x<.0031308,12.92*x,1.055*np.power(x,1/2.4)-.055)
def swatch(mu_nodes,table,light,mode):
    width=260;height=260
    img=Image.new("RGB",(width,height),(23,21,20));draw=ImageDraw.Draw(img)
    D=np.array([np.sin(light),.045,np.cos(light)]);D=D/np.linalg.norm(D);V=np.array([0,0,1.])
    for i in range(120):
        t=np.linspace(0,1,76);q=(i-59.5)/59.5
        xx=.62*q+.28*np.sin(PI*t)+.12*np.sin(PI*t*1.5+q*1.4)+.18*q*t
        yy=1.1-2.18*t
        zz=.40*np.sin(PI*t*2.0+q*.6)+.13*q
        p=np.stack([xx,yy,zz],axis=-1);T=np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=-1,keepdims=True)
        mu=vdot(T,np.broadcast_to(D,T.shape));mv=vdot(T,np.broadcast_to(V,T.shape))
        dp=D-mu[:,None]*T;vp=V-mv[:,None]*T
        dp/=np.linalg.norm(dp,axis=-1,keepdims=True);vp/=np.linalg.norm(vp,axis=-1,keepdims=True)
        phi=np.arccos(np.clip(vdot(dp,vp),-1,1));m=np.abs(mu)
        m=np.minimum(m,.95);az=(phi+PI)/DTH-.5
        ix=np.clip(np.floor(az).astype(int),0,N-2);fx=az-ix
        s=np.clip(m/.95*(len(mu_nodes)-1),0,len(mu_nodes)-1);iy=np.floor(s).astype(int);fy=s-iy;iy2=np.minimum(iy+1,len(mu_nodes)-1)
        vals=(table[iy,ix]*(1-fx[:,None])+table[iy,ix+1]*fx[:,None])*(1-fy[:,None])+(table[iy2,ix]*(1-fx[:,None])+table[iy2,ix+1]*fx[:,None])*fy[:,None]
        # The same illustrative longitudinal visibility gate in all variants, not a measured model.
        longitudinal=np.exp(-.5*((np.arcsin(np.clip(mu,-1,1))-np.arcsin(np.clip(mv,-1,1)))/.22)**2)
        # Strand variation does not affect comparisons.
        lightv=vals*longitudinal[:,None]*.68
        lin=np.array([.044,.024,.011])[None,:]*(.75+.25*np.cos(21*q+q*q))+lightv
        colors=np.rint(to_srgb(lin)*255).astype(int)
        px=(xx+1.05)/2.05*(width-12)+6;py=(1.15-yy)/2.25*(height-12)+6
        for k in range(len(t)-1):
            color=tuple(map(int,colors[k]));draw.line([tuple([px[k],py[k]]),tuple([px[k+1],py[k+1]])],fill=color,width=1)
    b=BytesIO();img.quantize(colors=48).save(b,format='PNG',optimize=True);return b64encode(b.getvalue()).decode()
def make_visual():
    tau=TAUS[1];sig=.10;mus=np.linspace(0,.95,32)
    table={m:[] for m in ['back','gauss_fit','physical']}
    for mu in mus:
        ref=np.maximum(periodic_blur(analytic(mu,tau),sig),0)
        table['physical'].append(ref);table['back'].append(baseline(ref,'back',mu));table['gauss_fit'].append(baseline(ref,'gauss_fit',mu))
    table={m:np.asarray(t) for m,t in table.items()}
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="910" viewBox="0 0 900 910"><rect width="900" height="910" fill="#181818"/><g fill="#eee" font-family="sans-serif">','<text x="12" y="24" font-size="18">Single-fiber TT transmission: synthetic locks, fixed exposure/ambient</text><text x="12" y="44" font-size="13">Identical strand curves, longitudinal illustration, light color. No occlusion, surface reflection, or full hair render.</text>']
    for j,m in enumerate(['back','gauss_fit','physical']): out.append(f'<text x="{12+295*j}" y="70" font-size="14">{m}</text>')
    for i,a in enumerate([.22,1.2]):
      for j,m in enumerate(['back','gauss_fit','physical']):
        b=swatch(mus,table[m],a,m)
        out.append(f'<image x="{12+295*j}" y="{82+i*286}" width="260" height="260" href="data:image/png;base64,{b}"/>')
      out.append(f'<text x="12" y="{360+i*286}" font-size="13">Back-light propagation direction {a:.2f} rad from viewing direction</text>')
    # Directional plots: reference, tuned shape, physical GH5. The exact reference in plot is independent histogram.
    x0=12;y0=678;w=870;h=200
    ref=periodic_blur(histogram(.5,tau,geometric_reference(.5)),sig)
    vals={'reference':ref,'back':baseline(ref,'back',.5),'gaussian':baseline(ref,'gauss_fit',.5),'analytic5':gauss(.5,tau,sig,5)}
    maxv=max(float(np.max(v[:,0])) for v in vals.values())
    out.append('<text x="12" y="671" font-size="13">Red-channel azimuth density at axial μ=.5. Plot x from −π to +π rad; same y scale.</text>')
    out.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#333"/>')
    for name,color in [('reference','#eee'),('back','#e77'),('gaussian','#7ad'),('analytic5','#8e8')]:
      v=vals[name];pts=' '.join(f'{x0+(k/(N-1))*w:.2f},{y0+h-v[k,0]/maxv*h:.2f}' for k in range(0,N,16));out.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{pts}"/>')
    out.append('<text x="20" y="898" font-size="13">White/reference · red/backlight · blue/fitted Gaussian · green/analytic 5-point</text></g></svg>')
    return ''.join(out)

if __name__=='__main__':
    import sys
    mode=sys.argv[1] if len(sys.argv)>1 else 'probe'
    if mode=='visual':print(make_visual())
    else:
        jobs={'probe':evaluate,'lut':test_lut,'fastlut':test_lut_fast,'smalllut':lambda:test_lut_fast(((8,65),(12,97),(16,129),(24,193)),('slope','sqrt')),'ellipse':evaluate_ellipse}
        print(json.dumps(jobs[mode](),separators=(',',':')))
