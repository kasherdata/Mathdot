import numpy as np,json
from study import *
from guard import exact_error,exact_oblique
def globaldir(u,v,D,hb,b):
 h,hq,hs=qs(D[...,2],hb);B=design(u,v,D[...,2]);c=np.linalg.lstsq(B.reshape(-1,9),D[...,:2].reshape(-1,2),rcond=1e-10)[0].astype(np.float32).astype(float);P=design(u,v,h)@c;r=D[...,:2]-P;R,I,s=qs(r,b);out=np.concatenate([P+R,h[...,None]],-1)
 return out,sizes([(hq,hb),(I,b)],hs.astype(np.float32).tobytes()+c.astype(np.float32).tobytes()+s.astype(np.float32).tobytes()),(hq,hs,c,I,s)
def decode_float32(u,v,params,hb,b):
 hq,hs,c,I,s=params;u=u.astype(np.float32);v=v.astype(np.float32);h=(hq.astype(np.float32)/np.float32((1<<(hb-1))-1))*np.float32(hs)
 F=np.stack([np.ones_like(u),u,v,h,h*u,h*v,(h*u)*v,(h*u)*u,(h*v)*v],-1).astype(np.float32);Q=np.zeros(u.shape+(2,),np.float32)
 for j in range(9):Q=Q+F[...,j,None]*c[j].astype(np.float32)
 if b:Q=Q+(I.astype(np.float32)/np.float32((1<<(b-1))-1))*s.astype(np.float32)
 return np.concatenate([Q,h[...,None]],-1)
def bend(P,a):
 x,y,z=P[...,0],P[...,1],P[...,2];ang=x/a;return np.stack([(a+z)*np.sin(ang),y,(a+z)*np.cos(ang)-a],-1)
def run():
 for k in ['constant','varying','chip','shear','ornate','ornate_chip']:
  u,v,B,D,P,F,ob=source(k);good=[]
  for hb in [10,12,14,16]:
   for b in [0,4,6,8,10,12]:
    X,sz,par=globaldir(u,v,D,hb,b);Q=B+X;a=metrics(P,Q,F);g=projection(Q,ob)
    if a['eligible'] and g['projected_mu']>.0625:good.append((hb,b,sz,a,g,Q,par))
  if not good:continue
  for tag,score in [('raw','raw'),('zlib','zlib')]:
   hb,b,sz,a,g,Q,par=min(good,key=lambda z:z[2][score]);E=exact_error(P,Q,F);G=exact_oblique(Q,ob);X=decode_float32(u,v,par,hb,b);Qf=(B.astype(np.float32)+X).astype(float);Ef=exact_error(P,Qf,F);Gf=exact_oblique(Qf,ob)
   print(json.dumps(dict(kind=k,method='global_'+tag,hbits=hb,rbits=b,**sz,**a,**g,exact=E,oblique=G,fp32=metrics(P,Qf,F),fp32_exact=Ef,fp32_oblique=Gf)),flush=True)
   np.save(k+'.global_'+tag+'.npy',Q)
  if k in ['ornate','ornate_chip','constant','shear']:
   # Explicit known cylindrical base deformation of actual chart vertices, reverify piecewise linear triangles.
   hb,b,sz,a,g,Q,par=min(good,key=lambda z:z[2]['raw'])
   for radius in [.4,.8,1.6]:
    Pr=bend(P,radius);Qr=bend(Q,radius);E=exact_error(Pr,Qr,F);G=exact_oblique(Pr,ob);G2=exact_oblique(Qr,ob)
    print(json.dumps(dict(kind=k,method='curved_base',radius=radius,source_oblique=G,decoded_oblique=G2,exact_errors=E,**metrics(Pr,Qr,F))),flush=True)
if __name__=='__main__':run()
