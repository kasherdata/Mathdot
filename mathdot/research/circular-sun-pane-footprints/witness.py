# Original CPU circular angular illumination on authored stained-glass grid.
import ctypes as C,importlib.util,math,sys,json,time
from pathlib import Path
import numpy as np
from numpy.ctypeslib import ndpointer
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=Path(sys.argv[1]);OUT.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location("glass_reference",sys.argv[2]);glass=importlib.util.module_from_spec(spec);spec.loader.exec_module(glass)
W,H=glass.W,glass.H
lib=C.CDLL(str(HERE/"disk.so"));ptr=ndpointer(dtype=np.float64,flags="C_CONTIGUOUS")
lib.reset_panes.argtypes=[];lib.add_pane.argtypes=[C.c_double,C.c_int,C.c_int,ptr,ptr,ptr]
lib.render.argtypes=[C.c_int,ptr,ptr,C.c_double,C.c_double,C.c_double,C.c_int,C.c_double,C.c_int,ptr,ptr,ptr,ptr]
lib.disk_moments.argtypes=[C.c_int,ptr,ptr]
for z,x,y,t in glass.PANES:lib.add_pane(z,len(x),len(y),np.ascontiguousarray(x,float),np.ascontiguousarray(y,float),np.ascontiguousarray(t,float))
def run(P,N,sx,sy,alpha,ns,rot=0.,block=False,match=None):
    P=np.ascontiguousarray(P,float);N=np.ascontiguousarray(N,float);o=np.zeros_like(P);stats=np.zeros((len(P),4));bound=np.zeros_like(P)
    ma=np.zeros(len(P)) if match is None else np.ascontiguousarray(match,float)
    lib.render(len(P),P,N,sx,sy,np.deg2rad(alpha),ns,rot,int(block),ma,o,stats,bound)
    return o,stats,bound
def metric(a,b):
    e=a-b;return {"rms":float(np.sqrt(np.mean(e*e))),"mae":float(np.mean(abs(e))),"max":float(np.max(abs(e)))}
def view(frame,block):
    P,N,k=glass.view(frame)
    if block:
        O=np.array([.55,2.55,-5.75]) if frame==0 else np.array([2.35,2.55,-3.3])
        D=P-O;t=(2.65-O[2])/np.where(abs(D[:,2])>1e-10,D[:,2],1e-10)
        Q=O+t[:,None]*D
        hit=(t>0)&(t<1)&(Q[:,0]>-.6)&(Q[:,0]<.9)&(Q[:,1]>.2)&(Q[:,1]<3.4)
        P[hit]=Q[hit];N[hit]=[0,0,-1];k[hit]=5
    return P,N,k
def scene(frame,alpha,block):
    sx,sy=.08+frame*.15,.94-frame*.08
    P,N,k=view(frame,block);mask=(k>=0)&(k!=1)&(P[:,2]<3.99999)
    PP,NN=P[mask],N[mask]
    A,st,B=run(PP,NN,sx,sy,alpha,0,block=block)
    ref,_,_=run(PP,NN,sx,sy,alpha,4096,.137,block)
    plans={"center":1,"strat4":4,"strat16":16,"strat64":64,"matched":-1}
    R={};imgs={}
    def put(name,a):
        R[name]=metric(a,ref);L=np.zeros_like(P);L[mask]=a;im=glass.shade(P,N,k,L)
        # Visible blocker surface is actual camera geometry; render matte dark grey, not a hidden projection.
        im.reshape(-1,3)[k==5]=[48,47,44];imgs[name]=im
    for name,n in plans.items():
        v,_,_=run(PP,NN,sx,sy,alpha,n,.137,block,st[:,0]);put(name,v)
    put("analytic",A);put("dense",ref)
    R["image"]={name:metric(im.astype(float),imgs["dense"].astype(float)) for name,im in imgs.items()}
    R["work"]={"count":len(PP),"mean_cells":float(st[:,0].mean()),"p95_cells":float(np.quantile(st[:,0],.95)),"max_cells":int(st[:,0].max()),"mean_lines":float(st[:,1].mean()),"max_area_error":float(np.max(abs(st[:,2]-np.pi))),"refused":int(st[:,3].sum())}
    R["calculated_bound"]={"max":float(B.max()),"mean":float(B.mean()),"all_channels_le_.001":int(np.count_nonzero(B<=.001)),"channels":int(B.size)}
    # independent high sample reference on selected boundary-affected queries; dense difference is not exact bound violation.
    rng=np.random.default_rng(122+frame)
    cand=np.where(st[:,0]>1)[0];regular=np.where(st[:,0]==1)[0]
    ids=np.r_[rng.choice(cand,min(192,len(cand)),replace=False),rng.choice(regular,min(192,len(regular)),replace=False)]
    rhi,_,_=run(PP[ids],NN[ids],sx,sy,alpha,32768,.391,block)
    rhi2,_,_=run(PP[ids],NN[ids],sx,sy,alpha,32768,.739,block)
    R["convergence"]={"analytic_vs_high":metric(A[ids],rhi),"dense4096_vs_high":metric(ref[ids],rhi),"high_rotated":metric(rhi,rhi2),"within_calculated_bound_vs_sampled":int(np.count_nonzero(abs(A[ids]-rhi)<=B[ids])),"channels":int(rhi.size)}
    if block:
        ignore,_,_=run(PP[ids],NN[ids],sx,sy,alpha,0,block=False)
        R["blocker_negative"]={"ignored_vs_high":metric(ignore,rhi),"known_blocker_vs_high":metric(A[ids],rhi),"changed":int(np.sum(np.max(abs(ignore-A[ids]),axis=1)>1e-5))}
    return R,imgs
def montage(imgs,path,alpha):
    keys=["center","strat4","strat16","matched","analytic","dense"]
    labels=["CENTER ONE RAY","STRATIFIED 4","STRATIFIED 16","STRATIFIED MATCHED CELLS","TRUE DISK EXACT-CELL CENTROIDS","DENSE 4096 CAP RAYS"]
    im=Image.new("RGB",(W*3,(H+24)*2),(22,22,26));d=ImageDraw.Draw(im)
    for i,(x,l) in enumerate(zip(keys,labels)):
        px,py=i%3*W,i//3*(H+24);d.text((px+5,py+6),l,fill=(245,245,245),font=ImageFont.load_default());im.paste(Image.fromarray(imgs[x]),(px,py+24))
    im.save(path,compress_level=9)
def area_controls():
    rng=np.random.default_rng(391);p=[];q=[]
    for c in np.r_[np.linspace(-1.1,1.1,501),[-1,1,-1+1e-10,-1+1e-7,1-1e-7,1-1e-10]]:
        poly=np.array([[c,-2],[2,-2],[2,2],[c,2]],float);out=np.zeros(3)
        lib.disk_moments(len(poly),np.ascontiguousarray(poly),out)
        x=np.clip(c,-1,1);area=np.arccos(x)-x*np.sqrt(1-x*x);moment=2/3*(1-x*x)**1.5
        p.append(abs(out[0]-area));q.append(max(abs(out[1]-moment),abs(out[2])))
    z=np.zeros(3);lib.disk_moments(4,np.array([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]]),z)
    return {"cases":len(p),"max_area_error":float(max(p)),"max_moment_error":float(max(q)),"tangent_square_area":float(z[0]),"tangent_square_moment":z[1:].tolist()}
if __name__=="__main__":
    print("AREA",json.dumps(area_controls()),flush=True)
    for name,frame,alpha,block in [("sun",0,.25,False),("wide",1,3.,False),("blocker",1,.25,True)]:
        if len(sys.argv)>3 and name not in sys.argv[3:]:continue
        t=time.monotonic();r,i=scene(frame,alpha,block);montage(i,OUT/("cap-"+name+".png"),alpha)
        (OUT/("results-"+name+".json")).write_text(json.dumps(r,indent=2));print("SCENE",name,time.monotonic()-t,json.dumps(r),flush=True)
