from blocks import *
def visible_patch(E,n,v,l,kind):
 x=np.linspace(0,4,n,endpoint=False)+2/n;y=np.linspace(0,4,n,endpoint=False)+2/n;X,Y=np.meshgrid(x,y);Q0=np.c_[X.ravel(),Y.ravel(),np.zeros(X.size)]
 if kind=='geom':
  # intersect real periodic heightfield from camera along negative view, first bracket.
  O=Q0+v*2.;D=-v;T=np.arange(len(O));lo=np.zeros(len(O));hi=np.full(len(O),2.);last=lo.copy();found=np.zeros(len(O),bool)
  def fun(t):
   p=O+t[:,None]*D;return p[:,2]-geom(E,p[:,0],p[:,1])
  f=fun(lo)
  for i in range(1,129):
   t=np.full(len(O),2*i/128);g=fun(t);q=~found&(f>=0)&(g<=0);lo[q]=last[q];hi[q]=t[q];found|=q;f=g;last=t
  for _ in range(20):
   b=(lo+hi)/2;g=fun(b);lo=np.where(g>=0,b,lo);hi=np.where(g<0,b,hi)
  P=O+((lo+hi)/2)[:,None]*D
 else:P=Q0
 z,N,T,B,A,cls,C,dx,dy=geom(E,P[:,0],P[:,1],True);S=dict(x=P[:,0],y=P[:,1],z=z,N=N,T=T,B=B,A=A,cls=cls,C=C)
 al=direction_factor(E,S,l) if kind=='geom' else np.maximum(0,N@l)
 # ordinary flat normal map sample may show back-facing micro normals; local BRDF zero where physically invalid.
 return (local_brdf(E,N,T,B,C,v,l)*al[:,None]).reshape(n,n,3)
def drawcurve(dr,x0,y0,W,H,series,labels,colors):
 vmax=max(np.max(v) for v in series);vmax=max(vmax,1e-10)
 for i in range(5):dr.line((x0,y0+i*H/4,x0+W,y0+i*H/4),fill=(44,46,49),width=1)
 for v,co in zip(series,colors):
  xx=x0+np.linspace(0,W,len(v));yy=y0+H*(1-v/vmax);dr.line(list(zip(xx,yy)),fill=co,width=2)
 dr.text((x0,y0+H+3),'light azimuth 0 -> 360 deg',fill='white');dr.text((x0,y0-13),f'peak {vmax:.3g}',fill='white')
def vis():
 E=fabric('silk');S=grid(E,64);n=180;W=4*n;H=2*(n+20)+260;img=Image.new('RGB',(W,H),(19,20,23));dr=ImageDraw.Draw(img)
 views=[dvec(50,15),dvec(70,0)]
 for j,v in enumerate(views):
  for k,l in enumerate([dvec(50,195),dvec(50,285)]):
   A=visible_patch(E,n,v,l,'geom');B=visible_patch(E,n,v,l,'normal');print('visual close',j,k,'normal map vs real rays',np.linalg.norm(A-B)/np.linalg.norm(A),flush=True)
   for i,(name,Q) in enumerate([('Normal mapped',B),('Explicit yarn rays',A)]):
    x=(2*k+i)*n;y=j*(n+20);dr.text((x+2,y+4),name,fill='white');q=np.clip((Q/(Q+.20))**(1/2.2),0,1);img.paste(Image.fromarray(np.uint8(q*255)),(x,y+20))
 t,w=lagfit(6,128);th,ph,D,A=build_table(E,S,20);X,ww=make_features(E,S,D,A,t);U=lowbasis(X,ww,16);C=(X@U).reshape(len(th),len(ph),len(t),U.shape[1]).astype(np.float16).astype(float);HH=htable(E,S,U,3);T=direct_table(E,S,16)
 # Fitted macro using independent training pairs.
 data=[]
 for v,l in direction_set():
  av=direction_factor(E,S,v);al=direction_factor(E,S,l);h,dh,F,a,q,x,y=exact_spec(E,S,v,l,av,al,t,w);tot=render_pair(E,S,v,l,av,al).mean(0);data.append((v,l,h,a,q,x,y,dh,F,tot))
 _,coef=fitmacro(E,data);settings=[(.04,.08),(.04,.2),(.06,.4),(.1,.1),(.1,.3),(.15,.5),(.25,.25),(.3,.6),(.5,.5),(.7,.9)]
 for j,az in enumerate([0,45]):
  v=dvec(55,az);av=direction_factor(E,S,v);actual=[];fact=[];tab=[];macro=[]
  for p in np.linspace(0,360,181):
   l=dvec(55,p);al=direction_factor(E,S,l);h,dh,F,a,q,x,y=exact_spec(E,S,v,l,av,al,t,w);da=lookup(C,th,ph,v);db=lookup(C,th,ph,l);M=hlookup(HH,h,U.shape[1]);f=max(0,F*np.sum(w*np.einsum('ki,ij,kj->k',da,M,db)));actual.append(a);fact.append(f);tab.append(direct_lookup(T,v,l));features=[]
   for at,ab in settings:
    for tt in [np.array([[1.,0,0]]),np.array([[0.,1,0]])]:
     N0=np.array([[0.,0,1.]]);B0=np.cross(N0,tt);Ee=replace(E,rough_t=at,rough_b=ab,sheen=0)
     features.append(local_brdf(Ee,N0,tt,B0,np.zeros((1,3)),v,l)[0,0]*l[2])
   macro.append(np.array(features)@coef)
  curves=[np.array(x) for x in [actual,fact,tab,macro]];print('visual sweep',az,'factor/table/macro rel L2',[rel2 if False else np.linalg.norm(x-curves[0])/np.linalg.norm(curves[0]) for x in curves[1:]],flush=True)
  x=j*(W//2)+10;y=2*(n+20)+38;dr.text((x,y-30),f'view az {az} deg, light theta55',fill='white');drawcurve(dr,x,y,W//2-20,165,curves,[],[(255,255,255),(80,220,180),(240,160,65),(190,110,240)])
 dr.text((10,H-18),'white: true yarn  green: H-factor  orange: 4D table  purple: fitted macro',fill='white')
 b=io.BytesIO();img.quantize(colors=224).save(b,format='PNG',optimize=True);print('IMAGE '+base64.b64encode(b.getvalue()).decode(),flush=True)
if __name__=='__main__':vis()
