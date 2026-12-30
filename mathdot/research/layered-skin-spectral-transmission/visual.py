from warp import *
from PIL import Image
from io import BytesIO
from base64 import b64encode
def tone(rgb):
    rgb=np.maximum(rgb,0);c=rgb/(1+rgb)
    return np.rint(np.clip(np.where(c<.0031308,12.92*c,1.055*c**(1/2.4)-.055),0,1)*255).astype(np.uint8)
def image_blob(rgb):
    b=BytesIO();Image.fromarray(tone(rgb)).resize((106,106),Image.Resampling.LANCZOS).quantize(colors=64).save(b,format='PNG',optimize=True);return b64encode(b.getvalue()).decode()
def field():
    N=192;y,x=np.mgrid[-1:1:complex(N),-1:1:complex(N)]
    r=np.sqrt((x/.70)**2+(y/.93)**2)
    mask=r<=1
    # Purely synthetic asymmetric folded tissue phantom: thinner boundary, thick core, local creases.
    t=.08+4*np.maximum(0,1-r**2)**1.1
    t*=1-.65*np.exp(-((x+.17*np.sin(4*y))/.16)**2)*np.exp(-(y/.75)**2)
    t=np.clip(t,.08,4.5)
    mu=.13+.82*np.clip(.65+.35*np.sin(3*x+2*y),0,1)
    return t,mu,mask
def showfield(values,mask):
    bg=np.zeros_like(values)+.012
    # Fixed dim ambient is decorative; comparison isolates transmitted light.
    col=.03+3.0*values
    return np.where(mask[...,None],col,bg)
def dense_rgb(p,d,mode='ref'):
    if mode=='ref':
        grid=TMAX*np.linspace(0,1,129)**2;v=rgb(solve_profile(p,grid,12)[0])
    else:
        table,grid=build(p,64,'sqrt','white');v=table.astype(float)
    return np.stack([np.interp(d,grid,v[:,j]) for j in range(3)],axis=-1)
def visual():
    t,mu,mask=field()
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="850" height="900" viewBox="0 0 850 900"><rect width="850" height="900" fill="#222"/><g fill="#eee" font-family="sans-serif">','<text x="12" y="24" font-size="18">Layered tissue phantom: transmitted light only (identical thickness/exposure)</text><text x="12" y="44" font-size="13">Synthetic optical palettes, not actual skin/ear anatomy or complete face renders.</text>']
    for j,label in enumerate(['6-Gaussian calibrated','Spectral slab reference','One lookup palette']):out.append(f'<text x="{12+275*j}" y="67" font-size="14">{label}</text>')
    for i,pi in enumerate([0,2,3]):
        p=PROFILES[pi];train=rgb(solve_profile(p,TRAIN,12)[0]);k,a=fit_stock(TRAIN,train)
        ims=[stock(t,k)*a,dense_rgb(p,t),dense_rgb(p,t,'table')]
        for j,im in enumerate(ims):out.append(f'<image x="{12+275*j}" y="{78+i*188}" width="160" height="160" style="image-rendering:auto" href="data:image/png;base64,{image_blob(showfield(im,mask))}"/>')
        out.append(f'<text x="12" y="{252+i*188}" font-size="13">Authored pigment/blood palette {pi} · same diffuse incident spectrum</text>')
    # Directional row: approximate path vs 2D reference and table, normal thickness and light cosine known.
    p=PROFILES[3];td=TMAX*np.linspace(0,1,97)**2;node,v=solve_angles(p,td,24);aa=np.linspace(.08,.98,65)
    ref=rgb(direction_sample(node,v,aa));q=t/TMAX
    def field_interp(tab,xx,yy):
        ix=np.minimum(np.floor(xx*(tab.shape[0]-1)).astype(int),tab.shape[0]-2);kx=ix+1;wx=xx*(tab.shape[0]-1)-ix
        iy=np.minimum(np.floor(yy*(tab.shape[1]-1)).astype(int),tab.shape[1]-2);ky=iy+1;wy=yy*(tab.shape[1]-1)-iy
        return (tab[ix,iy]*(1-wy[...,None])+tab[ix,ky]*wy[...,None])*(1-wx[...,None])+(tab[kx,iy]*(1-wy[...,None])+tab[kx,ky]*wy[...,None])*wx[...,None]
    reference=field_interp(ref,np.sqrt(q),(mu-.08)/.90)
    tab_t=TMAX*np.linspace(0,1,64)**2;nodes,vv=solve_angles(p,tab_t,12);tab=rgb(direction_sample(nodes,vv,np.linspace(.08,.98,24))).astype(np.float16).astype(float)
    candidate=field_interp(tab,np.sqrt(q),(mu-.08)/.90)
    approx=dense_rgb(p,np.minimum(TMAX,t/mu))
    for j,label in enumerate(['Naive projected path','Directional transport','Directional LUT']):
        out.append(f'<text x="{12+275*j}" y="630" font-size="14">{label}</text>')
        im=[approx,reference,candidate][j];out.append(f'<image x="{12+275*j}" y="641" width="160" height="160" href="data:image/png;base64,{image_blob(showfield(im,mask))}"/>')
    out.append('<text x="12" y="821" font-size="13">Same normal thickness and synthetic changing entry incidence; only integrated emerging flux.</text>')
    out.append('</g></svg>');return ''.join(out)
if __name__=='__main__':print(visual())
