"""Original authored decorative exterior, analytic CPU rectangle-scene ray renderer.
No project assets, no hidden content inference. Run python scene.py OUT.
Reference is exact ray/rectangle intersection on authored geometry in a static pre-lit
radiance model, NOT path traced light transport. Candidate is evaluated independently.
"""
import numpy as np
from pathlib import Path
from PIL import Image
import sys,json
OUT=Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True)
W,H,N=640,360,256
centers=(-3.,0.,3.); HALF,DEP,LOW,HIGH=1.15,2.6,.7,3.4
# Five room planes: back, left, right, floor, ceiling. U,V ascending indices.
u,v=np.meshgrid((np.arange(N)+.5)/N,(np.arange(N)+.5)/N)
def base(c): return np.broadcast_to(np.array(c,dtype=float),(N,N,3)).copy()
def rect(img,x0,x1,y0,y1,col):
    m=(u>=x0)&(u<x1)&(v>=y0)&(v<y1);img[m]=col
def paint(room,face):
    warm=np.array([(0.78,.52,.29),(.51,.66,.58),(.75,.41,.31)][room])
    if face<3:
        tex=base(warm*.53); n=(np.sin(51*u+1)*np.sin(47*v-2)+np.sin(137*u)*np.cos(121*v))/100
        tex+=n[...,None]
        # baseboards and wainscot
        rect(tex,0,1,0,.09,warm*.13)
        rect(tex,0,1,.09,.29,warm*.28)
        rect(tex,0,1,.29,.315,warm*.17)
        for x in np.arange(.02,.98,.15):
            rect(tex,x,x+.012,.09,.29,warm*.18)
        if face==0:
            # brightly lit framed art and wall lanterns; actual authored face radiance
            rect(tex,.31,.69,.48,.85,(.15,.074,.028))
            rect(tex,.325,.675,.50,.83,(.75,.42,.14))
            mask=(u>=.34)&(u<.66)&(v>=.52)&(v<.81)
            h=.60+.075*np.sin((u-.34)*27)+.025*np.sin(u*93)
            art=np.where((v>h)[...,None],np.array([.22,.44,.52]),np.array([.19,.31,.13]))
            disk=(u-.56)**2+(v-.765)**2<.0014
            art[disk]=[.91,.68,.27];tex[mask]=art[mask]
            for x in [.18,.82]:
                rect(tex,x-.018,x+.018,.46,.60,(.20,.10,.04))
                mask=((u-x)/.045)**2+((v-.62)/.067)**2<1
                tex[mask]=[.95,.61,.23]
        else:
            # banks of wood panels and a secondary picture on side wall
            rect(tex,.32,.72,.36,.78,warm*.16)
            rect(tex,.34,.70,.38,.76,warm*.42)
            for i in range(5):
                rect(tex,.36+i*.065,.37+i*.065,.38,.76,warm*.26)
    elif face==3:
        tex=base([.24,.105,.037])
        for i in range(9):
            m=(np.floor(u*9)==i)
            val=.72+.08*(i%3)+.04*np.sin(i*41)
            tex[m]*=val
        tex[(u*9)%1<.025]*=.45
        tex*= (1+.07*np.sin(90*u+4*np.sin(v*8)))[...,None]
    else:
        tex=base([.43,.34,.23]);tex[(v*5)%1<.055]*=.37
    # static soft radiance falloff, no dynamic lighting promise
    light=.72+.28*np.exp(-((u-.5)/.6)**2-((v-.58)/.7)**2)
    if face in (1,2): light*=.9
    return np.clip(tex*light[...,None],0,1)
faces=np.array([[paint(r,f) for f in range(5)] for r in range(3)],dtype=np.float32)
def sample(img,U,V):
    # Bilinear clamp to edge; no mip (oversampled display separately).
    hh,ww=img.shape[:2]; x=np.clip(U*ww-.5,0,ww-1);y=np.clip(V*hh-.5,0,hh-1)
    ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);jx=np.minimum(ix+1,ww-1);jy=np.minimum(iy+1,hh-1)
    a=(x-ix)[...,None];b=(y-iy)[...,None]
    return (1-b)*((1-a)*img[iy,ix]+a*img[iy,jx])+b*((1-a)*img[jy,ix]+a*img[jy,jx])
def rayset(pos,target,ox=.5,oy=.5):
    pos=np.array(pos); f=np.array(target)-pos;f/=np.linalg.norm(f)
    right=np.cross(f,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,f)
    px,py=np.meshgrid((np.arange(W)+ox-W/2)/465.,(H/2-np.arange(H)-oy)/465.)
    D=f+px[...,None]*right+py[...,None]*up
    D/=np.linalg.norm(D,axis=-1,keepdims=True)
    return pos,D
def axis_plane(P,D,a,q):
    with np.errstate(divide='ignore',invalid='ignore'):
        t=(q-P[...,a])/D[...,a]
    return t
def room_rectangle_reference(P,D,room,furn=True):
    # Independent per-face explicit rectangles. General nearest positive face test.
    L=np.full(P.shape[:-1],np.inf); C=np.zeros(P.shape)
    specs=[(1,DEP,0,-HALF,HALF,2,LOW,HIGH),(0,-HALF,1,0,DEP,2,LOW,HIGH),
      (0,HALF,1,0,DEP,2,LOW,HIGH),(2,LOW,0,-HALF,HALF,1,0,DEP),(2,HIGH,0,-HALF,HALF,1,0,DEP)]
    def hit(face,ix,s,col=None):
        nonlocal L,C
        a,q,b,lo,hi,c,bot,top=s
        t=axis_plane(P,D,a,q)
        B=P[...,b]+t*D[...,b];V=P[...,c]+t*D[...,c]
        good=(t>1e-8)&(t<L)&(B>=lo-1e-8)&(B<=hi+1e-8)&(V>=bot-1e-8)&(V<=top+1e-8)
        if np.any(good):
            C[good]=sample(faces[room,ix],(B[good]-lo)/(hi-lo),(V[good]-bot)/(top-bot)) if col is None else col
            L[good]=t[good]
    for i,s in enumerate(specs):hit(i,i,s)
    # Real protruding chest with no baked duplicate on box walls. Scope negative room 2.
    if furn and room==2:
        for a in range(3):
            b=(a+1)%3;c=(a+2)%3
            bounds=[(-.62,.62),(1.0,1.60),(.72,1.34)]
            for j in range(2):
                col=np.array([.22,.085,.027])*(.8+ .20*a+.15*j)
                hit(a,0,(a,bounds[a][j],b,*bounds[b],c,*bounds[c]),col)
    return C,L
def exterior(P,D):
    t=axis_plane(P,D,1,0)
    x=P[0]+t*D[...,0];z=P[2]+t*D[...,2]
    G=np.zeros(D.shape)+[.11,.20,.32]
    # Ground when below building; same in all modes
    tg=axis_plane(P,D,2,0); gx=P[0]+tg*D[...,0];gy=P[1]+tg*D[...,1]
    m=(tg>0)&((z<0)|(abs(x)>5.2)); stone=.23+.02*np.sin(gx*20)*np.cos(gy*24)
    tile=((gx+.25)%1<.035)|((gy+.25)%1<.035);stone[tile]*=.52
    G[m]=stone[m,None]*[1,.83,.62]
    wall=(t>0)&(abs(x)<=5.2)&(z>=0)&(z<=4.25)
    n=.055*np.sin(x*7.1+np.sin(z*4))*np.sin(z*10)+.012*np.cos(x*83)*np.sin(z*51)
    G[wall]=(0.78+n[wall,None])*[.82,.63,.45]
    trim=wall&((abs(z-.35)<.07)|(abs(z-3.30)<.10)|(abs(z-4.02)<.13)|(abs(x)>5.02))
    G[trim]=[.48,.36,.24]
    ids=np.full((H,W),-1,dtype=np.int8)
    for i,c in enumerate(centers):
        xx=x-c
        frame=wall&(abs(xx)<.91)&(z>.99)&(z<2.95); G[frame]=[.15,.066,.025]
        sill=wall&(abs(xx)<1.01)&(z>.96)&(z<1.04);G[sill]=[.42,.32,.21]
        inner=wall&(abs(xx)<.78)&(z>1.12)&(z<2.82)
        # broad wooden crossbar, masks true occlusion
        bars=inner&((abs(xx)<.035)|(abs(z-2.15)<.026))
        G[bars]=[.12,.047,.018]
        ids[inner&~bars]=i
    return G,ids,x,z
positions=[(0.,-10.,3.0),(2.5,-9.4,3.2),(-3.6,-9.0,2.6)]
target=(0.,0.,2.10)
# Flat photo training: per-window original room view from fixed camera, exact UV image.
M=256
U,V=np.meshgrid((np.arange(M)+.5)/M,(np.arange(M)+.5)/M)
photos=[]
for i,c in enumerate(centers):
    E=np.stack([-.78+1.56*U,np.zeros_like(U),1.12+1.70*V],-1)
    d=E-(np.array(positions[0])-[c,0,0])
    d/=np.linalg.norm(d,axis=-1,keepdims=True)
    photos.append(room_rectangle_reference(E,d,i)[0])
photos=np.array(photos,dtype=np.float32)
def render(pos,dx,dy):
    P,D=rayset(pos,target,dx,dy);G,ids,x,z=exterior(P,D)
    ref=G.copy();flat=G.copy();blank=G.copy()
    for i,c in enumerate(centers):
        j=ids==i
        E=np.stack([x[j]-c,np.zeros(np.count_nonzero(j)),z[j]],-1)
        ref[j]=room_rectangle_reference(E,D[j],i)[0]
        flat[j]=sample(photos[i],(x[j]-c+.78)/1.56,(z[j]-1.12)/1.70)
        blank[j]=[.035,.029,.025]
    return ref,flat,blank,G,ids,x,z,P,D
def to_png(im,p):
    q=np.clip(im,0,1);q=np.where(q<=.0031308,12.92*q,1.055*np.maximum(q,0)**(1/2.4)-.055)
    Image.fromarray(np.round(q*255).astype(np.uint8)).save(p)
np.savez_compressed(OUT/'textures.npz',faces=faces,photos=photos)
for k,pos in enumerate(positions):
    ref,flat,blank,G,ids,x,z,P,D=render(pos,.5,.5)
    # Exact central pixel inputs for independent comparator; raw linear.
    np.savez_compressed(OUT/f'camera{k}.npz',ref=ref.astype(np.float32),flat=flat.astype(np.float32),blank=blank.astype(np.float32),
      exterior=G.astype(np.float32),ids=ids,x=x.astype(np.float32),z=z.astype(np.float32),origin=P.astype(np.float32),direction=D.astype(np.float32))
    A=np.zeros((3,H,W,3))
    for j,d in enumerate([(.25,.25),(.75,.25),(.25,.75),(.75,.75)]):
        A+=np.array(render(pos,*d)[:3])*.25
    for i,name in enumerate(('ref','flat','blank')):to_png(A[i],OUT/f'{name}{k}.png')
    print(k,'window pixel counts',[int((ids==i).sum()) for i in range(3)],flush=True)
json.dump({'resolution':[W,H],'focal_pixels':465,'positions':positions,'target':target,'centers':centers,'room_bounds':[[-HALF,HALF],[0,DEP],[LOW,HIGH]],'face_order':['back','left','right','floor','ceiling'],
 'aperture':[[-.78,.78],[1.12,2.82]],'photo_camera':positions[0],'subpixel_display':4,'third_room':'actual protruding chest negative','color':'linear authored prelit RGB, static, no physical illumination claim'},
 open(OUT/'metadata.json','w'),indent=2)
