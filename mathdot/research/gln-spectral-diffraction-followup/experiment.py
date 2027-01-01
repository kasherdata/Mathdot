import numpy as np, json, math, os, time
from numpy.polynomial.legendre import leggauss
from PIL import Image
# Wyman et al. CIE approximations (2013 Eq4); blackbody not D65.
def g(w,m,l,r):
    t=(w-m)*np.where(w<m,l,r)
    return np.exp(-.5*t*t)
def weights(step):
    w=np.arange(380,780+1e-9,step,dtype=float)
    x=.362*g(w,442,.0624,.0374)+1.056*g(w,599.8,.0264,.0323)-.065*g(w,501.1,.049,.0382)
    y=.821*g(w,568.8,.0213,.0247)+.286*g(w,530.9,.0613,.0322)
    z=1.217*g(w,437,.0845,.0278)+.681*g(w,459,.0385,.0725)
    p=(w/550.)**(-5)/np.expm1(14387768.77/(w*6500.0))
    p[[0,-1]]*=.5
    xyz=np.stack([x,y,z],axis=-1)*p[:,None]
    xyz/=xyz[:,1].sum()
    M=np.array([[3.2404542,-1.5371385,-.4985314],[-.969266,1.8760108,.041556],[.0556434,-.2040259,1.0572252]])
    return w,xyz@M.T
N=64; D=1600.; DUTY=.45

def spectral(t,step):
    w,ww=weights(step); shape=t.shape; flat=t.ravel(); out=[]
    for ix in range(0,len(flat),4096):
        x=flat[ix:ix+4096,None]*D/w[None,:]
        # sinc ratio with reduction nearest grating order (to avoid 0/0)
        q=x-np.round(x); I=(np.sinc(N*q)/np.sinc(q))**2*np.sinc(DUTY*x)**2
        out.append(I@ww)
    return np.concatenate(out,axis=0).reshape(*shape,3)

def tab(n,step):
    return spectral(np.linspace(-2.,2.,n),step)

def interp(table,t):
    q=np.clip((t+2)*(len(table)-1)/4,0,len(table)-1); k=np.minimum(q.astype(np.int32),len(table)-2); a=q-k
    return table[k]*(1-a[...,None])+table[k+1]*a[...,None]

def display(rgb):
    # fixed authored scale and nonnegative base; not calibrated BRDF or actual scene.
    q=np.clip(.015+N*.15*rgb,0,None); q=q/(1+q)
    return 255*np.where(q<.0031308,12.92*q,1.055*q**(1/2.4)-.055)

def actual_t(x,l):
    return np.sin(l)*np.sqrt(np.maximum(0,1-x*x))-(np.cos(l)+1)*x

def integ_table(table,x,l,px,lightwidth,n):
    a,w=leggauss(n); a*=.5; w*=.5
    o=np.zeros(x.shape+(3,))
    for i in range(n):
        for j in range(n): o+=w[i]*w[j]*interp(table,actual_t(x+a[i]*px,l+a[j]*lightwidth))
    return o

def integ_exact(x,l,px,lightwidth,n,step):
    a,w=leggauss(n);a*=.5;w*=.5
    o=np.zeros(x.shape+(3,))
    for i in range(n):
        for j in range(n):o+=w[i]*w[j]*spectral(actual_t(x+a[i]*px,l+a[j]*lightwidth),step)
    return o

def harmonics(x,l,px,lw,step,epsilon=1/1024):
    t=actual_t(x,l); root=np.sqrt(1-x*x)
    a=np.abs(-np.sin(l)*x/root-(np.cos(l)+1))*px
    b=np.abs(np.cos(l)*root+np.sin(l)*x)*lw
    w,ww=weights(step)
    shape=x.shape; t=t.ravel();a=a.ravel();b=b.ravel(); out=[]; nterm=[]
    m=np.arange(1,N,dtype=float)
    for j in range(0,len(t),128):
        lam=D/w[None,:,None]; phase=t[j:j+128,None,None]*lam
        aw=a[j:j+128,None,None]*lam; bw=b[j:j+128,None,None]*lam
        coeff=2*(N-m)/(N*N)
        pa=np.pi*aw*m; pb=np.pi*bw*m
        bound=coeff*np.minimum(1,1/np.maximum(pa,1e-30))*np.minimum(1,1/np.maximum(pb,1e-30))
        # term m kept iff omitted tail from this term onward still exceeds epsilon.
        tail=np.cumsum(bound[...,::-1],axis=-1)[...,::-1]
        mask=tail>epsilon
        v=(1/N+np.sum(mask*coeff*np.sinc(aw*m)*np.sinc(bw*m)*np.cos(2*np.pi*phase*m),axis=-1))*np.sinc(DUTY*phase[...,0])**2
        out.append(v@ww); nterm.append(mask.sum(axis=-1))
    return np.concatenate(out).reshape(*shape,3),np.concatenate(nterm)

def compare(a,b):
    e=np.abs(display(a)-display(b)); return dict(rms=float(np.sqrt(np.mean(e**2))),max=float(e.max()),pixels_gt2=int(np.count_nonzero(e.max(axis=-1)>2)),pixels_gt10=int(np.count_nonzero(e.max(axis=-1)>10)))

start=time.time()
# Dense table at 1nm spectrum, then high-order angular integration. Independent validation below.
ref=tab(32769,1.)
# ordinary RGB16F table; can use hardware 1D interpolation. Centered quantization matches runtime.
tables={n:tab(n,1.).astype(np.float16).astype(np.float64) for n in (256,512,1024,2048,4096)}
regimes=[]; imgs=[]
# screen-size strip: cylindrical surface [-.8,.8] normalized width, rows vary light direction as a fixture atlas,
# not actual rendered scene. Angular source full width sun0.0093, near narrow, broad soft .15 rad, diffuse .3rad.
for width in (32,64,128):
 for lw in (.0093,.05,.15,.3):
    X,L=np.meshgrid(-.8+(np.arange(width)+.5)*1.6/width,np.linspace(.15,.65,12))
    px=1.6/width
    exact=integ_table(ref,X,L,px,lw,64)
    # reference convergence: 48 vs64 quadrature, direct high spectral 0.5nm at sparse cases against table.
    conv=compare(integ_table(ref,X,L,px,lw,48),exact)
    idx=np.arange(0,X.size,max(1,X.size//16))[:16]
    xd=X.ravel()[idx];ld=L.ravel()[idx]; exact_direct=integ_exact(xd,ld,px,lw,64,1.)
    referr=compare(exact_direct,exact.reshape(-1,3)[idx]);
    # 0.5nm convergence at 4 independent points
    truth05=integ_exact(xd[:4],ld[:4],px,lw,64,.5); specref=compare(truth05,exact_direct[:4])
    center=interp(tables[1024],actual_t(X,L))
    row={'width':width,'lightwidth_rad':lw,'pixels':int(X.size),'reference_48vs64':conv,'reference_exact_spectral_vs_dense_lut':referr,'reference_0p5nm_vs_1nm':specref,'ordinary_lut_point1024':compare(center,exact),'lut':{},'harmonic':{}}
    for n in (256,512,1024,2048,4096):
      for taps in (2,4,8,16):
        v=integ_table(tables[n],X,L,px,lw,taps)
        row['lut'][f'{n}x{taps}x{taps}']=compare(v,exact)
        if n==1024 and taps==8: lutimg=v
    for s in (5.,10.,2.):
      v,c=harmonics(X,L,px,lw,s)
      row['harmonic'][str(s)]={**compare(v,exact),'avg_harmonics_per_lambda':float(c.mean()),'mean_retained_terms_per_pixel':float(c.sum(axis=-1).mean()),'lambda_count':int(c.shape[-1])}
      if s==5.: h_img=v
    if width==64:
        imgs.append(np.concatenate([display(exact),display(lutimg),display(h_img)],axis=1))
    regimes.append(row); print('progress',width,lw,'conv',conv['rms'],'harm',row['harmonic']['5.0']['rms'],'lut1024x8',row['lut']['1024x8x8']['rms'],flush=True)
# panel four rows; original output size 192x48, nearest 4x only for inspection optional.
Image.fromarray(np.rint(np.concatenate(imgs,axis=0)).clip(0,255).astype(np.uint8)).save('comparison64.png')
json.dump({'description':'CPU-calculated cylindrical grating, approximate CIE Eq4 6500K blackbody, fixed gain, not scene/hardware render','N':N,'spacing_nm':D,'slit_ratio':DUTY,'regimes':regimes,'elapsed':time.time()-start},open('results.json','w'),indent=2)
