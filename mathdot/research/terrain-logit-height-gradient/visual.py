from study import *

def visual():
    Q=180;im=Image.new('RGB',(Q*4,Q*2+44),(25,30,34));dr=ImageDraw.Draw(im)
    x,y=np.meshgrid(np.linspace(-.22,.22,Q),np.linspace(-.22,.22,Q))
    for j,W in enumerate([.005,.02]):
      A,B,ga,gb,z,gz=fields(x,y,.008,.012,W,.71);w,p,c=weights(A,B,z,.005);g0=(1-p[...,None])*ga+p[...,None]*gb;g=g0+c[...,None]*gz
      ref=normal(g);raw=xy_mix(normal(ga),normal(gb),w);post=normal(g0)
      # co-registered height-defined material appearance; same albedo mixture and light for all columns.
      rock=np.array([.31,.34,.35])[None,None,:]*(1+.12*np.sin(A/.003))[...,None]
      soil=np.array([.50,.36,.21])[None,None,:]*(1+.08*np.cos(B/.002))[...,None]
      albedo=(1-p[...,None])*rock+p[...,None]*soil
      L=np.array([.8,-.25,.48]);L/=np.linalg.norm(L);H=L+[0,0,1];H/=np.linalg.norm(H)
      for i,n in enumerate([raw,post,ref]):
        diff=np.maximum(0,n@L);spec=np.maximum(0,n@H)**16*.13
        rgb=(.16+.84*diff[...,None])*albedo+spec[...,None]
        rgb=np.clip(rgb,0,1)**(1/2.2)
        im.paste(Image.fromarray((rgb*255+.5).astype('uint8')),(i*Q,j*Q+25))
      e=angle(ref,post);q=np.clip(e/35,0,1);rgb=np.stack([q,.3*(1-q),.35*(1-q)],-1)
      im.paste(Image.fromarray((rgb*255+.5).astype('uint8')),(3*Q,j*Q+25))
    for i,s in enumerate(['Raw mask XY','Height-aware gradient only','Complete height differential','Omitted seam angle (0–35°)']):dr.text((i*Q+4,5),s,fill=(240,240,240))
    dr.text((5,Q*2+30),'Synthetic terrain; narrow / broader transition, identical albedo and fixed illumination across columns.',fill=(235,235,235))
    buf=io.BytesIO();im.quantize(colors=128).save(buf,format='PNG');print(base64.b64encode(buf.getvalue()).decode())
visual()
