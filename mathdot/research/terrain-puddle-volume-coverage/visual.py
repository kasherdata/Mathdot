from study import *

def visual():
    N=17;z=basin(3,N);R=Reservoir(z);Q=176
    im=Image.new('RGB',(Q*3,Q*3+44),(21,27,30));dr=ImageDraw.Draw(im)
    terrain=np.array([139,111,76],float)/255; water=np.array([53,124,142],float)/255
    for j,v in enumerate([.025,.25,.85]):
      h=R.exact(R.cap*v);p=R.t.mean(axis=-1);a,vol=tri(R.t,h)
      exact=a.mean(axis=2);center=(subcells(z,1)<h).mean(axis=(2,3))
      dense=subcells(z,12);densemask=dense<h
      Z=z[:-1,:-1];bright=.85+.2*(Z-Z.min())/(Z.max()-Z.min())
      for i,mask in enumerate([center,exact,densemask.transpose(0,2,1,3).reshape((N-1)*12,(N-1)*12)]):
        if i<2:light=bright
        else:light=np.repeat(np.repeat(bright,12,axis=0),12,axis=1)
        col=light[:,:,None]*(terrain[None,None,:]*(1-mask[:,:,None])+water[None,None,:]*mask[:,:,None])
        img=Image.fromarray((np.clip(col,0,1)*255+.5).astype('uint8'))
        im.paste(img.resize((Q,Q),Image.Resampling.NEAREST),(i*Q,j*Q+24))
    for j,s in enumerate(['Cell point threshold','Exact cell coverage','Dense terrain footprint']):dr.text((j*Q+6,5),s,fill=(240,240,240))
    dr.text((8,Q*3+29),'Same geometry, 2.5%, 25% and 85% retained water capacity. Color is illustrative only.',fill=(230,230,230))
    buf=io.BytesIO();im.quantize(colors=96).save(buf,format='PNG');print(base64.b64encode(buf.getvalue()).decode())
visual()
