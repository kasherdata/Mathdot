from field import *
def anisotropic_macro(E,v,l,varx,vary):
 h=unit(v+l);f=fres(E,v,h)/(4*v[2]);out=0.
 for a,w in zip(E.alpha,E.weights):
  ax=np.sqrt(min(1,a*a+2*varx));ay=np.sqrt(min(1,a*a+2*vary))
  D=1/(PI*ax*ay*((h[0]/ax)**2+(h[1]/ay)**2+h[2]**2)**2)
  av=np.sqrt(1+((ax*v[0])**2+(ay*v[1])**2)/v[2]**2);al=np.sqrt(1+((ax*l[0])**2+(ay*l[1])**2)/l[2]**2)
  out+=w*D*2/(av+al)
 return f*out
def geom_wrinkle(E,x,y,amplitude,wavelength):
 h,N,A,mask,dx,dy=geom(E,x,y);ph=2*PI*x/wavelength
 h-=amplitude*wavelength/(2*PI)*np.cos(ph);dx+=amplitude*np.sin(ph)
 A=np.sqrt(1+dx*dx+dy*dy);N=unit(np.stack([-dx,-dy,np.ones_like(dx)],-1))
 return h,N,A
def wrinklev(E,X,Y,H,N,d,amp,wave):
 vis=N@d>0;r=np.linalg.norm(d[:2])
 if r<1e-12:return vis
 t=d[2]/r;u=d[:2]/r;top=amp*wave/(2*PI)
 for k in np.arange(.006,(top-H.min())/max(1e-20,t)+.006,.006):
  active=vis&(H+k*t<top)
  if not np.any(active):break
  q=geom_wrinkle(E,X[active]+k*u[0],Y[active]+k*u[1],amp,wave)[0]
  ids=np.flatnonzero(active);vis.ravel()[ids[q>H[active]+k*t+2e-6]]=False
 return vis
def chart(E,v,l,amp,tab,K,N,area,exact=False):
 out=0.
 for w in amp*np.cos((np.arange(K)+.5)*PI/K):
  n=unit(np.array([-w,0,1.]));T=unit(np.array([1.,0,w]));B=np.array([0.,1,0])
  A=np.stack([T,B,n]);vv=A@v;ll=A@l
  if not admitted(E,vv,ll):return np.nan
  z=spec_ref(E,vv,ll,N,area) if exact else eval_bake(E,vv,ll,tab,2)
  out+=z*np.sqrt(1+w*w)*vv[2]/v[2]/K
 return out
def run_wrinkle():
 for name in ['medium','oily']:
  E=preset(name);N0,A0,_=sample_normals(E.rho,48,256);tab=bake(E,2,1.,True);s,w=slope_nodes(E.rho,64);var=E.fraction*np.dot(w,s*s)/2
  for wave in [4.,12.]:
   # phase-correlated actual pore + directional wrinkle geometry; 32 samples per pitch.
   nx=int(wave*40);xx=(np.arange(nx)+.5)*wave/nx-wave/2;X,Y=np.meshgrid(xx,xx)
   for amp in [.03,.10,.25,.45]:
    H,N,A=geom_wrinkle(E,X,Y,amp,wave);S=maxslope(E.rho)+amp
    refs=[];preds=[];refuse=0;geomerr=[]
    for v,l in slab_pairs(15,128):
     if min(v[2]-S*np.linalg.norm(v[:2]),l[2]-S*np.linalg.norm(l[:2]))<=0:continue
     ref=np.mean(image_spec(E,N,A,v,l));a=chart(E,v,l,amp,tab,4,N0,A0);b=chart(E,v,l,amp,tab,8,N0,A0);c=chart(E,v,l,amp,tab,24,N0,A0,True)
     if not np.isfinite(a+b+c):refuse+=1;continue
     refs.append(ref);preds.append([a,b,c,anisotropic_macro(E,v,l,var+amp*amp/2,var)])
    R=np.array(refs);P=np.array(preds);err=np.linalg.norm(P-R[:,None],axis=0)/max(1e-20,np.linalg.norm(R));m=np.max(abs(P-R[:,None])/np.maximum(1e-20,R[:,None]),axis=0)
    print('wrinkle',name,wave,amp,'accepted',len(R),'local chart refuses',refuse,'chart4/chart8/chart24 exact rot/aniso L2',err,'max rel',m,flush=True)
    for tv,tl in [(35,35),(70,65),(83,80)]:
     v,l=vec(tv,0),vec(tl,160);V=wrinklev(E,X,Y,H,N,v,amp,wave);L=wrinklev(E,X,Y,H,N,l,amp,wave);vis=V&L;normal=image_spec(E,N,A,v,l);r=normal*vis
     print('wrinkle rays',name,wave,amp,tv,tl,'cone',min(v[2]-S*np.linalg.norm(v[:2]),l[2]-S*np.linalg.norm(l[:2]))>0,'visibility',vis.mean(),'normal vs real relative',np.linalg.norm(normal-r)/max(1e-20,np.linalg.norm(r)),flush=True)
if __name__=='__main__':run_wrinkle()
