from area import *
def color_texture(E,q):
 r=np.linalg.norm(q,axis=1);ang=np.arctan2(q[:,1],q[:,0]);u=np.clip((r-E.pupil)/(E.radius-E.pupil),0,1)
 wave=.22*np.sin(87*ang+6*np.sin(3*ang)+8*u)+.15*np.sin(143*ang-12*u)+.12*np.cos(43*ang+18*u)+.1*np.sin(31*ang+39*u)
 bands=.38+.28*np.exp(-((u-.24)/.18)**2)-.13*np.exp(-((u-.8)/.1)**2)
 base=np.clip(bands+wave,0.06,1.)
 a=np.stack([.09+.22*base,.19+.48*base,.21+.52*base],1)
 inner=np.exp(-((u-.16)/.16)**2);a=a*(1-.52*inner[:,None])+inner[:,None]*np.array([.19,.15,.05])
 a*=np.clip(1.0-.8*np.exp(-((u-1)/.075)**2),.18,1.)[:,None]
 return a
def visible(E,view,I,light,az=0,n=192):
 x=np.linspace(-7.65,7.65,n);X,Y=np.meshgrid(x,x);theta=np.deg2rad(view);V=np.array([np.sin(theta),0,np.cos(theta)]);S=np.array([np.cos(theta),0,-np.sin(theta)]);O=20*V+X.ravel()[:,None]*S+Y.ravel()[:,None]*np.array([0,1,0]);D=np.broadcast_to(-V,O.shape)
 P,valid=inter(E.A,O,D);R,T,ok=trace_after(E,P,D);ok&=valid
 L=lightdirs(light,np.zeros((1,2)),0.,az)[0]
 # simple scleral sphere background, not an actual human anatomy model.
 C=np.array([0.,0.,-7.8]);V0=O-C;b=2*np.sum(V0*D,1);c=np.sum(V0*V0,1)-10.8**2;disc=b*b-4*c;t=(-b-np.sqrt(np.maximum(0,disc)))/2;S0=O+t[:,None]*D;Ns=unit(S0-C);base=np.maximum(0,Ns@L)*.7+.12
 out=np.tile([.81,.75,.69],(len(O),1))*base[:,None];out[disc<0]=.008
 r=np.linalg.norm(R[:,:2],axis=1);ia=(R[:,0]/E.radius+1)*len(I)/2-.5;ja=(R[:,1]/E.radius+1)*len(I)/2-.5
 illum=map_coordinates(I,[ja,ia],order=1,mode='constant',cval=0);area=np.sqrt(1+(2*E.bow/E.radius**2*r)**2)
 iris=color_texture(E,R[:,:2]);radiance=iris*(.065+.94*illum[:,None]/area[:,None])*(T/E.n2**2)[:,None];radiance[r<E.pupil]=np.array([.006,.007,.008])*T[r<E.pupil,None]
 out[ok]=radiance[ok]
 # identical illustrative clear corneal reflection highlight in all comparisons.
 N=normal_at(E.A,P);_,tr,v=snell(D,N,1,E.n1);mirror=D-2*np.sum(D*N,1)[:,None]*N;cos=np.clip(mirror@L,-1,1);spec=np.exp((cos-1)/.0032)*(1-tr)*6.0
 out[valid]+=spec[valid,None]*np.array([1.,.97,.9])
 # common display mapping, no individual exposure fitting
 return np.clip((np.maximum(0,out)/(np.maximum(0,out)+.32))**(1/2.2),0,1).reshape(n,n,3)
def vis():
 E=eye();n=96;soft=1.;atlas={a:image(E,a,n=n,pow2=19,soft=soft,seed=511)[0] for a in np.arange(0,90.01,10)}
 # 90° extra endpoint and sparse interpolation
 size=192;img=Image.new('RGB',(size*4,2*(size+20)+2*(96+15)),(15,17,19));dr=ImageDraw.Draw(img)
 for j,(view,th,az) in enumerate([(0,35,20),(35,75,-25)]):
  A,f=image(E,th,n=n,pow2=20,soft=soft,seed=716,az=az);B,_=image(eye('sphere'),th,n=n,pow2=20,soft=soft,seed=716,az=az);L=rotmap(E,base_lambert(E,th,n),az);C=sample_atlas(E,atlas,th,az)
  panels=[('Lambert convention',L),('Sphere optics',B),('Exact authored',A),('10deg atlas',C)];m=mask(E,n);print('visual',view,th,az,'raw fields',[(name,rel(v,A,m)) for name,v in panels],flush=True)
  yy=j*(size+20+96+15)
  for i,(name,val) in enumerate(panels):
   a=visible(E,view,val,th,az,n=size);xx=i*size;img.paste(Image.fromarray(np.uint8(a*255)),(xx,yy+20));dr.text((xx+4,yy+3),name,fill='white')
   u=np.clip(val/1.35,0,1)*mask(E,n,False);g=np.stack([u,.8*u,.6*u],2);img.paste(Image.fromarray(np.uint8(g*255)).resize((size,96),Image.Resampling.NEAREST),(xx,yy+size+25))
 b=io.BytesIO();img.quantize(colors=224).save(b,format='PNG',optimize=True);print('IMAGE '+base64.b64encode(b.getvalue()).decode(),flush=True)
if __name__=='__main__':vis()
