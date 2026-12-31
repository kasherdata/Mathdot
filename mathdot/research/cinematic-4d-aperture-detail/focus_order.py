"""Use pre-existing high-resolution layer samples; composite at film subpixel before resolve.
Exact independence of focus-plane material from lens coordinate is required.
"""
from covariance import *
def high_layers(t,scale):
    pad=25
    xx=(np.arange((W+2*pad)*scale,dtype=np.float32)+.5)/scale-pad
    yy=(np.arange((H+2*pad)*scale,dtype=np.float32)+.5)/scale-pad
    x,y=np.meshgrid(xx,yy);vals=[]
    for i,k in enumerate(K):
        m,c=layer(i,x,y,t);a=np.concatenate((m[...,None].astype(np.float32),c*m[...,None]),axis=-1)
        if k!=0:
            radius=abs(k)*scale;rr=int(np.ceil(radius));gy,gx=np.mgrid[-rr:rr+1,-rr:rr+1]
            kernel=((gx*gx+gy*gy)<=radius*radius).astype(np.float32);kernel/=kernel.sum()
            a=np.stack([fftconvolve(a[:,:,j],kernel,mode="same") for j in range(4)],axis=-1)
        a=a[pad*scale:(pad+H)*scale,pad*scale:(pad+W)*scale].copy()
        a[...,0]=np.clip(a[...,0],0,1);a[...,1:]=np.maximum(a[...,1:],0)
        vals.append(a)
    return vals
def down(a,s): return a.reshape(H,s,W,s,a.shape[-1]).mean(axis=(1,3),dtype=np.float64)
def run_order():
    for t in [0,1]:
        hi=high_layers(t,4);lo=[down(x,4) for x in hi]
        old=independent(lo)
        candidate=down(independent(hi),4)
        # Only partial coverage at a true focus-plane edge; add fully selected control elsewhere.
        focus=lo[1][...,0]
        edge=(focus>0)&(focus<1)
        edge=maximum_filter(edge,size=3)
        flat=~edge;rng=np.random.default_rng(152+t)
        ids=np.flatnonzero(flat);chosen=rng.choice(ids,min(1200,len(ids)),replace=False)
        mask=edge.copy().ravel();mask[chosen]=True;mask=mask.reshape(H,W)
        r0=integrate(t,pts(512,922),mask=mask)
        r1=integrate(t,pts(512,994),mask=mask);ref=.5*(r0+r1)
        # actual reference plus arbitrary held non-edge control
        ed=edge[mask]
        def met(a):
            d=np.mean((tone(a[mask])-tone(ref))**2,-1)
            return {"all_subset":float(d.mean()**.5),"focus_edge":float(d[ed].mean()**.5),"other":float(d[~ed].mean()**.5)}
        print(json.dumps({"frame":t,"mask_pixels":int(mask.sum()),"focus_edge_pixels":int(edge.sum()),"old":met(old),"candidate":met(candidate),"full_change_rms":err(old,candidate)[0],"max_change":float(np.max(np.abs(tone(old)-tone(candidate))))}),flush=True)
        sh=Image.new("RGB",(W*2,H+21),(18,18,18));d=ImageDraw.Draw(sh)
        d.text((6,4),"average then compose",fill="white");d.text((W+6,4),"compose then average",fill="white")
        sh.paste(image(old),(0,21));sh.paste(image(candidate),(W,21));jpg(sh,f"focus-order-frame-{t:02d}.jpg")
if __name__=="__main__":run_order()
