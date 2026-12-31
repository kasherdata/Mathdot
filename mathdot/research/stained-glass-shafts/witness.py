# Original CPU rendering of authored colored haze shafts; import exact prior window fixture by path.
import ctypes as C, importlib.util, json, sys, time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from numpy.ctypeslib import ndpointer
HERE=Path(__file__).resolve().parent
OUT=Path(sys.argv[1]);OUT.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location("glass_reference",sys.argv[2])
glass=importlib.util.module_from_spec(spec);spec.loader.exec_module(glass)
W,H=glass.W,glass.H
lib=C.CDLL(str(HERE/"line_integral.so"))
ptr=ndpointer(dtype=np.float64,flags="C_CONTIGUOUS")
lib.reset_panes.argtypes=[]
lib.add_pane.argtypes=[C.c_double,C.c_int,C.c_int,ptr,ptr,ptr]
lib.render.argtypes=[C.c_int,ptr,ptr,ptr,ptr,C.c_int,C.c_int,C.c_int,C.c_double,C.c_double,C.c_double,C.c_double,C.c_double,C.c_double,C.c_double,C.c_int,ptr,ptr,ptr]
for z,x,y,t in glass.PANES:
    lib.add_pane(z,len(x),len(y),np.ascontiguousarray(x,float),np.ascontiguousarray(y,float),np.ascontiguousarray(t,float))
def camera(frame):
    P,N,K=glass.view(frame)
    O=np.array([.55,2.55,-5.75]) if frame==0 else np.array([2.35,2.55,-3.3])
    D=P-O;L=np.linalg.norm(D,axis=1)
    D/=np.maximum(L[:,None],1e-12)
    if np.any(L==0):
        # No-surface rays excluded from physical comparison; use positive finite stub only for ABI.
        D[L==0]=[0.,0.,1.];L[L==0]=1e-8
    return O,D,L,N,P,K
def run(O,D,L,N,center,half,res,steps,kind,st,ss,g,block=False):
    D=np.ascontiguousarray(D,float);N=np.ascontiguousarray(N,float);L=np.ascontiguousarray(L,float)
    out=np.zeros_like(D);surface=np.zeros_like(D);work=np.zeros(len(D))
    lib.render(len(D),np.ascontiguousarray(O,float),D,L,N,res,steps,kind,st,ss,g,*center,*half,int(block),out,surface,work)
    return out,surface,work
def metric(a,b):
    e=a-b;return {"rms":float(np.sqrt(np.mean(e*e))),"mae":float(np.mean(abs(e))),"max":float(np.max(abs(e)))}
def surface_rgb(P,K,surf,light=2.4,ambient=.13):
    tile=(np.floor((P[:,0]+4)*1.5)+np.floor((P[:,2]+6)*1.5))%2
    floor=np.where(tile[:,None]>0,np.array([.60,.51,.39]),np.array([.73,.65,.53]))
    seam=(np.minimum(np.mod((P[:,0]+4)*1.5,1),1-np.mod((P[:,0]+4)*1.5,1))<.021)|(np.minimum(np.mod((P[:,2]+6)*1.5,1),1-np.mod((P[:,2]+6)*1.5,1))<.021)
    floor[seam]*=.47
    wall=np.tile([.52,.46,.37],(len(P),1));joint=np.mod(P[:,1]*2.1,1)<.026;wall[joint]*=.64
    base=np.where((K==0)[:,None],floor,wall)
    S=surf.copy();S[K==1]=0;S[K<0]=0
    rgb=base*(ambient+light*S)
    T=glass.lookup(glass.PANES[0],P[:,0],P[:,1]);gl=(K==1)&np.any(T>0,axis=1)
    rgb[gl]=1.65*T[gl]**.82+.035
    rgb[K<0]=[.035,.045,.06]
    return rgb
def display(linear):
    a=linear/(1+linear);a=np.where(a<=.0031308,12.92*a,1.055*a**(1/2.4)-.055)
    return np.uint8(np.clip(np.rint(a*255),0,255)).reshape(H,W,3)
def montage(imgs,path):
    modes=["no_haze","uniform","white","march16","analytic","reference"]
    labels=["NO HAZE","UNIFORM HAZE","WHITE SHAFTS","COLORED MARCH 8x8 - 16","JOINT ANALYTIC 8x8","DENSE 24x24 EXACT SEGMENTS"]
    im=Image.new("RGB",(W*3,(H+24)*2),(22,22,26));d=ImageDraw.Draw(im);f=ImageFont.load_default()
    for i,(name,label) in enumerate(zip(modes,labels)):
        x,y=i%3*W,i//3*(H+24);d.text((x+5,y+6),label,fill=(240,240,240),font=f)
        im.paste(Image.fromarray(imgs[name]),(x,y+24))
    im.save(path,compress_level=9)
def scene(frame):
    O,D,L,N,P,K=camera(frame);center=(.08+frame*.15,.94-frame*.08);half=(.052,.052)
    st=.065;ss=.052;g=.55;source=2.4*np.pi
    ref,srf,work=run(O,D,L,N,center,half,24,0,0,st,ss,g)
    surf=surface_rgb(P,K,srf)*np.exp(-st*L[:,None])
    # Same surface term across all haze variants to isolate actual scattering.
    _,clear_srf,_=run(O,D,L,N,center,half,24,0,3,0.,0.,g)
    methods={"uniform":(8,0,3),"white":(8,0,2),"march16":(8,16,0),"march32":(8,32,0),"analytic":(8,0,0),"analytic12":(12,0,0)}
    rows={};imgs={"no_haze":display(surface_rgb(P,K,clear_srf)),"reference":display(surf+source*ref)}
    # Brighter sun with physically consistent direct and volume power, darker ambient room.
    bs=6.8*np.pi;bsurf=surface_rgb(P,K,srf,6.8,.05)*np.exp(-st*L[:,None])
    bright={"no_haze":display(surface_rgb(P,K,clear_srf,6.8,.05)),"reference":display(bsurf+bs*ref)}
    for name,(n,steps,kind) in methods.items():
        a,b,w=run(O,D,L,N,center,half,n,steps,kind,st,ss,g)
        im=display(surf+source*a);imgs[name]=im
        bright[name]=display(bsurf+bs*a)
        rows[name]={"linear":metric(a,ref),"display":metric(im.astype(float),imgs["reference"].astype(float)),"work_mean":float(w.mean()),"work_p95":float(np.quantile(w,.95)),"work_max":int(w.max())}
        rows[name]["bright_display"]=metric(bright[name].astype(float),bright["reference"].astype(float))
        if name=="analytic":candidate=a
    rows["reference_work"]={"mean":float(work.mean()),"p95":float(np.quantile(work,.95)),"max":int(work.max())}
    # Actual independent tiny-step path verification at same angular sample directions.
    rng=np.random.default_rng(709+frame);ids=rng.choice(len(D),min(192,len(D)),replace=False)
    r8,_,_=run(O,D[ids],L[ids],N[ids],center,half,8,0,0,st,ss,g)
    m128,_,_=run(O,D[ids],L[ids],N[ids],center,half,8,128,0,st,ss,g)
    m512,_,_=run(O,D[ids],L[ids],N[ids],center,half,8,512,0,st,ss,g)
    r48,_,_=run(O,D[ids],L[ids],N[ids],center,half,48,0,0,st,ss,g)
    rows["convergence"]={"analytic8_vs_march128_same_angles":metric(r8,m128),"analytic8_vs_march512_same_angles":metric(r8,m512),"dense24_vs48":metric(ref[ids],r48),"analytic8_vs48":metric(candidate[ids],r48)}
    # Additional opaque thin blocker absent from original window ownership. Show failure if ignored.
    br,_,_=run(O,D[ids],L[ids],N[ids],center,half,24,0,0,st,ss,g,True)
    ba,_,_=run(O,D[ids],L[ids],N[ids],center,half,8,0,0,st,ss,g,True)
    rows["blocker"]={"ignored_wrong":metric(candidate[ids],br),"known_extra_plane":metric(ba,br),"visibility_changed":int(np.sum(np.max(abs(br-ref[ids]),axis=1)>1e-5))}
    # Same model thick-medium diagnostic only; no multiple-scatter ground truth.
    thick,_,_=run(O,D[ids],L[ids],N[ids],center,half,24,0,0,.50,.46,.55)
    rows["thick"]={"sigma_t":.50,"albedo":.92,"camera_tau_p95":float(np.quantile(.50*L[ids],.95)),"single_scatter_max":float(thick.max()),"status":"REFUSE physical realism claim; multiple scattering omitted"}
    rows["thin"]={"sigma_t":st,"albedo":ss/st,"camera_tau_p95":float(np.quantile(st*L,.95)),"source":source,"g":g}
    return rows,imgs,bright
if __name__=="__main__":
    for f in [int(x) for x in sys.argv[3:]] or [0,1]:
        t=time.monotonic();r,i,b=scene(f);montage(i,OUT/("shafts-"+str(f)+".png"));montage(b,OUT/("shafts-bright-"+str(f)+".png"))
        (OUT/("results-"+str(f)+".json")).write_text(json.dumps(r,indent=2))
        print("FRAME",f,"seconds",time.monotonic()-t,json.dumps(r),flush=True)
