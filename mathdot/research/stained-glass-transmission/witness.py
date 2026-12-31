# Original thin-sheet RGB transmitted shadow scene. CPU only. No engine code.
import json, math, sys, time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H=256,176
OUT=Path(sys.argv[1] if len(sys.argv)>1 else ".")
OUT.mkdir(exist_ok=True)
# Piecewise-constant author cells, including explicit lead strips.
# Outside layer1 = opaque wall. Outside layer2 = clear (no further filter).
WINDOW=[(-3.25,-1.18),(-1.03,1.03),(1.18,3.25)]
Y0,Y1=.72,3.52
COLORS=np.array([[.88,.105,.045],[.105,.31,.87],[.055,.72,.48],[.94,.66,.095],[.63,.12,.65],[.70,.82,.88]])
def build(which):
    if which==0:
        X=[-4,4];Y=[0,4.1]
        for a,b in WINDOW:
            cuts=np.linspace(a,b,7)
            for c in cuts:X.extend([c-.014,c+.014])
        for c in np.linspace(Y0,Y1,9): Y.extend([c-.014,c+.014])
    else:
        X=[-4,4,-2.90,-1.95,-.18,.18,1.68,2.68]
        Y=[0,4.1,.9,1.42,2.18,2.72,3.20]
    X=np.unique(X);Y=np.unique(Y)
    T=np.ones((len(Y)-1,len(X)-1,3))
    for j,y in enumerate((Y[:-1]+Y[1:])*.5):
        for i,x in enumerate((X[:-1]+X[1:])*.5):
            if which==0:
                T[j,i]=0
                for k,(a,b) in enumerate(WINDOW):
                    u=(x-a)/(b-a)*6;v=(y-Y0)/(Y1-Y0)*8
                    if 0<u<6 and 0<v<8 and abs(u-round(u))>.014*6/(b-a)-1e-8 and abs(v-round(v))>.014*8/(Y1-Y0)-1e-8:
                        I,J=int(u),int(v); d=max(abs(I-2.5),abs(J-3.5)*.7)
                        palette=3 if d>2.4 else (0 if (I+J+k)%5<2 else (1 if (I+2*J+k)%4<2 else 2))
                        if J in (2,5) and I in (2,3):palette=5
                        T[j,i]=COLORS[palette]
            else:
                if (-2.90<x<-1.95 or 1.68<x<2.68) and .9<y<3.20:
                    T[j,i]=[.35,.78,.92] if y<2.18 else [.92,.54,.46]
                if -.18<x<.18 and 1.42<y<2.72:T[j,i]=[.2,.3,.65]
    return X,Y,T
PANES=[(4.0,*build(0)),(3.82,*build(1))]
def lookup(p,x,y):
    z,X,Y,T=p
    i=np.searchsorted(X,x,side="right")-1;j=np.searchsorted(Y,y,side="right")-1
    ok=(i>=0)&(i<T.shape[1])&(j>=0)&(j<T.shape[0])
    v=T[np.clip(j,0,T.shape[0]-1),np.clip(i,0,T.shape[1]-1)]
    fill=0 if z==4 else 1
    return np.where(ok[...,None],v,fill)
def map_sample(p,x,y,res):
    # Actual discrete independent RGB map, nearest sample cell; no claim exact CSSM GPU.
    # map bounds match room wall; preserve exact outside behavior.
    z,X,Y,T=p
    qx=np.floor((x+4)*res/8); qy=np.floor(y*res/4.1)
    xx=-4+(qx+.5)*8/res; yy=(qy+.5)*4.1/res
    return lookup(p,xx,yy)
def sample(P,N,s,t,kind="exact",res=512,block=False):
    # P,N arrays (B,3), slopes shape broadcast (B or1,K); angular irradiance density
    q=np.sqrt(1+s*s+t*t)
    Wgt=np.maximum(0,N[:,0,None]*s+N[:,1,None]*t+N[:,2,None])/q
    T=[]
    for p in PANES:
        d=p[0]-P[:,2,None]
        x=P[:,0,None]+d*s;y=P[:,1,None]+d*t
        v=lookup(p,x,y) if kind!="map" else map_sample(p,x,y,res)
        v=np.where((d>1e-10)[...,None],v,1.0)
        T.append(v**q[...,None])
    joint=T[0]*T[1]
    if block:
        # Known extra thin opaque occluder, intentionally not in the two-pane candidate.
        d=2.65-P[:,2,None];x=P[:,0,None]+d*s;y=P[:,1,None]+d*t
        oc=(d>0)&(np.abs(x-.35)<.14)&(y>.20)&(y<2.1)
        joint=np.where(oc[...,None],0,joint)
    if kind=="opaque":joint=np.zeros_like(joint)
    if kind=="clear":
        # Retain opaque wall/lead, but treat translucent glass as clear.
        joint=np.repeat(np.all(T[0]>0,axis=-1)[...,None],3,axis=-1).astype(float)
    if kind=="separate":return T,Wgt
    return joint*Wgt[...,None]
def grid(P,N,center,half,n,kind="exact",res=512,block=False):
    d=(np.arange(n)+.5)/n*2-1
    s,t=np.meshgrid(center[0]+half[0]*d,center[1]+half[1]*d)
    s=s.ravel()[None,:];t=t.ravel()[None,:]
    out=[]
    for k in range(0,len(P),128):
        p=P[k:k+128];nn=N[k:k+128]
        if kind=="separate":
            T,w=sample(p,nn,s,t,kind,res,block)
            # Incorrect independently filtered transmissions then multiply; include correct mean Lambert.
            a=T[0].mean(axis=1)*T[1].mean(axis=1)*w.mean(axis=1)[:,None]
        else:a=sample(p,nn,s,t,kind,res,block).mean(axis=1)
        out.append(a)
    return np.concatenate(out)
def partition(P,N,center,half,g=2,guard=True,block=False):
    # All authored boundaries mapped into common source-slope coordinates; correlated layers.
    # For unknown geometry, refuse rather than assume visibility. This study's block flag is known.
    out=[];work=[];refuse=0
    gn,gw=np.polynomial.legendre.leggauss(g)
    for p,n in zip(P,N):
        if block and p[2]<2.65:
            # Bounding test: opaque blocker intersects any slope in rectangular cone => route to dense reference.
            d=2.65-p[2]
            xa,xb=p[0]+d*(np.array([center[0]-half[0],center[0]+half[0]]))
            ya,yb=p[1]+d*(np.array([center[1]-half[1],center[1]+half[1]]))
            if xa<.49 and xb>.21 and ya<2.1 and yb>.20:
                val=grid(p[None,:],n[None,:],center,half,64,"exact",block=True)[0]
                out.append(val);work.append(4096);refuse+=1;continue
        S=[center[0]-half[0],center[0]+half[0]];T=[center[1]-half[1],center[1]+half[1]]
        for z,X,Y,_ in PANES:
            d=z-p[2]
            if d<=1e-10:continue
            xx=(X-p[0])/d;yy=(Y-p[1])/d
            S.extend(xx[(xx>S[0])&(xx<S[1])]);T.extend(yy[(yy>T[0])&(yy<T[1])])
        S=np.unique(S);T=np.unique(T)
        m=(S[:-1]+S[1:])*.5;dx=(S[1:]-S[:-1])*.5
        k=(T[:-1]+T[1:])*.5;dy=(T[1:]-T[:-1])*.5
        sx=(m[:,None]+dx[:,None]*gn).ravel();sy=(k[:,None]+dy[:,None]*gn).ravel()
        wx=(dx[:,None]*gw).ravel();wy=(dy[:,None]*gw).ravel()
        s,t=np.meshgrid(sx,sy);w=np.outer(wy,wx).ravel()/(4*half[0]*half[1])
        v=sample(p[None,:],n[None,:],s.ravel()[None,:],t.ravel()[None,:],block=block)[0]
        out.append((v*w[:,None]).sum(axis=0));work.append(len(w))
    return np.asarray(out),np.asarray(work),refuse
def certificate(P,N,C,A):
    # Positive interval enclosure of direct RGB over every exact constant-pane cell.
    lower=[];upper=[]
    for p,n in zip(P,N):
        S=[C[0]-A[0],C[0]+A[0]];T=[C[1]-A[1],C[1]+A[1]]
        for z,X,Y,_ in PANES:
            d=z-p[2]
            if d<=1e-10:continue
            xx=(X-p[0])/d;yy=(Y-p[1])/d
            S.extend(xx[(xx>S[0])&(xx<S[1])]);T.extend(yy[(yy>T[0])&(yy<T[1])])
        S=np.unique(S);T=np.unique(T);lo=np.zeros(3);hi=np.zeros(3)
        for a,b in zip(S[:-1],S[1:]):
            for c,d in zip(T[:-1],T[1:]):
                sm=(a+b)/2;tm=(c+d)/2
                # q ranges exactly for an axis-aligned slope rectangle.
                q0=np.sqrt(1+np.clip(0,a,b)**2+np.clip(0,c,d)**2)
                q1=np.sqrt(1+max(a*a,b*b)+max(c*c,d*d))
                ns=[n[0]*a,n[0]*b];nt=[n[1]*c,n[1]*d]
                w0=max(0,min(ns)+min(nt)+n[2])/q1
                w1=max(0,max(ns)+max(nt)+n[2])/q0
                v=np.ones(3)
                for pane in PANES:
                    z=pane[0]-p[2]
                    if z>1e-10:v*=lookup(pane,np.asarray(p[0]+z*sm),np.asarray(p[1]+z*tm))
                area=(b-a)*(d-c)/(4*A[0]*A[1])
                lo+=area*w0*v**q1;hi+=area*w1*v**q0
        lower.append(lo);upper.append(hi)
    return np.asarray(lower),np.asarray(upper)
def view(frame):
    eye=np.array([.55,2.55,-5.75]) if frame==0 else np.array([2.35,2.55,-3.3])
    target=np.array([0,1.35,2.05]) if frame==0 else np.array([-.45,.85,2.3])
    f=target-eye;f/=np.linalg.norm(f);r=np.cross(f,[0,1,0]);r/=np.linalg.norm(r);u=np.cross(r,f)
    X,Y=np.meshgrid((2*(np.arange(W)+.5)/W-1)*.45*W/H,(1-2*(np.arange(H)+.5)/H)*.45)
    D=f+X[...,None]*r+Y[...,None]*u;D/=np.linalg.norm(D,axis=-1)[...,None]
    # Interior planes: floor, back window wall, side walls. Closed camera-facing wall absent.
    d=D.reshape(-1,3);depth=np.full(len(d),np.inf);normal=np.zeros_like(d);kind=np.full(len(d),-1)
    for k,axis,z,n in [(0,1,0,[0,1,0]),(1,2,4,[0,0,-1]),(2,0,-4,[1,0,0]),(3,0,4,[-1,0,0]),(4,1,4.1,[0,-1,0])]:
        t=(z-eye[axis])/np.where(abs(d[:,axis])>1e-12,d[:,axis],1e-12);p=eye+t[:,None]*d
        ok=(t>0)&(t<depth)&(abs(p[:,0])<=4+1e-8)&(p[:,1]>=-1e-8)&(p[:,1]<=4.1+1e-8)&(p[:,2]<=4+1e-8)&(p[:,2]>=-6-1e-8)
        depth[ok]=t[ok];normal[ok]=n;kind[ok]=k
    P=eye+np.where(np.isfinite(depth),depth,0)[:,None]*d
    return P,normal,kind
def shade(P,N,k,light):
    # Same decorative scene/camera across arms. Uniform matte surface reflectance, modest ambient.
    tile=(np.floor((P[:,0]+4)*1.5)+np.floor((P[:,2]+6)*1.5))%2
    floor=np.where(tile[:,None]>0,np.array([.60,.51,.39]),np.array([.73,.65,.53]))
    seam=(np.minimum(np.mod((P[:,0]+4)*1.5,1),1-np.mod((P[:,0]+4)*1.5,1))<.021)|(np.minimum(np.mod((P[:,2]+6)*1.5,1),1-np.mod((P[:,2]+6)*1.5,1))<.021)
    floor[seam]*=.47
    wall=np.tile([.52,.46,.37],(len(P),1));joint=np.mod(P[:,1]*2.1,1)<.026
    wall[joint]*=.64
    base=np.where((k==0)[:,None],floor,wall)
    rgb=base*(.13+2.4*light)
    # Displayed window color only, fixed illustrative backlit panel RGB across ALL arms.
    B=k==1;T=lookup(PANES[0],P[:,0],P[:,1]);glass=B&np.any(T>0,axis=1)
    rgb[glass]=1.65*T[glass]**.82+.035
    rgb[k<0]=[.035,.045,.06]
    a=rgb/(1+rgb);a=np.where(a<=.0031308,12.92*a,1.055*a**(1/2.4)-.055)
    return np.uint8(np.clip(np.rint(a*255),0,255)).reshape(H,W,3)
def metrics(a,b):
    e=a-b;return {"rms":float(np.sqrt(np.mean(e*e))),"mae":float(np.mean(abs(e))),"max":float(np.max(abs(e)))}
def scene(frame,full=True):
    C=(.08+frame*.15,.94-frame*.08);A=(.052,.052)
    P,N,k=view(frame);mask=(k>=0)&(k!=1)&(P[:,2]<3.99999)
    PP,NN=P[mask],N[mask]
    # Exact partition quadrature versus separate dense regular rays, no fitted references.
    result={};imgs={};works={}
    primary,work,_=partition(PP,NN,C,A,2)
    ref=grid(PP,NN,C,A,64)
    methods={"opaque":np.zeros_like(ref),"clear":grid(PP,NN,C,A,8,"clear"),"map8":grid(PP,NN,C,A,8,"map",512),"direct8":grid(PP,NN,C,A,8),"map16":grid(PP,NN,C,A,16,"map",512),"separate":grid(PP,NN,C,A,16,"separate"),"joint":primary,"ray64":ref}
    for name,data in methods.items():
        result[name]=metrics(data,ref);l=np.zeros_like(P);l[mask]=data
        imgs[name]=shade(P,N,k,l)
    result["work"]={"min":int(work.min()),"mean":float(work.mean()),"max":int(work.max()),"p95":float(np.quantile(work,.95)),"queries":len(work)}
    result["image"]={name:metrics(im.astype(float),imgs["ray64"].astype(float)) for name,im in imgs.items()}
    # Independent dense quadrature convergence / exact partition high order on disjoint receiver sample.
    rng=np.random.default_rng(914+frame);ids=rng.choice(len(PP),min(384,len(PP)),replace=False)
    q8,_,_=partition(PP[ids],NN[ids],C,A,8)
    result["convergence"]={"joint_vs_q8":metrics(primary[ids],q8),"ray64_vs_q8":metrics(ref[ids],q8),"ray128_vs_q8":metrics(grid(PP[ids],NN[ids],C,A,128),q8),"ray16_vs_q8":metrics(grid(PP[ids],NN[ids],C,A,16),q8),"map1024_16_vs_q8":metrics(grid(PP[ids],NN[ids],C,A,16,"map",1024),q8)}
    lo,hi=certificate(PP[ids],NN[ids],C,A)
    result["certificate"]={"channels":int(q8.size),"violations":int(np.sum((q8<lo-1e-10)|(q8>hi+1e-10))),"joint_violations":int(np.sum((primary[ids]<lo-1e-10)|(primary[ids]>hi+1e-10))),"max_width":float(np.max(hi-lo)),"mean_width":float(np.mean(hi-lo))}
    if frame==0:
        # Refusal and additive optical-depth correlation controls with a previously undeclared blocker.
        block_ref=grid(PP[ids],NN[ids],C,A,64,block=True)
        blk,_,nr=partition(PP[ids],NN[ids],C,A,2,block=True)
        result["blocker"]={"unregistered_wrong":metrics(primary[ids],block_ref),"guarded":metrics(blk,block_ref),"refused":nr}
    return result,imgs
def montage(imgs,path):
    modes=["opaque","clear","map8","joint","separate","ray64"]
    labels=["OPAQUE SHADOW","CLEAR GLASS SHADOW","COLORED MAP - 8x8","JOINT EXACT-CELL QUADRATURE","SEPARATE FILTER - WRONG","DENSE 64x64 RAYS"]
    im=Image.new("RGB",(W*3,(H+24)*2),(22,22,26));d=ImageDraw.Draw(im)
    for i,(name,label) in enumerate(zip(modes,labels)):
        x,y=i%3*W,i//3*(H+24)
        d.text((x+5,y+6),label,fill=(240,240,240),font=ImageFont.load_default())
        im.paste(Image.fromarray(imgs[name]),(x,y+24))
    im.save(path,compress_level=9)
if __name__=="__main__":
    frames=[int(x) for x in sys.argv[2:]] or [0,1]
    result={}
    for f in frames:
        t0=time.monotonic();r,im=scene(f);result[str(f)]=r;montage(im,OUT/("window-"+str(f)+".png"))
        (OUT/"results.json").write_text(json.dumps(result,indent=2))
        print("FRAME",f,"seconds",time.monotonic()-t0, json.dumps(r),flush=True)
