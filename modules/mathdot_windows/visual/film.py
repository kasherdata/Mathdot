"""CPU evaluation of exactly the procedural window formula and actual recorded geometry.
Not a Godot rasterizer or Forward+ capture. No external image assets.
"""
import json, pathlib, numpy as np, math, time, gzip
from PIL import Image, ImageDraw
HERE=pathlib.Path(__file__).parent
raw=HERE/'scene_records.json'
RECORDS=json.loads(raw.read_text() if raw.exists() else gzip.decompress((HERE/'scene_records.json.gz').read_bytes()))
def smooth(a,b,x):
    u=np.clip((x-a)/(b-a),0,1);return u*u*(3-2*u)
def band(q,a,b,w): return smooth(a-w,a+w,q)*(1-smooth(b-w,b+w,q))
def rect(q,lo,hi,w): return band(q[:,0],lo[0],hi[0],w)*band(q[:,1],lo[1],hi[1],w)
def ell(q,c,r,w): return 1-smooth(1-w,1+w,np.linalg.norm((q-c)/r,axis=1))
def lerp(a,b,m): return np.asarray(a)*(1-m)+np.asarray(b)*m
def blend(a,b,m): return np.asarray(a)*(1-m[:,None])+np.asarray(b)*m[:,None]
def room(p,d,dep,s,ctrl,tm,aa,flat):
    # d is projected xy displacement per normalized room depth.
    lod=ctrl[1]*(1-smooth(.012,.05,aa))
    d=d+0.028*ctrl[2]*lod[:,None]*np.column_stack((np.sin(p[:,0]*18+np.sin(p[:,1]*9)),np.sin(p[:,1]*15+np.sin(p[:,0]*7))))
    tx=np.where(d[:,0]>0,1.30-p[:,0],p[:,0]+.30)/np.maximum(np.abs(d[:,0]),1e-6)
    ty=np.where(d[:,1]>0,1.12-p[:,1],p[:,1]+.48)/np.maximum(np.abs(d[:,1]),1e-6)
    t=np.minimum(dep,np.minimum(tx,ty));hit=p+d*t[:,None]
    on=smooth(.10+.65*s[0],.22+.65*s[0],ctrl[0])
    flicker=1+.045*np.sin(tm*6.7+s[1]*29)+.026*np.sin(tm*11.3+s[2]*19)
    lamp=lerp([1,.67,.35],[1,.86,.65],s[3])
    plaster=lerp([.51,.31,.18],[.78,.68,.48],s[1])
    timber=lerp([.18,.071,.028],[.33,.19,.085],s[2])
    curtain=lerp([.34,.052,.032],[.68,.47,.25],s[3])
    surface=np.repeat(plaster[None,:],len(p),axis=0)
    illum=.53+.38*np.clip(hit[:,1]+.5,0,1.5)
    from_lamp=np.column_stack((hit-[lerp(.30,.75,s[3]),.35],(t-dep*.44)*.65));illum*=.70+.30/(1+np.sum(from_lamp**2,axis=1))
    back=t==dep; side=(~back)&(tx<ty); horiz=~(back|side)
    a=.87*(1-smooth(-.07,.01,hit[:,1]))*(back|side);surface=blend(surface,timber,a)
    cx=lerp(.20,.85,s[2])
    frame=rect(hit,[cx-.23,.25],[cx+.23,.78],aa)
    canvas=rect(hit,[cx-.19,.29],[cx+.19,.74],aa)
    surface=blend(surface,timber,frame*lod*back)
    surface=blend(surface,lerp([.16,.22,.15],[.48,.34,.17],s[1]),canvas*lod*back)
    illum[side]*=.64
    surface=blend(surface,timber,band(t/dep,.23,.28,aa)*.75*lod*side)
    surface[horiz]=timber*np.where(d[horiz,1,None]>0,.64,.78)*lerp(1,.86+.14*np.cos(hit[horiz,0]*44),lod[horiz])[:,None]
    illum[horiz]*=np.where(d[horiz,1]>0,.48,.72)
    colors=surface*illum[:,None]
    zf=dep*.66;q=p+d*zf;cx=lerp(.16,.80,s[2])
    cab_half=.41 if s[0]<.34 else .23 if s[0]>.67 else .32
    cab_top=.46 if s[0]<.34 else .98 if s[0]>.67 else .86
    cab=rect(q,[cx-cab_half,-.45],[cx+cab_half,cab_top],aa)
    inset=rect(q,[cx-cab_half+.045,.2],[cx+cab_half-.045,cab_top-.07],aa)
    shelves=np.maximum(band(q[:,1],.37,.41,aa),band(q[:,1],.60,.64,aa))
    bottle=np.maximum(rect(q,[cx-.18,.42],[cx-.10,.57],aa),rect(q,[cx+.10,.65],[cx+.18,.77],aa))
    cc=blend(timber*1.15,timber*.38,inset);cc=blend(cc,timber*1.34,shelves*inset);cc=blend(cc,np.array([.16,.24,.085]),bottle*inset)
    colors=blend(colors,cc,cab*lod*(zf<t))
    zt=dep*.44;q=p+d*zt;cx=lerp(.30,.75,s[3])
    table_half=.27 if s[1]<.3 else .42
    table_height=(s[2]-.5)*.12;q[:,1]-=table_height
    top=rect(q,[cx-table_half,.08],[cx+table_half,.17],aa)
    legs=np.maximum(rect(q,[cx-table_half+.08,-.47-table_height],[cx-table_half+.14,.10],aa),rect(q,[cx+table_half-.14,-.47-table_height],[cx+table_half-.08,.10],aa))
    gate=lod*(zt<t)
    colors=blend(colors,timber*.91,np.maximum(top,legs)*gate)
    wax=rect(q,[cx-.04,.17],[cx+.04,.30],aa)
    flame=ell(q,[cx+.015*np.sin(tm*7+s[2]*20),.35],[.027,.071],np.minimum(.7,aa*10))
    colors=blend(colors,np.array([.72,.56,.32]),wax*gate)
    colors=blend(colors,np.array([2.5,1.28,.35])*flicker,flame*gate)
    halo=np.exp(-np.sum(((q-[cx,.35])*[5,4])**2,axis=1))
    colors+=lamp*halo[:,None]*.12*gate[:,None]
    zp=dep*.31;cyc=(tm+s[1]*39)%(27+s[2]*23)
    if cyc<3.3 and s[2]>.36:
        q=p+d*zp;cx=lerp(-.55,1.58,cyc/3.3)
        head=ell(q,[cx,.79],[.09,.105],np.minimum(.55,aa*9))
        body=rect(np.column_stack(((q[:,0]-cx)/(1+.35*np.clip(.65-q[:,1],0,1)),q[:,1])),[-.14,-.14],[.14,.68],aa)
        colors=blend(colors,np.array([.037,.026,.021]),np.maximum(head,body)*lod*on*(zp<t))
    zc=min(.075,dep*.13);q=p+d*zc
    u=np.abs(q[:,0]-.5)*2
    gathered=lerp(.43,.78,s[1])+.17*np.exp(-((q[:,1]-.22)*3.6)**2)
    cov=np.maximum(smooth(gathered-aa*3,gathered+aa*3,u),smooth(.88-aa*2,.92+aa*2,q[:,1])*.90)
    folds=.73+.27*np.cos(q[:,0]*66+q[:,1]*1.9+s[3]*4)
    colors=blend(colors,curtain*(.57+.47*lerp(1,folds,lod))[:,None],cov*lerp(.70,1,s[0])*(zc<t))
    if flat: colors=np.tile([.43,.34,.23],(len(p),1))
    result=colors*lamp*(1.15*flicker*on)+colors*[.018,.026,.047]
    edge=1-smooth(.015,.16,np.minimum.reduce([p[:,0],1-p[:,0],p[:,1],1-p[:,1]]))
    corners=(np.abs(p[:,0]-.5)*2)**4*(np.abs(p[:,1]-.5)*2)**4
    waves=.5+.5*np.sin(p[:,0]*24+np.sin(p[:,1]*14)+s[2]*4)
    grime=ctrl[2]*(.45*edge+.55*corners)*(.55+.45*waves)
    result=blend(result,np.array([.021,.026,.041]),np.clip(grime,0,1))
    return result+np.array([.010,.015,.024])*(.35+.65*waves[:,None])*ctrl[2]
def normalize(v): return v/np.linalg.norm(v)
def camera_vectors(eye,target):
    f=normalize(np.array(target)-eye);r=normalize(np.cross(f,[0,1,0]));u=np.cross(r,f)
    return f,r,u
def render(eye,target,tm,flat=False,width=800,height=450):
    eye=np.array(eye,float);f,r,u=camera_vectors(eye,target)
    # Godot 54-degree vertical field of view.
    k=math.tan(math.radians(54/2));aspect=width/height
    xs=(np.arange(width)+.5)/width*2-1;ys=1-(np.arange(height)+.5)/height*2
    rays=f[None,None,:]+xs[None,:,None]*r[None,None,:]*(k*aspect)+ys[:,None,None]*u[None,None,:]*k
    zbuffer=np.full((height,width),1e30)
    canvas=np.tile(np.array([.025,.034,.065]),(height,width,1))*.37
    lights=[]
    for rec in RECORDS:
        if rec['kind']=="window" and rec.get('street_energy',0)>0:
            m=np.array(rec['matrix']);s=rec['style'];on=smooth(.1+.65*s[0],.22+.65*s[0],rec['control'][0])
            lights.append((m[3]+np.array([0,-.3625,rec['layout'][3]*.32])@m[:3],rec['street_energy']*on))
    win_pixels=0
    for rec in RECORDS:
        m=np.array(rec['matrix']);basis=m[:3].T;inv=np.linalg.inv(basis);o=m[3]
        local_eye=inv@(eye-o)
        iswin=rec['kind']=="window"
        if iswin:
            pos=np.array(rec['vertices'])
            boxlo=pos.min(axis=0);boxhi=pos.max(axis=0)
            if local_eye[2]*rec['layout'][3]<=0: continue
        else:
            boxhi=np.array(rec['size'])*.5;boxlo=-boxhi
            pos=np.array([[x,y,z] for x in [boxlo[0],boxhi[0]] for y in [boxlo[1],boxhi[1]] for z in [boxlo[2],boxhi[2]]])
        world=pos@basis.T+o;vec=world-eye
        cz=vec@f
        if np.max(cz)<=0.05: continue
        if np.min(cz)<=.05: x0,x1,y0,y1=0,width,0,height
        else:
            xx=(vec@r/(cz*k*aspect)+1)*width/2
            yy=(1-vec@u/(cz*k))*height/2
            x0=max(0,int(np.floor(xx.min()))-1);x1=min(width,int(np.ceil(xx.max()))+1)
            y0=max(0,int(np.floor(yy.min()))-1);y1=min(height,int(np.ceil(yy.max()))+1)
        if x0>=x1 or y0>=y1: continue
        rr=rays[y0:y1,x0:x1]@inv.T
        z0=zbuffer[y0:y1,x0:x1]
        if iswin:
            with np.errstate(divide='ignore',invalid='ignore'):
                hit_t=-local_eye[2]/rr[:,:,2]
            hit=local_eye+rr*hit_t[:,:,None]
            mask=(hit_t>0)&(hit_t<z0)&(hit[:,:,0]>=boxlo[0])&(hit[:,:,0]<=boxhi[0])&(hit[:,:,1]>=boxlo[1])&(hit[:,:,1]<=boxhi[1])
        else:
            with np.errstate(divide='ignore',invalid='ignore'):
                v0=(boxlo-local_eye)/rr;v1=(boxhi-local_eye)/rr
            mn=np.minimum(v0,v1);mx=np.maximum(v0,v1)
            hit_t=np.max(mn,axis=2);exit_t=np.min(mx,axis=2)
            mask=(hit_t>0)&(hit_t<z0)&(exit_t>=hit_t)
        if not mask.any(): continue
        dd=rr[mask];tt=hit_t[mask]
        if iswin:
            q=hit[mask][:,:2]/np.array(rec['layout'][:2])+.5
            d=dd[:,:2]/np.array(rec['layout'][:2])/(np.abs(dd[:,2,None])/rec['layout'][1])
            # Approximate screen derivative from projected aperture extents; actual shader fwidth.
            aa=np.full(len(q),np.clip(.65/max(1,min(x1-x0,y1-y0)),.0015,.06))
            color=room(q,d,rec['layout'][2]/rec['layout'][1],rec['style'],rec['control'],tm,aa,flat)
            win_pixels+=len(q)
        else:
            axis=np.argmax(mn[mask],axis=1);nn=np.zeros_like(dd);nn[np.arange(len(dd)),axis]=-np.sign(dd[np.arange(len(dd)),axis])
            n=nn@inv;n/=np.linalg.norm(n,axis=1)[:,None]
            light_dir=normalize(np.array([-.45,.7,.55]))
            diffuse=np.clip(n@light_dir,0,1)
            # Approximate scene lighting, not Forward+ radiometry or a baked lighting claim.
            color=np.array(rec['color'])**2.0*(.29+diffuse[:,None]*.7)*np.array([.71,.86,1.2])
            world_p=eye+rays[y0:y1,x0:x1][mask]*tt[:,None]
            for lp,energy in lights:
                vec=lp-world_p;dist=np.linalg.norm(vec,axis=1)
                nd=np.maximum(0,np.sum(n*vec,axis=1)/np.maximum(dist,1e-4))
                weight=energy*nd*np.maximum(0,1-dist/2.6)**2/(.25+dist*dist)
                color+=np.array(rec['color'])**2*weight[:,None]*np.array([1.0,.52,.20])
        canvas[y0:y1,x0:x1][mask]=color
        z0[mask]=tt
    # Simple fixed photographic display response; identical baseline/candidate.
    rgb=np.clip(canvas,0,None)
    rgb=rgb/(1+.32*rgb)
    rgb=np.clip(np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055),0,1)
    return Image.fromarray((rgb*255+.5).astype(np.uint8)),win_pixels
def sheet(a,b,title):
    im=Image.new('RGB',(a.width*2,a.height+38),(15,20,29));im.paste(a,(0,38));im.paste(b,(a.width,38))
    dr=ImageDraw.Draw(im);dr.text((10,7),title+" | ordinary flat emissive",fill=(240,240,240));dr.text((a.width+10,7),title+" | room mapping",fill=(240,240,240))
    return im
def main():
    ts=time.perf_counter()
    for tag,eye,target in [('14m',(0,6.2,14),(0,3.4,0)),('3m',(-.30,2.35,3.0),(.25,1.9,0)),('3m-oblique',(.95,2.35,2.90),(-.65,1.9,0))]:
        a,n=render(eye,target,12.2,True);b,_=render(eye,target,12.2,False)
        sheet(a,b,tag+" CPU evaluated").save(HERE/(tag+'.jpg'),quality=91)
        p=np.asarray(a,dtype=float);q=np.asarray(b,dtype=float);diff=np.max(np.abs(p-q),axis=2)
        print(tag,'window draw samples',n,'pixels differing >8 code',int((diff>8).sum()),'image RMS code',round(float(np.sqrt(np.mean((p-q)**2))),3))
    frames=[]
    for i in range(12):
        x=-.7+1.4*i/11;tm=9+i*.42
        a,_=render((x,2.3,3.1),(.0,1.9,0),tm,False,480,270)
        frames.append(a)
    frames[0].save(HERE/'motion.gif',save_all=True,append_images=frames[1:],duration=170,loop=0,optimize=True)
    print('CPU film seconds',time.perf_counter()-ts)
if __name__=='__main__':main()
