from study import *

def visual():
  Q=100; y,x=np.mgrid[0:Q,0:Q];X=(x-(Q-1)/2)/(Q*.43);Y=((Q-1)/2-y)/(Q*.44)
  width=np.maximum(0,1-np.abs(Y)**1.55);mask=np.abs(X)<width*.8
  # Curvature by folded normal, veins are a second independently authored profile.
  nx=X*1.1; ny=.9*Y+.16*np.sin(7*Y+2*X); nz=np.ones_like(nx)
  n=np.stack((nx,ny,nz),axis=-1);n/=np.linalg.norm(n,axis=-1)[:,:,None]
  V=np.array([.12,.18,1]);V/=np.linalg.norm(V);v=np.maximum(.015,n[mask]@V)
  vein=np.exp(-(X/.036)**2)+.8*np.exp(-(np.sin(10*Y-8*np.abs(X))/.13)**2)*np.exp(-.8*X*X)
  vein=np.clip(vein,0,1)[mask]
  out=Image.new('RGB',(Q*3,Q*3+50),(22,26,29));dr=ImageDraw.Draw(out)
  for j,angle in enumerate([-.75,0,.75]):
    L=np.array([angle,.2,-1]);L/=np.linalg.norm(L);l=np.maximum(.015,-n[mask]@L)
    rows=[[],[],[]]
    for t,w in [(1.4,.35),(.62,.87),(2.8,.3)]:
      r=Layer(t,w,512);rv=Layer(t*2.5,w*.7,512)
      q=r.angular(l,v)[1];qv=rv.angular(l,v)[1]
      dl=rng.uniform(.015,1,8192);dv=rng.uniform(.015,1,8192)
      c=fits(dl,r.angular(dl,dv)[1])[0];cv=fits(dl,rv.angular(dl,dv)[1])[0]
      approx=Layer(t,w,32).angular(l,v)[1];approxv=Layer(t*2.5,w*.7,32).angular(l,v)[1]
      rows[0].append((1-vein)*c+vein*cv);rows[1].append((1-vein)*q+vein*qv);rows[2].append((1-vein)*approx+vein*approxv)
    for i,cs in enumerate(rows):
      rgb=np.full((Q,Q,3),.025);rgb[mask]=np.clip(np.array(cs).T*4,0,1)
      out.paste(Image.fromarray((rgb**(1/2.2)*255+.5).astype('uint8')),(i*Q,j*Q+35))
  for i,s in enumerate(['Fit BACKLIGHT','Layer reference','32 cells']):dr.text((i*Q+5,10),s,fill=(240,240,240))
  dr.text((8,Q*3+37),'Synthetic directional leaves, moving light; fixed exposure.',fill=(240,240,240))
  buf=io.BytesIO();out.save(buf,format='PNG');print(base64.b64encode(buf.getvalue()).decode())
visual()
