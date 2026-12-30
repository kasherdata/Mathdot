from study import *

def visual():
  W,H=520,340
  im=Image.new('RGB',(W,H),(20,26,29));dr=ImageDraw.Draw(im)
  u=np.linspace(0,1,80)
  # Left: normalized shapes by load; right: same physically bent card with
  # stale vs rotated normals under a single direct light, geometry held fixed.
  for j,a in enumerate([.5,1.0,1.5]):
    r,_=ref(a,u);q=naive(a,u,*r[-1,:2],True);cir=circle(a,u)
    x0=35+j*162;y0=158;sc=125
    for v,col in [(q,(221,132,99)),(cir,(145,170,240)),(r,(130,230,157))]:
      pts=[(x0+p[0]*sc,y0-p[1]*sc) for p in v];dr.line(pts,fill=col,width=3)
    dr.text((x0-15,8),f'{a*180/np.pi:.0f} deg tip',fill=(230,230,230))
  dr.text((10,174),'Green: nonlinear physical  |  Orange: matched tip warp  |  Blue: constant arc',fill=(215,220,220))
  L=np.array([.7,.6,.35]);L/=np.linalg.norm(L)
  def panel(mode,origin):
    # 3D ribbon cards, projected oblique, geometry equal across stale/fixed panels.
    ss=np.linspace(0,1,24)
    items=[]
    for j in range(8):
      a=.45+1.*(j%4)/3; curve,_=ref(a,ss);beta=.3+j*.6
      # local cross ribbon width direction in the S/B plane
      C=np.c_[curve[:,0],curve[:,1],np.zeros_like(ss)]
      th=curve[:,2]; S=np.c_[np.cos(th),-np.sin(th),np.zeros_like(ss)]
      B=np.tile([0.,0.,1.],(len(ss),1)); width=.055*(1-ss)**.65
      U=np.cos(beta)*S+np.sin(beta)*B
      normal=np.sin(beta)*S-np.cos(beta)*B
      if mode=='stale':normal=np.tile([np.sin(beta),0,-np.cos(beta)],(len(ss),1))
      # visual only two-sided Lambert (not a full foliage lighting model)
      lit=.14+.86*np.abs(normal@L)
      C[:,0]+=(j%4)*.30; C[:,2]+=(j//4)*.25
      left=C-width[:,None]*U;right=C+width[:,None]*U
      for i in range(len(ss)-1):
        pts=np.array([left[i],right[i],right[i+1],left[i+1]])
        dep=pts[:,2].mean()
        co=np.array([69,143,54])*(lit[i]+lit[i+1])/2
        proj=np.stack((origin[0]+(pts[:,0]+.40*pts[:,2])*115,origin[1]-pts[:,1]*117+pts[:,2]*18),-1)
        items.append((dep,[tuple(p) for p in proj],tuple(np.clip(co,0,255).astype(int))))
    for _,pts,col in sorted(items,key=lambda p:p[0],reverse=True):dr.polygon(pts,fill=col)
  panel('stale',(6,321));panel('correct',(270,321))
  dr.text((18,190),'Same curve, unchanged normals',fill=(230,230,230))
  dr.text((283,190),'Same curve, rotated ribbon normals',fill=(230,230,230))
  buf=io.BytesIO();im.quantize(colors=128).save(buf,format='PNG');print(base64.b64encode(buf.getvalue()).decode())
visual()
