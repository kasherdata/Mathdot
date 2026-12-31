# Original finite-area source reflected-light caustic CPU study.
import ctypes as C,json,math,sys,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from numpy.ctypeslib import ndpointer
HERE=Path(__file__).resolve().parent;OUT=Path(sys.argv[1]);OUT.mkdir(exist_ok=True)
W=256;H=176
AW=384;AH=256;STEP=4/256;XMIN=-3.2;YMIN=0.;WALL=4.
MC=np.array([-.50,1.50,1.18]);FX=1.16;FY=1.40;RADIUS=.68;INNER=.12
F=np.array([.95,.70,.31]);LAMP=125.
lib=C.CDLL(str(HERE/"aperture.so"));ptr=ndpointer(dtype=np.float64,flags="C_CONTIGUOUS")
lib.beam.argtypes=[C.c_int,ptr,ptr,ptr,ptr,C.c_double,C.c_double,C.c_double,C.c_double,C.c_int,C.c_int,C.c_double,ptr,ptr]
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-20)
def mirror(n):
    z=(np.arange(n)+.5)*2*RADIUS/n-RADIUS;x,y=np.meshgrid(z,z);ok=(x*x+y*y<=RADIUS*RADIUS)&(x*x+y*y>=INNER*INNER);u=x[ok];v=y[ok]
    P=MC+np.c_[u,v,u*u/(4*FX)+v*v/(4*FY)]
    G=np.c_[-u/(2*FX),-v/(2*FY),np.ones(len(u))]
    A=(2*RADIUS/n)**2*np.linalg.norm(G,axis=1)
    return np.ascontiguousarray(P),np.ascontiguousarray(norm(G)),np.ascontiguousarray(A)
def configure(frame):
    global FX,FY,INNER,LAMP
    FX,FY,INNER,LAMP=(1.16,1.40,.12,125.) if frame==0 else (.81,.96,.36,320.)
def src(frame):
    # Entire emitter rectangle faces toward -z; no direct emission toward receiver behind it.
    if frame==0:cx=0.;cy=1.84;wx=.12;wy=.085
    else:cx=-.10+(frame-1)*.20;cy=1.70-(frame-1)*.09;wx=.075;wy=.055
    return np.array([cx-wx,cy-wy,3.34,cx+wx,cy+wy])
def aperture(n,S):
    P,N,A=mirror(n);out=np.zeros((AH,AW));stats=np.zeros(4)
    maxgrad=RADIUS/(2*min(FX,FY))
    lib.beam(len(P),P,N,A,np.ascontiguousarray(S,float),WALL,XMIN,YMIN,STEP,AW,AH,maxgrad,out,stats)
    return out,{"mirror_points":len(P),"refused":int(stats[0]),"pixel_boxes":int(stats[1]),"covered":int(stats[2]),"energy":float(stats[3])}
def photons(n,ns,S,tent=True,block=False):
    P,N,A=mirror(n);q=(np.arange(ns)+.5)/ns
    x,y=np.meshgrid(S[0]+q*(S[3]-S[0]),S[1]+q*(S[4]-S[1]))
    light=np.c_[x.ravel(),y.ravel(),np.full(x.size,S[2])]
    AS=(S[3]-S[0])*(S[4]-S[1])/len(light)
    out=np.zeros((AH,AW));E=0.;bad=0;hits=0;clipped=0
    for i in range(0,len(P),64):
        p=P[i:i+64,None,:];nrm=N[i:i+64,None,:];a=A[i:i+64,None]
        d=light[None,:,:]-p;r2=np.sum(d*d,axis=-1);D=d/np.sqrt(r2)[...,None]
        cos=np.sum(D*nrm,axis=-1);R=2*cos[...,None]*nrm-D
        guard=(cos>0)&(d[...,2]>RADIUS/(2*min(FX,FY))*np.linalg.norm(d[...,:2],axis=-1))&(R[...,2]>RADIUS/(2*min(FX,FY))*np.linalg.norm(R[...,:2],axis=-1))&(R[...,2]>1e-9)
        bad+=np.count_nonzero(~guard)
        T=(WALL-p[...,2])/np.where(guard,R[...,2],1.)
        hit=p+T[...,None]*R
        power=a*AS*np.maximum(0,cos)*np.maximum(0,D[...,2])/np.maximum(r2,1e-20)
        power=np.where(guard,power,0.)
        if block:
            # Additional opaque rectangle between mirror and matte wall, not represented by aperture path.
            t=(2.75-p[...,2])/np.where(guard,R[...,2],1.)
            b=p+t[...,None]*R
            mask=(t>0)&(t<T)&(b[...,0]>-1.15)&(b[...,0]<-.65)&(b[...,1]>1.05)&(b[...,1]<1.65)
            power=np.where(mask,0,power)
        E+=float(power.sum());hx=(hit[...,0]-XMIN)/STEP;hy=(hit[...,1]-YMIN)/STEP
        if tent:
            ix=np.floor(hx-.5).astype(int);iy=np.floor(hy-.5).astype(int);fx=hx-.5-ix;fy=hy-.5-iy
            for dx,dy,w in [(0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)]:
                xx=ix+dx;yy=iy+dy;ok=guard&(xx>=0)&(xx<AW)&(yy>=0)&(yy<AH)&(power>0)
                np.add.at(out,(yy[ok],xx[ok]),power[ok]*w[ok]/STEP**2)
        else:
            ix=np.floor(hx).astype(int);iy=np.floor(hy).astype(int);ok=guard&(ix>=0)&(ix<AW)&(iy>=0)&(iy<AH)&(power>0)
            np.add.at(out,(iy[ok],ix[ok]),power[ok]/STEP**2);hits+=np.count_nonzero(ok)
    return out,{"mirror_points":len(P),"rays":len(P)*len(light),"guard_refused":int(bad),"emitted_power":E,"wall_power":float(out.sum()*STEP**2)}
def gauss_card(ref):
    # Strong optimistic static light card, exact reference energy, centroid and covariance.
    xx,yy=np.meshgrid(XMIN+STEP*(np.arange(AW)+.5),YMIN+STEP*(np.arange(AH)+.5))
    A=np.stack((xx,yy),axis=-1);mass=ref.sum();mu=np.sum(A*ref[...,None],axis=(0,1))/mass
    d=A-mu;cov=np.einsum("ij,ijc,ijd->cd",ref,d,d)/mass
    v=np.exp(-.5*np.einsum("ijc,cd,ijd->ij",d,np.linalg.inv(cov+1e-12*np.eye(2)),d));v*=mass/v.sum()
    return v,{"center":mu.tolist(),"cov":cov.tolist()}
def metrics(a,b):
    e=a-b;return {"rms":float(np.sqrt(np.mean(e*e))),"mae":float(np.mean(abs(e))),"max":float(np.max(abs(e))),"energy":float(a.sum()*STEP**2),"relative_L2":float(np.linalg.norm(e)/np.linalg.norm(b))}
def sample_map(A,x,y):
    u=(x-XMIN)/STEP-.5;v=(y-YMIN)/STEP-.5;i=np.floor(u).astype(int);j=np.floor(v).astype(int);f=u-i;g=v-j
    out=np.zeros_like(x)
    for dx,dy,w in [(0,0,(1-f)*(1-g)),(1,0,f*(1-g)),(0,1,(1-f)*g),(1,1,f*g)]:
        ii=i+dx;jj=j+dy;ok=(ii>=0)&(ii<AW)&(jj>=0)&(jj<AH)
        out[ok]+=A[jj[ok],ii[ok]]*w[ok]
    return out
def camera(frame):
    O=np.array([3.30,1.92,2.43]) if frame==0 else np.array([2.30-(frame-1)*.15,1.78+(frame-1)*.13,2.30-(frame-1)*.10]);target=np.array([-.58,1.45,2.68]) if frame==0 else np.array([-.80,1.42,2.85])
    f=norm(target-O);r=norm(np.cross(f,[0,1,0]));u=np.cross(r,f)
    X,Y=np.meshgrid((2*(np.arange(W)+.5)/W-1)*.50*W/H,(1-2*(np.arange(H)+.5)/H)*.50)
    return O,norm(f+X[...,None]*r+Y[...,None]*u).reshape(-1,3)
def render(A,S,frame):
    O,D=camera(frame);depth=np.full(len(D),np.inf);kind=np.full(len(D),-1);P=np.zeros_like(D)
    # matte wall z4, floor y0, left wall x-3.2; dark room style.
    for k,axis,z in [(0,2,WALL),(1,1,0.),(2,0,-3.2)]:
        t=(z-O[axis])/np.where(abs(D[:,axis])>1e-12,D[:,axis],1e-12)
        p=O+t[:,None]*D;ok=(t>0)&(t<depth)&(p[:,1]>=-1e-8)&(p[:,1]<=3.8)&(p[:,2]<=4+1e-8)&(p[:,2]>=-.7)&(p[:,0]>=-3.2-1e-8)&(p[:,0]<=3.8)
        depth[ok]=t[ok];kind[ok]=k;P[ok]=p[ok]
    # Matte support entirely behind the reflective graph: z <= MC.z-.04, so valid source/reflected outgoing rays cannot hit it.
    if frame>=1:
        lo=np.array([MC[0]-.16,.0,MC[2]-.29]);hi=np.array([MC[0]+.16,1.54,MC[2]-.04])
        with np.errstate(divide="ignore",invalid="ignore"):
            t0=(lo-O)/D;t1=(hi-O)/D
        near=np.max(np.minimum(t0,t1),axis=1);far=np.min(np.maximum(t0,t1),axis=1)
        ok=(near>0)&(near<far)&(near<depth);depth[ok]=near[ok];kind[ok]=4;P[ok]=O+near[ok,None]*D[ok]
    # Exact intersection with authored parabolic cap (including matte border), camera rendering only.
    q=O-MC
    aa=-(D[:,0]**2/(4*FX)+D[:,1]**2/(4*FY))
    bb=D[:,2]-q[0]*D[:,0]/(2*FX)-q[1]*D[:,1]/(2*FY)
    cc=q[2]-q[0]*q[0]/(4*FX)-q[1]*q[1]/(4*FY)
    disc=bb*bb-4*aa*cc
    for t in [(-bb-np.sqrt(np.maximum(0,disc)))/(2*np.where(abs(aa)>1e-12,aa,1e-12)),(-bb+np.sqrt(np.maximum(0,disc)))/(2*np.where(abs(aa)>1e-12,aa,1e-12))]:
        p=O+t[:,None]*D;dv=p-MC;rr=dv[:,0]**2+dv[:,1]**2
        ok=(disc>=0)&(t>0)&(t<depth)&(rr<=.78**2)
        depth[ok]=t[ok];kind[ok]=3;P[ok]=p[ok]
    rgb=np.tile([.027,.033,.041],(len(D),1))
    floor=(kind==1);wall=(kind==0)|(kind==2);u=P[:,0];v=P[:,1]
    tile=(np.floor((u+3.2)*1.8)+np.floor((P[:,2]+.7)*1.8))%2
    rgb[floor]=np.where(tile[floor,None]>0,[.17,.14,.10],[.23,.19,.14])
    base=np.tile([.48,.38,.28],(len(D),1))
    joint=(np.minimum(np.mod((u+3.2)*1.4,1),1-np.mod((u+3.2)*1.4,1))<.016)|(np.mod(v*2.2,1)<.018)
    base[joint]*=.55
    # Small ambient and unrelated soft illumination, fixed across all arms.
    amb=(.23 if frame==0 else .12)+.10*np.maximum(0,1-((u+.5)**2+(v-1.5)**2)/12)
    rgb[wall]=base[wall]*amb[wall,None]
    rgb[kind==4]=[.17,.12,.07]
    qmap=sample_map(A,u,v)
    rgb[kind==0]+=base[kind==0]*LAMP/np.pi*qmap[kind==0,None]*F
    # Visible gold ornament front/back and actual reflected source hit at the camera ray.
    m=kind==3;dv=P[m]-MC;N=norm(np.c_[-dv[:,0]/(2*FX),-dv[:,1]/(2*FY),np.ones(len(dv))])
    V=-D[m];cos=np.sum(V*N,axis=1);R=2*cos[:,None]*N-V
    t=(S[2]-P[m,2])/np.where(abs(R[:,2])>1e-12,R[:,2],1e-12);sp=P[m]+t[:,None]*R
    sourcehit=(t>0)&(sp[:,0]>S[0])&(sp[:,0]<S[3])&(sp[:,1]>S[1])&(sp[:,1]<S[4])&(cos>0)
    # Illustrative neutral room environment for visible ornament only (does not add modeled wall caustics).
    val=.09+.28*np.maximum(0,R[:,1])+.40*np.maximum(0,R[:,2])+.12*np.cos(9*R[:,0])**2
    rr=np.sqrt(dv[:,0]**2+dv[:,1]**2);col=val[:,None]*F
    col[sourcehit]=LAMP*F
    border=(rr>RADIUS)|(rr<INNER);col[border]=np.array([.28,.19,.065])*(.4+.6*np.clip(cos[border,None],0,1))
    col[cos<0]=np.array([.10,.07,.025]);rgb[m]=col
    z=rgb/(1+rgb);z=np.where(z<=.0031308,12.92*z,1.055*z**(1/2.4)-.055)
    return np.uint8(np.clip(np.rint(z*255),0,255)).reshape(H,W,3)
def montage(imgs,path):
    modes=["direct","card","photons","aperture","dense","blocked"]
    labels=["DIRECT / REFLECTION ONLY","OPTIMISTIC STATIC LIGHT CARD","COARSE PHOTON SPLAT","EXACT SOURCE APERTURES","DENSE PHOTON REFERENCE","EXTRA BLOCKER CONTROL"]
    z=Image.new("RGB",(W*3,(H+24)*2),(22,22,26));d=ImageDraw.Draw(z)
    for i,(m,l) in enumerate(zip(modes,labels)):
        x,y=i%3*W,i//3*(H+24);d.text((x+5,y+6),l,font=ImageFont.load_default(),fill=(245,245,245));z.paste(Image.fromarray(imgs[m]),(x,y+24))
    z.save(path,compress_level=9)
def scene(frame):
    configure(frame);S=src(frame);ref,rs=photons(128,40,S,False);dense,ds=aperture(96,S)
    a,ast=aperture(32,S);a64,as64=aperture(64,S)
    p,ps=photons(32,6,S,True);p16,p16s=photons(32,16,S,True)
    card,cs=gauss_card(ref)
    block,bs=photons(96,32,S,False,True)
    vals={"direct":np.zeros_like(ref),"card":card,"photons":p,"aperture":a,"dense":ref,"blocked":block}
    imgs={m:render(v,S,frame) for m,v in vals.items()}
    result={"reference":rs,"dense_aperture":ds,"aperture32":ast,"aperture64":as64,"photon32x6":ps,"photon32x16":p16s,"card":cs,"block":bs,
        "relative_to_dense_photons":{m:metrics(v,ref) for m,v in {**vals,"aperture64":a64,"aperture96":dense,"photon16":p16}.items()},
        "relative_to_dense_aperture":{m:metrics(v,dense) for m,v in {"photons6":p,"photons16":p16,"aperture32":a,"aperture64":a64,"dense_ref":ref}.items()},
        "display_RMS":{m:float(np.sqrt(np.mean((im.astype(float)-imgs["dense"].astype(float))**2))) for m,im in imgs.items()}}
    np.savez_compressed(OUT/("maps-"+str(frame)+".npz"),reference=ref,aperture32=a,aperture64=a64,aperture96=dense,photon6=p,photon16=p16,blocked=block,card=card)
    return result,imgs
if __name__=="__main__":
    for f in [int(x) for x in sys.argv[2:]] or [0,1]:
        t=time.monotonic();r,i=scene(f);montage(i,OUT/("metal-caustic-"+str(f)+".png"))
        (OUT/("results-"+str(f)+".json")).write_text(json.dumps(r,indent=2));print("FRAME",f,time.monotonic()-t,json.dumps(r),flush=True)
