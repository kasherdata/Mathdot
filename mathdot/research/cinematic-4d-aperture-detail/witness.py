"""Pure CPU synthetic 4D film/lens rendering of authored planar cutouts.
No hidden-color invention; each layer function is known scene geometry.
"""
import numpy as np
from scipy.stats import qmc
from scipy.ndimage import map_coordinates, maximum_filter
import json,sys,io,base64,hashlib
from PIL import Image, ImageDraw
W,H=256,192
Y,X=np.mgrid[:H,:W]; X=X.astype(np.float32)+.5;Y=Y.astype(np.float32)+.5
# Coordinates are film pixel units; focus z=4, near=2.65, far=9.
# Signed shifts (world projected to film) use one common physical circular aperture.
ZF=4.; R=38.
K=np.array([R*(ZF/2.65-1),0.,R*(ZF/9.-1)],dtype=np.float32)
def rgb(r,g,b):return np.array([r,g,b],np.float32)
def layer(i,x,y,t):
    # Each plane has independent authored geometry and linear HDR shading.
    if i==0:
        x=x-9*np.sin(t*.31);y=y-3*np.sin(t*.27)
        # Near filigree curtain: thin folded arcs and drooping chain.
        u=x-22.;v=y-101.
        h=(np.sqrt((u*.87)**2+(v+12)**2)-48)
        h2=np.sqrt((u*.88)**2+(v-14)**2)-33
        bars=(np.abs(h)<1.15)&(x<84)&(y<152)
        bars|=(np.abs(h2)<.85)&(x<80)&(y>42)
        xx=x-29-8*np.sin(y*.055);bars|=(np.abs(xx)<.85)&(y>18)&(y<173)
        # Separate beads on oscillatory chain.
        cy=np.round((y-18)/12)*12+18
        cx=29+8*np.sin(cy*.055)
        d2=(x-cx)**2+(y-cy)**2
        beads=(d2<3.6**2)&(cy>20)&(cy<174)
        mask=bars|beads
        spec=np.exp(-((x-cx+1.3)**2+(y-cy+1.0)**2)/2.5)
        col=rgb(.36,.16,.035)+spec[...,None]*rgb(6.2,3.8,.8)
        col=col+(.15+.1*np.sin(y*.23))[...,None]*rgb(.7,.34,.07)
        return mask,col
    if i==1:
        # In-focus enamel medallion, real authored silhouette and subpixel grooves.
        u=x-(128+2*np.sin(t*.23));v=y-(91+1.1*np.sin(t*.37))
        r=np.sqrt(u*u+v*v);a=np.arctan2(v,u)
        core=r<48; inner=r<42; ring=(r>=42)&core
        relief=np.sin(.62*r+3*np.sin(9*a))*.5+.5
        weave=.5+.5*np.sin(1.8*u+5*np.sin(v*.09))*np.sin(1.65*v)
        face=rgb(.045,.23,.31)+relief[...,None]*rgb(.06,.19,.18)+weave[...,None]*rgb(.035,.055,.06)
        gold=rgb(.7,.32,.045)+(0.5+0.5*np.cos(37*a))[...,None]*rgb(1.7,.75,.19)
        col=np.where(ring[...,None],gold,face)
        # Gold vine grooves and inset jewel lines.
        vine=(np.abs(np.sin(6*a+.12*r))<.065)&(r>11)&(r<41)
        circ=(np.abs(r-19)<.38)|(np.abs(r-34)<.35)
        col=np.where((vine|circ)[...,None],gold,col)
        gem=r<10
        gemc=rgb(.42,.015,.038)+np.exp(-((u+3)**2+(v+4)**2)/8)[...,None]*rgb(6,1.4,1.4)
        col=np.where(gem[...,None],gemc,col)
        # Sharp fine hanging chain and ornate outline wires, separate from focus disk.
        theta=np.round((a+np.pi)/(2*np.pi/42))*(2*np.pi/42)-np.pi
        d2=(u-51*np.cos(theta))**2+(v-51*np.sin(theta))**2
        bead=d2<1.55**2
        fine=(np.abs(r-53.6)<.38)
        drops=(v>37)&(v<74)&(np.abs(u-12*np.sin(v*.15))<.48)
        drop=(u-12*np.sin(74*.15))**2+(v-74)**2<2.6**2
        mask=core|bead|fine|drops|drop
        shine=np.exp(-((u-51*np.cos(theta)+.6)**2+(v-51*np.sin(theta)+.45)**2)/.45)
        col=np.where((bead|fine|drops|drop)[...,None],gold+shine[...,None]*rgb(4.,2.,.4),col)
        return mask,col
    # Far plane: rows of glowing glass lanterns behind medallion; no fabricated background.
    u=x-2*np.sin(t*.17);v=y
    gx=np.round((u-17)/40)*40+17; gy=np.round((v-33)/43)*43+33
    dx=u-gx;dy=v-gy
    light=(dx**2+dy**2)<(2.4+1.1*(np.cos(gx*.07+gy*.1)*.5+.5))**2
    hue=.5+.5*np.sin(gx*.1+gy*.06)
    lamp=rgb(9.6,3.1,.46)+hue[...,None]*rgb(-4.0,1.9,5.5)
    shade=.018+.014*(.5+.5*np.sin(u*.12+3*np.sin(v*.041)))
    col=shade[...,None]*rgb(.62,.77,1.0)
    col=col+(.03*np.exp(-(dx*dx+dy*dy)/24))[...,None]*rgb(1.0,.48,.2)
    col=np.where(light[...,None],lamp,col)
    return np.ones(x.shape,bool),col
def ray(x,y,ax,ay,t,return_layers=False):
    ms=[];cs=[]
    for i,k in enumerate(K):
        m,c=layer(i,x+k*ax,y+k*ay,t);ms.append(m);cs.append(c)
    if return_layers:return ms,cs
    ix=np.where(ms[0],0,np.where(ms[1],1,2))
    return np.where(ms[0][...,None],cs[0],np.where(ms[1][...,None],cs[1],cs[2])),ix
def pts(n,seed):
    assert n&(n-1)==0
    a=qmc.Sobol(4,scramble=True,seed=seed).random_base2(int(np.log2(n))).astype(np.float32)
    rad=np.sqrt(a[:,2]);ang=2*np.pi*a[:,3]
    return np.column_stack((a[:,:2]-.5,rad*np.cos(ang),rad*np.sin(ang))).astype(np.float32)
def integrate(t,table,mask=None,stats=False,layers=False):
    if mask is None:x=X.ravel();y=Y.ravel()
    else:x=X[mask];y=Y[mask]
    n=len(x);c=np.zeros((n,3),np.float64);c2=np.zeros_like(c);minv=np.full(n,3);maxv=np.zeros(n)
    aa=np.zeros((2,n));pp=np.zeros((3,n,3))
    for fx,fy,ax,ay in table:
        if layers:
            m,co=ray(x+fx,y+fy,ax,ay,t,True)
            aa[0]+=m[0];aa[1]+=m[1]
            for i in range(3): pp[i]+=co[i]*m[i][:,None]
        else:
            co,ids=ray(x+fx,y+fy,ax,ay,t)
            c+=co
            if stats:
                tone=co/(1+co);c2+=tone*tone
                minv=np.minimum(minv,ids);maxv=np.maximum(maxv,ids)
    if layers:
        a=aa/len(table);p=pp/len(table)
        val=p[0]+(1-a[0,:,None])*(p[1]+(1-a[1,:,None])*p[2])
        return val.reshape(H,W,3)
    if mask is not None:return c/len(table)
    return c.reshape(H,W,3)/len(table),minv.reshape(H,W),maxv.reshape(H,W)
def pin(t):
    c,i=ray(X,Y,0.,0.,t)
    # Near negative, far positive, focus zero per actual source convention.
    return c,np.where(i==0,-abs(K[0]),np.where(i==2,abs(K[2]),0.))
def tex(a,x,y):
    # Image x,y coordinates pixel centers.
    coords=[y-.5,x-.5]
    return np.stack([map_coordinates(a[...,j],coords,order=1,mode="nearest",prefilter=False) for j in range(a.shape[-1])],axis=-1)
def native_model(t):
    c,b=pin(t);a=np.concatenate([c,b[...,None]],-1).astype(np.float16).astype(np.float32)
    # Source circular high-quality half-size gather, center positions at 1,3,...
    xx=X[::2,::2]+.5;yy=Y[::2,::2]+.5
    accum=tex(a,xx,yy);initial=accum[...,3].copy()
    k=1.;radius=.5;ang=0.;steps=0
    while radius<max(abs(K)):
        sample=tex(a,xx+radius*np.cos(ang),yy+radius*np.sin(ang))
        size=np.abs(sample[...,3])
        size=np.where(sample[...,3]>initial,np.minimum(size,np.abs(initial)*2),size)
        w=np.clip(size-(radius-.5),0,1);w=w*w*(3-2*w)
        accum+=accum/k*(1-w[...,None])+sample*w[...,None]
        k+=1.;radius+=.5/radius;ang+=2.39996323;steps+=1
    half=(accum/k).astype(np.float16).astype(np.float32)
    # Full pixel coordinate into half resolution.
    bh=tex(half,X*.5,Y*.5)
    # DEPTH_GAP source constant captured separately; use exact archived value in notes.
    gap=0.0
    # source uses near depth-gap offset; inputs exactly physical radius, compensate at zero only.
    mix=np.clip(np.where(bh[...,3]<a[...,3],np.maximum(np.abs(a[...,3]),np.abs(bh[...,3])),np.abs(a[...,3]))-gap,0,1)
    return (c*(1-mix[...,None])+bh[...,:3]*mix[...,None]),steps
def tone(c):return c/(1+c)
def srgb(c):
    c=np.clip(tone(c),0,1);return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def image(c):return Image.fromarray(np.rint(srgb(c)*255).astype(np.uint8))
def err(a,b):
    d=np.mean((tone(a)-tone(b))**2,axis=-1);n=int(np.ceil(d.size*.01))
    return [float(np.sqrt(d.mean())),float(np.sqrt(np.partition(d.ravel(),-n)[-n:].mean()))]
def jpg(sheet,name):
    f=io.BytesIO();sheet.save(f,format="JPEG",quality=93,subsampling=0)
    raw=f.getvalue()
    print(json.dumps({"image":name,"base64":base64.b64encode(raw).decode(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"size":sheet.size}),flush=True)
def render(t,make_img=True,refn=512):
    ref,_,_=integrate(t,pts(refn,922))
    ref2,_,_=integrate(t,pts(refn,994))
    refs=.5*(ref+ref2)
    table=pts(128,338)
    # Prefix is identical across frames; avoid sampling jitter alone producing flicker.
    base,lo,hi=integrate(t,table[:16],stats=True)
    # Exact observed visibility variation + local actual current sample contrast.
    tt=tone(base)
    contrast=maximum_filter(tt,size=(3,3,1))-(-maximum_filter(-tt,size=(3,3,1)))
    risk=(lo!=hi)|(np.max(contrast,axis=-1)>.045)
    # Independent contrast and authored lens footprint guard of thin features:
    # screen-visible geometry is not sufficient; no certainty claimed outside.
    risk=maximum_filter(risk,size=3)
    # Fixed 16 sample prefix and 112 further samples only on selected pixels.
    adaptive=base.copy()
    if risk.any():
        extra=integrate(t,table[16:],mask=risk)
        adaptive[risk]=(16*base[risk]+112*extra)/128
    matched_count=int(np.ceil(16+112*risk.mean()))
    matched,_,_=integrate(t,table[:matched_count])
    all32,_,_=integrate(t,table[:32]);all64,_,_=integrate(t,table[:64]);all128,_,_=integrate(t,table)
    layerstrong=integrate(t,pts(128,118),layers=True)
    native,steps=native_model(t)
    p,_=pin(t)
    outputs={"pinhole":p,"native_model":native,"complete_independent_layers128":layerstrong,"sobol16":base,"sobol32":all32,"sobol64":all64,"sobol_matched":matched,"sobol128":all128,"adaptive16_128":adaptive,"reference":refs}
    row={"frame":t,"risk":float(risk.mean()),"adaptive_rays":float(16+112*risk.mean()),"matched_count":matched_count,"native_nominal_gather_steps":steps,
         "reference_scramble_rms":err(ref,ref2)[0],"metrics":{k:err(v,refs) for k,v in outputs.items()}}
    if make_img:
        ks=["native_model","complete_independent_layers128","sobol32","sobol64","adaptive16_128","reference"]
        sh=Image.new("RGB",(W*3,(H+21)*2),(18,18,18));draw=ImageDraw.Draw(sh)
        for i,k in enumerate(ks):
            xx=i%3*W;yy=i//3*(H+21)
            label=("adaptive %.1f rays"%row["adaptive_rays"]) if k=="adaptive16_128" else k
            draw.text((xx+5,yy+3),label,fill="white");sh.paste(image(outputs[k]),(xx,yy+21))
        jpg(sh,f"frame-{t:02d}.jpg")
    return row,outputs
if __name__=="__main__":
    prior=None;pref=None
    for t in map(int,sys.argv[1:] or ["0","1","2","3"]):
        row,out=render(t)
        if prior is not None:
            row["temporal"]={k:float(np.sqrt(np.mean(((tone(out[k])-tone(out["reference"]))-(tone(prior[k])-tone(prior["reference"])))**2))) for k in out}
        print(json.dumps(row),flush=True);prior=out
