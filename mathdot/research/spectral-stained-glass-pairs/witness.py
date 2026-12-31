# CPU spectral pair transport witness; official licensed CIE observer, all light/absorption synthetic.
import sys,json,importlib.util,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import spectral as s
OUT=Path(sys.argv[2]);OUT.mkdir(exist_ok=True)
# Prior geometry only, exact original source from stained-glass branch. Its import expects sys.argv[1] output.
a0=sys.argv[:];sys.argv[1]=str(OUT)
spec=importlib.util.spec_from_file_location("glass_reference",sys.argv[3]);glass=importlib.util.module_from_spec(spec);spec.loader.exec_module(glass);sys.argv=a0
W,H=glass.W,glass.H
def metric(a,b):
    d=a-b
    return {"rms":float(np.sqrt(np.mean(d*d))),"max":float(np.max(abs(d))),"relative_L2":float(np.linalg.norm(d)/max(1e-15,np.linalg.norm(b)))}
def pair_query():
    rng=np.random.default_rng(824)
    n=6000;a=rng.integers(0,10,n);b=rng.integers(0,10,n)
    q=rng.uniform(1,2.4,n);m=rng.uniform(1,8,n)
    # Explicit endpoint/clear/one-layer and strongly overlapping cases.
    a[:30]=np.repeat([0,1,3,4,5],6);b[:30]=np.tile([0,2,3,5,7,9],5);q[:30]=np.tile([1,1.4,2.4],10);m[:30]=np.tile([1,3,8,1,3,8],5)
    p=s.INDEX[a,b];ref=s.xyz_dense(p,q,m)
    results={"meta":s.metamer(),"cases":n,"methods":{}}
    for name,v in [("native_RGB",s.native_rgb(a,b,q,m)),("source_oracle_RGB",s.native_rgb(a,b,q,m,True)),("oracle_XYZ_product",s.xyz_product(a,b,q,m))]:
        results["methods"][name]={"XYZ":metric(v,ref),"RGB":metric(s.rgb(v),s.rgb(ref))}
    for nband in [3,9,15,31]:
        for mode in ["bands","gauss"]:
            v=s.bands(nband,mode)(p,q,m);results["methods"][mode+str(nband)]={"XYZ":metric(v,ref),"RGB":metric(s.rgb(v),s.rgb(ref))}
    tabs={}
    for n in [9,17,33]:
        tab,dq,dm=s.table(n);raw=s.lookup(tab,p,q,m);half=s.lookup(tab.astype(np.float16),p,q,m)
        B,Q=s.enclosure(tab,dq,dm,p,q,m);err=raw-ref
        results["methods"]["LUT"+str(n)]={"XYZ":metric(half,ref),"RGB":metric(s.rgb(half),s.rgb(ref)),"raw":metric(raw,ref),"bytes_RGB16F":int(tab.size*2),"bound_max":float(np.max(B+Q)),"bound_mean":float(np.mean(B+Q)),"raw_under":int(np.count_nonzero(err< -1e-12)),"raw_over_bound":int(np.count_nonzero(err>B+1e-12)),"half_bound_violations":int(np.count_nonzero(abs(half-ref)>B+Q+1e-12)),"at_budget_.001_channels":int(np.count_nonzero(B+Q<=.001))}
        tabs[n]=tab.astype(np.float16)
    return results,tabs
# Map prior author RGB identities explicitly to synthetic spectral material IDs, not reconstruction.
COL=np.vstack(([1,1,1],glass.COLORS,[[.35,.78,.92],[.92,.54,.46],[.2,.3,.65]]))
def ids(v):
    a=np.asarray(v);d=np.max(abs(a[...,None,:]-COL),axis=-1);k=np.argmin(d,axis=-1)
    ok=np.min(d,axis=-1)<1e-9
    return np.where(ok,k,-1)
def geometry(P,N,C,A):
    gn,gw=np.polynomial.legendre.leggauss(2)
    pairs=[];qall=[];weights=[];ind=[]
    for i,(p,n) in enumerate(zip(P,N)):
        S=[C[0]-A[0],C[0]+A[0]];T=[C[1]-A[1],C[1]+A[1]]
        for z,X,Y,_ in glass.PANES:
            d=z-p[2]
            if d<=1e-10:continue
            xx=(X-p[0])/d;yy=(Y-p[1])/d
            S.extend(xx[(xx>S[0])&(xx<S[1])]);T.extend(yy[(yy>T[0])&(yy<T[1])])
        S=np.unique(S);T=np.unique(T)
        m=(S[:-1]+S[1:])*.5;dx=(S[1:]-S[:-1])*.5
        k=(T[:-1]+T[1:])*.5;dy=(T[1:]-T[:-1])*.5
        sx=(m[:,None]+dx[:,None]*gn).ravel();sy=(k[:,None]+dy[:,None]*gn).ravel()
        wx=(dx[:,None]*gw).ravel();wy=(dy[:,None]*gw).ravel()
        u,v=np.meshgrid(sx,sy);u=u.ravel();v=v.ravel();w=np.outer(wy,wx).ravel()/(4*A[0]*A[1])
        q=np.sqrt(1+u*u+v*v)
        w*=np.maximum(0,n[0]*u+n[1]*v+n[2])/q
        K=[]
        for pane in glass.PANES:
            d=pane[0]-p[2];K.append(ids(glass.lookup(pane,p[0]+d*u,p[1]+d*v)) if d>1e-10 else np.zeros(len(u),int))
        ok=(K[0]>=0)&(K[1]>=0)&(w>0)
        if not np.any(ok):continue
        pairs.extend(s.INDEX[K[0][ok],K[1][ok]]);qall.extend(q[ok]);weights.extend(w[ok]);ind.extend([i]*np.sum(ok))
    return np.array(pairs,int),np.array(qall),np.array(weights),np.array(ind,int)
def fine_lut(m,n=2049):
    q=np.linspace(1,2.4,n);a=[]
    for i,t in enumerate(s.PT):
        e=np.exp(-q[:,None]*t-m*s.K);a.append(e@s.W)
    tab=np.asarray(a)
    # Per-channel q interpolation upper error bound over actual q-domain.
    der=np.array([((np.exp(-t-m*s.K)*t*t)@s.W) for t in s.PT])
    return tab,float(np.max(der)*(1.4/(n-1))**2/8)
def fine_sample(tab,p,q):
    n=tab.shape[1];u=(q-1)/1.4*(n-1);i=np.minimum(n-2,np.floor(u).astype(int));f=u-i
    return (1-f[:,None])*tab[p,i]+f[:,None]*tab[p,i+1]
def accum(A,w,ind,n):
    return np.stack([np.bincount(ind,weights=A[:,c]*w,minlength=n) for c in range(3)],axis=1)
def image(P,K,xyz,m):
    # Spectrally neutral matte stone receiver; same scalar reflectance across modes.
    tile=(np.floor((P[:,0]+4)*1.5)+np.floor((P[:,2]+6)*1.5))%2
    base=np.where(K==0,np.where(tile>0,.56,.72),.46)
    seam=(np.minimum(np.mod((P[:,0]+4)*1.5,1),1-np.mod((P[:,0]+4)*1.5,1))<.021)|(np.minimum(np.mod((P[:,2]+6)*1.5,1),1-np.mod((P[:,2]+6)*1.5,1))<.021)
    base[(K==0)&seam]*=.47
    base[(K!=0)&(np.mod(P[:,1]*2.1,1)<.026)]*=.64
    # Direct transmitted color, neutral ambient held fixed. RGB gamut clipping only for display.
    x=base[:,None]*(.07+2.3*s.rgb(xyz))
    # Illustrative window back lighting from same authored single spectrum/source, fixed across arms.
    id0=ids(glass.lookup(glass.PANES[0],P[:,0],P[:,1]));gl=(K==1)&(id0>=0)
    if np.any(gl):
        wid=id0[gl];zz=s.one_xyz(wid,np.ones(len(wid)),np.full(len(wid),m))
        x[gl]=1.65*s.rgb(zz)+.03
    x[K<0]=[.035,.045,.06];x=np.maximum(x,0)
    v=x/(1+x);v=np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)
    return np.uint8(np.clip(np.rint(v*255),0,255)).reshape(H,W,3)
def scene(mode,tabs):
    P,N,K=glass.view(1 if mode=="noon" else 0)
    # Synthetic directional source: noon higher elevation and relatively neutral direct light, low sun warm and shallow.
    C=(.09,.94) if mode=="noon" else (.30,.26);A=(.025,.025)
    m=1.48 if mode=="noon" else 4.15
    mask=(K>=0)&(K!=1)&(P[:,2]<3.99999)
    p,q,w,ind=geometry(P[mask],N[mask],C,A);n=np.count_nonzero(mask)
    pair=np.asarray(s.PAIRS)[p];a,b=pair[:,0],pair[:,1];mm=np.full(len(p),m)
    tab,bound=fine_lut(m)
    dense=fine_sample(tab,p,q);ref=accum(dense,w,ind,n)
    inc=s.rgb(fine_sample(tab,np.zeros(len(p),int),q))
    # source-conditioned RGB oracle and native fixed-noon RGB plate colors
    den=np.maximum(inc,1e-10)
    R1=np.clip(s.rgb(fine_sample(tab,s.INDEX[0,a],q))/den,0,1)
    R2=np.clip(s.rgb(fine_sample(tab,s.INDEX[0,b],q))/den,0,1)
    oracle=s.xyz(np.maximum(inc,0)*R1*R2)
    noon=np.full(10,1.4);u=np.ones(10);I=s.rgb(s.one_xyz(np.zeros(10,int),u,noon))
    v1=np.clip(s.rgb(s.one_xyz(np.arange(10),u,noon))/np.maximum(I,1e-10),0,1)
    native=s.xyz(np.maximum(inc,0)*(v1[a]*v1[b])**q[:,None])
    methods={"native_RGB":native,"oracle_RGB":oracle,"bands9":s.bands(9,"bands")(p,q,mm),"bands15":s.bands(15,"bands")(p,q,mm),"LUT17":s.lookup(tabs[17],p,q,mm),"LUT33":s.lookup(tabs[33],p,q,mm),"dense471":dense}
    result={"nodes":len(q),"receivers":int(n),"source_airmass":m,"q_interp_one_channel_bound":bound,"geometry":"exact rectangular footprint partition, 2x2 positive nodes per cell"}
    imgs={};im_ref=None
    for k,v in methods.items():
        x=accum(v,w,ind,n);result[k]={"XYZ":metric(x,ref),"RGB":metric(s.rgb(x),s.rgb(ref))}
        z=np.zeros_like(P);z[mask]=x;imgs[k]=image(P,K,z,m)
    for k,v in imgs.items():result[k]["image"]=metric(v.astype(float),imgs["dense471"].astype(float))
    return result,imgs
def montage(imgs,path):
    keys=["native_RGB","oracle_RGB","bands9","bands15","LUT17","dense471"]
    labels=["ORDINARY RGB PRODUCT","SOURCE-ORACLE RGB PRODUCT","9 POSITIVE SPECTRAL BANDS","15 POSITIVE SPECTRAL BANDS","PAIR LUT 17x17 HALF","DENSE 471 WAVELENGTHS"]
    im=Image.new("RGB",(W*3,(H+24)*2),(22,22,26));d=ImageDraw.Draw(im)
    for i,(k,l) in enumerate(zip(keys,labels)):
        x,y=i%3*W,i//3*(H+24);d.text((x+5,y+6),l,font=ImageFont.load_default(),fill=(245,245,245));im.paste(Image.fromarray(imgs[k]),(x,y+24))
    im.save(path,compress_level=9)
if __name__=="__main__":
    t=time.monotonic();res,tabs=pair_query();(OUT/"queries.json").write_text(json.dumps(res,indent=2));print("QUERY",time.monotonic()-t,json.dumps(res),flush=True)
    for mode in ["noon","dawn"]:
        t=time.monotonic();r,i=scene(mode,tabs);montage(i,OUT/("spectral-"+mode+".png"))
        (OUT/("scene-"+mode+".json")).write_text(json.dumps(r,indent=2));print("SCENE",mode,time.monotonic()-t,json.dumps(r),flush=True)
