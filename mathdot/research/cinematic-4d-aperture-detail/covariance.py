"""Cinematic defocus: smooth *actual hidden layer* raster convolution + centered common-aperture covariance.
Independent means from actual analytic plane raster, not ground-truth final color.
"""
from witness import *
from scipy.signal import fftconvolve

def marginals(t,scale):
    pad=25
    xx=(np.arange((W+2*pad)*scale,dtype=np.float32)+.5)/scale-pad
    yy=(np.arange((H+2*pad)*scale,dtype=np.float32)+.5)/scale-pad
    x,y=np.meshgrid(xx,yy)
    vals=[]
    for i,k in enumerate(K):
        m,c=layer(i,x,y,t)
        a=np.concatenate((m[...,None].astype(np.float32),c*m[...,None]),axis=-1)
        if k!=0:
            radius=abs(k)*scale
            rr=int(np.ceil(radius));gy,gx=np.mgrid[-rr:rr+1,-rr:rr+1]
            kernel=((gx*gx+gy*gy)<=radius*radius).astype(np.float32)
            kernel/=kernel.sum()
            a=np.stack([fftconvolve(a[:,:,j],kernel,mode="same") for j in range(4)],axis=-1)
        a=a[pad*scale:(pad+H)*scale,pad*scale:(pad+W)*scale]
        a=a.reshape(H,scale,W,scale,4).mean(axis=(1,3),dtype=np.float64)
        a[...,0]=np.clip(a[...,0],0,1);a[...,1:]=np.maximum(a[...,1:],0)
        vals.append(a)
    return vals
def independent(vals):
    q=[v[...,1:] for v in vals]
    T=[1-v[...,0,None] for v in vals]
    return q[0]+T[0]*(q[1]+T[1]*q[2])
def corrected(vals,t,table):
    # Build exact ideal residual decomposition, using estimated means. F0 term already averaged.
    # If T0 and T1 true means then expectation is exact; here means use finite scene raster.
    T0=1-vals[0][...,0,None]; T1=1-vals[1][...,0,None]
    P1=vals[1][...,1:];B=vals[2][...,1:]
    center=P1+T1*B
    out=independent(vals);res=np.zeros_like(out)
    for fx,fy,ax,ay in table:
        ms,cs=ray(X+fx,Y+fy,ax,ay,t,True)
        l0=(~ms[0])[...,None];l1=(~ms[1])[...,None]
        f1=cs[1]*ms[1][...,None]; far=cs[2]
        res+=(l0-T0)*(f1+l1*far-center)+T0*(l1-T1)*(far-B)
    out+=res/len(table)
    return np.maximum(out,0),int((out<0).sum())
def main():
    prev=None;prevref=None
    for t in map(int,sys.argv[1:] or ["0","1"]):
        r0,_,_=integrate(t,pts(512,922));r1,_,_=integrate(t,pts(512,994));ref=.5*(r0+r1)
        m2=marginals(t,2);m4=marginals(t,4)
        i2=independent(m2);i4=independent(m4)
        cv16,cl16=corrected(m4,t,pts(16,338));cv64,cl64=corrected(m4,t,pts(64,338))
        cv128,cl128=corrected(m4,t,pts(128,338))
        # Cost is *separate* 3 high-res layer renders plus full-image FFTs (CPU oracle).
        # Direct actual ray comparator at same correction ray count, no marginal-cost equivalence claim.
        direct64,_,_=integrate(t,pts(64,338));direct256,_,_=integrate(t,pts(256,338))
        native,_=native_model(t)
        out={"native":native,"layer2":i2,"layer4":i4,"cv16":cv16,"cv64":cv64,"cv128":cv128,"direct64":direct64,"direct256":direct256,"reference":ref}
        metrics={k:err(v,ref) for k,v in out.items()}
        print(json.dumps({"frame":t,"metrics":metrics,"negative_clamps":[cl16,cl64,cl128],"marginal_resolution_delta":err(i2,i4),"temporal":({k:float(np.sqrt(np.mean(((tone(out[k])-tone(ref))-(tone(prev[k])-tone(prevref)))**2))) for k in out} if prev is not None else {})}),flush=True)
        sh=Image.new("RGB",(W*3,(H+21)*2),(18,18,18));d=ImageDraw.Draw(sh)
        for j,k in enumerate(["native","layer4","cv16","cv64","direct256","reference"]):
            x=j%3*W;y=j//3*(H+21);d.text((x+4,y+3),k,fill="white");sh.paste(image(out[k]),(x,y+21))
        jpg(sh,f"covariance-frame-{t:02d}.jpg")
        prev=out;prevref=ref
if __name__=="__main__":main()
