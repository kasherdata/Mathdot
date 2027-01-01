import numpy as np
rng=np.random.default_rng(7421)
def axis_candidate(n,m):
    rows=[]
    for x in range(m):
        a=x*n;b=(x+1)*n
        lo=a//m;hi=(b-1)//m
        w=[]
        for i in range(lo,hi+1):
            w.append((i,(min(b,(i+1)*m)-max(a,i*m))/n))
        assert len(w)<=4 and abs(sum(v for i,v in w)-1)<1e-14
        rows.append(w)
    return rows
def axis_oracle(n,m):
    # independently calculate overlap on normalized UV intervals, no indexing shortcut
    a=np.arange(m)[:,None]/m;b=(np.arange(m)[:,None]+1)/m
    l=np.arange(n)[None,:]/n;r=(np.arange(n)[None,:]+1)/n
    return np.maximum(0,np.minimum(b,r)-np.maximum(a,l))*m
def remap(a):
    h,w,_=a.shape;dw=max(1,w//2);dh=max(1,h//2)
    out=np.empty((dh,dw,4));xs=axis_candidate(w,dw);ys=axis_candidate(h,dh)
    # Track premult energy with straight colors converted only after integration.
    for y,yy in enumerate(ys):
        for x,xx in enumerate(xs):
            v=np.zeros(4);fallback=np.zeros(3)
            for j,wy in yy:
                for i,wx in xx:
                    p=a[j,i];weight=wx*wy
                    v[:3]+=weight*p[:3]*p[3];v[3]+=weight*p[3];fallback+=weight*p[:3]
            out[y,x,:3]=v[:3]/v[3] if v[3]>0 else fallback
            out[y,x,3]=v[3]
    return out
def prem(a): return np.concatenate((a[:,:,:3]*a[:,:,3:],a[:,:,3:]),axis=2)
def lin(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def srgb(x):return np.where(x<=.0031308,x*12.92,1.055*np.maximum(0,x)**(1/2.4)-.055)
def encode_and_decode(a):
    b=np.clip(np.round(np.concatenate((srgb(a[:,:,:3]),a[:,:,3:]),axis=2)*255),0,255)/255
    b[:,:,:3]=lin(b[:,:,:3]);return b
max_oracle=max_conserve=max_quant=0.0;count=levels=0
for c in range(350):
    h,w=1+int(rng.integers(0,64)),1+int(rng.integers(0,64))
    if c%11==0:h=1
    if c%13==0:w=1
    a=rng.integers(0,256,(h,w,4))/255;a[:,:,:3]=lin(a[:,:,:3])
    if c%17==0:a[:,:,3]=0
    if c%19==0:a[:,:,3]=1
    base_mean=prem(a).mean((0,1))
    while a.shape[0]>1 or a.shape[1]>1:
        nxt=remap(a);hh,ww,_=nxt.shape
        exact=np.einsum('yi,ijc,xj->yxc',axis_oracle(a.shape[0],hh),prem(a),axis_oracle(a.shape[1],ww),optimize=True)
        max_oracle=max(max_oracle,np.abs(exact-prem(nxt)).max())
        max_conserve=max(max_conserve,np.abs(prem(nxt).mean((0,1))-base_mean).max())
        max_quant=max(max_quant,np.abs(prem(encode_and_decode(nxt)).mean((0,1))-base_mean).max())
        count+=hh*ww;levels+=1;a=nxt
print('texels',count,'levels',levels,'oracle_err',max_oracle,'conserve_err',max_conserve,'8bit_quantized_mean_err',max_quant)
for h,w in [(1,3),(3,5),(7,7),(8,8)]:
 a=np.zeros((h,w,4));a[:,:,3]=1;a[:,-1,0]=1
 means=[]
 while a.shape[0]>1 or a.shape[1]>1:
    a=remap(a);means.append(float(a[:,:,0].mean()))
 print(w,h,means)
