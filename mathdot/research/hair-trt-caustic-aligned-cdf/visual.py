from corrected import *
from PIL import Image,ImageDraw
from io import BytesIO
from base64 import b64encode
def tone(x):
    q=np.maximum(x,0);q=q/(1+q)
    return np.rint(np.clip(np.where(q<.0031308,12.92*q,1.055*q**(1/2.4)-.055),0,1)*255).astype(np.uint8)
def blob(a,size=180):
    b=BytesIO();Image.fromarray(a).resize((size,size),Image.Resampling.LANCZOS).quantize(colors=72).save(b,format='PNG',optimize=True);return b64encode(b.getvalue()).decode()
def heatmap():
    eta=1.55;tau=TAUS[1];sig=.006;cache={};mus=np.linspace(.4,.86,128);ang=np.linspace(-.4,.4,220)
    p=[]
    for m in mus:p.append(interp_cols(ang,PHI,np.maximum(blur(exact(m,eta,tau),sig),0))[:,:3])
    ref=np.array(p)
    out=[ref]
    for mm,am in [('uniform','chord'),('critical','aligned')]:
        de,_,en=build_table(eta,tau,sig,33,257,mm,am,cache)
        shape=(de[:,:,:3]/np.maximum(en[:,None,:3],1e-35)).astype(np.float16);E=en[:,:3].astype(np.float32)
        out.append(np.array([norm_lookup(shape,E,ang,m,eta,sig,mm,am) for m in mus]))
    # Common exposure; black represents absence of TRT flux, not real hair color.
    return [tone(v*2.5) for v in out]
def locks():
    eta=1.55;tau=TAUS[1];sig=.02;cache={}
    # Fine reference table used ONLY to render illustrative swatches.
    fine,_,fe=build_table(eta,tau,sig,129,1025,'critical','aligned',cache)
    fast,_,ae=build_table(eta,tau,sig,33,257,'critical','aligned',cache)
    fine=fine[:,:,:3]/np.maximum(fe[:,None,:3],1e-35);fast=(fast[:,:,:3]/np.maximum(ae[:,None,:3],1e-35)).astype(np.float16);fe=fe[:,:3];ae=ae[:,:3]
    images=[]
    for light in [np.array([-.22,.30,.93]),np.array([.47,-.38,.8])]:
      light=light/np.linalg.norm(light)
      for mode in ['Ronly','ref','lut']:
        width=240;height=240;img=Image.new('RGB',(width,height),(21,19,18));draw=ImageDraw.Draw(img)
        V=np.array([0,0,1.]);D=-light
        for i in range(115):
            t=np.linspace(0,1,75);q=(i-57.)/57.
            xx=.58*q+.28*np.sin(PI*t)+.11*np.sin(1.5*PI*t+q*1.4)+.14*q*t
            yy=1.1-2.17*t
            zz=.43*np.sin(2*PI*t+q*.7)+.18*q
            p=np.stack([xx,yy,zz],axis=-1);T=np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=-1,keepdims=True)
            a=dot(T,np.broadcast_to(D,T.shape));b=dot(T,np.broadcast_to(V,T.shape));mu=np.minimum(np.abs(a),.95)
            Lp=light+a[:,None]*T;Vp=V-b[:,None]*T;Lp/=np.maximum(np.linalg.norm(Lp,axis=-1,keepdims=True),1e-30);Vp/=np.maximum(np.linalg.norm(Vp,axis=-1,keepdims=True),1e-30)
            phi=np.arccos(np.clip(dot(Lp,Vp),-1,1))
            table=fast if mode=='lut' else fine;E=ae if mode=='lut' else fe
            value=norm_lookup(table,E,phi,mu,eta,sig,'critical','aligned');rvalue=R_gh(phi,mu,eta,sig,5)
            # Illustrative authored longitudinal shifts only, not tested physical longitudinal scattering.
            diff=np.arcsin(np.clip(b,-1,1))-np.arcsin(np.clip(a,-1,1))
            gR=np.exp(-.5*((diff+.06)/.16)**2);gT=np.exp(-.5*((diff-.12)/.22)**2)
            rgb=np.array([.040,.020,.011])[None,:]*(.76+.24*np.cos(13*q+q*q))+rvalue[:,None]*gR[:,None]*3.
            if mode!='Ronly':rgb+=value*gT[:,None]*4.
            colors=tone(rgb)
            px=(xx+.98)/1.96*(width-12)+6;py=(1.15-yy)/2.25*(height-12)+6
            for k in range(len(t)-1):
                draw.line([(px[k],py[k]),(px[k+1],py[k+1])],fill=tuple(map(int,colors[k])),width=1)
        images.append(np.asarray(img))
    return images
def visual():
    h=heatmap();l=locks();out=['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="690" viewBox="0 0 840 690"><rect width="840" height="690" fill="#222"/><g fill="#eee" font-family="sans-serif">','<text x="12" y="23" font-size="18">Circular-fiber TRT glints: angular fold merger and synthetic moving lights</text><text x="12" y="43" font-size="13">Azimuth density only; strand illustration uses nonvalidated authored longitudinal gates, same geometry/exposure.</text>']
    for j,lbl in enumerate(['Branch-mass reference','Plain chord table','Caustic-aligned table']):out.append(f'<text x="{12+j*275}" y="65" font-size="13">{lbl}</text>')
    for j,im in enumerate(h):out.append(f'<image x="{12+j*275}" y="74" width="190" height="160" href="data:image/png;base64,{blob(im,190)}"/>')
    out.append('<text x="12" y="252" font-size="12">Heatmap: axial μ .4→.86 top→bottom; azimuth −.4→+.4 rad left→right; paired fold peaks merge near μ=.73.</text>')
    for j,lbl in enumerate(['White R only','R + fine TRT reference','R + TRT aligned LUT']):out.append(f'<text x="{12+j*275}" y="280" font-size="13">{lbl}</text>')
    for i in range(2):
      for j in range(3):out.append(f'<image x="{12+j*275}" y="{290+i*188}" width="160" height="160" href="data:image/png;base64,{blob(l[3*i+j],160)}"/>')
      out.append(f'<text x="12" y="{466+i*188}" font-size="12">Synthetic light direction {i+1}; no real hair opacity/shadows/multiple scattering.</text>')
    out.append('</g></svg>');return ''.join(out)
if __name__=='__main__':print(visual())
