from study import *

def visual():
  W=WAVES[3];template=filtered(reference(W,0,.8));Q=104
  im=Image.new("RGB",(Q*4,Q*3+42),(18,25,29));dr=ImageDraw.Draw(im)
  for j,(t,d) in enumerate([(0,1.3),(.29,1.3),(.29,.4)]):
    r=filtered(reference(W,t,d));x,y=grid(32);a,b,w=mapping(x,y,W,t,d)
    p=filtered(cic(a,b,w)*(N/32)**2);m=filtered(mesh(W,t,d,32)[0]);art=oracle_template(template,r)
    for k,z in enumerate([art,p,m,r]):
      # consistent pseudo-colored radiance displayed on simple sand albedo,
      # no artistic independent brightness matching except oracle baseline.
      zz=np.maximum(0,z); col=zz[:,:,None]*np.array([.66,.77,.62])[None,None,:]
      col=col/(1+col);col=col**(1/2.2)
      im.paste(Image.fromarray((col*255+.5).astype('uint8')).resize((Q,Q),Image.Resampling.BILINEAR),(k*Q,22+j*Q))
  for k,txt in enumerate(["Oracle shifted art","Point CIC 32","Triangle 32","Dense ray ref"]):dr.text((k*Q+8,5),txt,fill=(235,235,235))
  dr.text((6,Q*3+26),"Synthetic pool: same exposure, two times at 1.3m, third row shallower 0.4m.",fill=(235,235,235))
  buf=io.BytesIO();im.quantize(colors=96).save(buf,format='PNG',optimize=True);print(base64.b64encode(buf.getvalue()).decode())
visual()
