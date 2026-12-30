from lut import *
from PIL import Image,ImageDraw
import io,base64
def geom(E,x,y):
 R=np.sqrt(E.fraction/PI);u=(x-np.floor(x+.5))/R;v=(y-np.floor(y+.5))/R;q=u*u+v*v;a=np.maximum(0,1-q)
 h=-E.rho*R*a**3;dx=6*E.rho*u*a*a;dy=6*E.rho*v*a*a
 A=np.sqrt(1+dx*dx+dy*dy);N=unit(np.stack([-dx,-dy,np.ones_like(dx)],-1))
 return h,N,A,q<1,dx,dy
def surface(E,N=256):
 x=(np.arange(N)+.5)/N-.5;X,Y=np.meshgrid(x,x);return X,Y,geom(E,X,Y)
def rayvis(E,X,Y,H,N,d,step=.003):
 vis=(N@d)>0
 if d[2]<=0:return np.zeros_like(vis)
 r=np.linalg.norm(d[:2])
 if r<1e-12:return vis
 t=d[2]/r;u=d[:2]/r
 for k in np.arange(step,(-H.min())/t+step,step):
  active=vis&(H+k*t<0)
  if not np.any(active):break
  h=geom(E,X[active]+k*u[0],Y[active]+k*u[1])[0]
  ids=np.flatnonzero(active);vis.ravel()[ids[h>H[active]+k*t+1e-7]]=False
 return vis
def image_spec(E,N,A,v,l,vis=None):
 h=unit(v+l);cv=N@v;cl=N@l;g=np.zeros_like(cv)
 for a,w in zip(E.alpha,E.weights):g+=w*Dggx(N@h,a)*np.where((cv>0)&(cl>0),2/(smith(cv,a)+smith(cl,a)),0.)
 out=g*A*fres(E,v,h)/(4*max(1e-20,v[2]))
 return out if vis is None else out*vis
def period_integral(X,y,a,b):
 # Integral of periodic piecewise-constant samples on [a,b] with unit period, left boundary at -.5.
 N=X.shape[0]
 def prim(x):
  z=x+.5;n=np.floor(z);t=z-n;i=min(N-1,int(np.floor(t*N)));f=t*N-i
  return n*np.mean(X,axis=0)+(np.sum(X[:i],axis=0)+f*X[i])/N
 return prim(b)-prim(a)
def box(X,xc,yc,w,h):
 # array first axis y, second x.
 a=period_integral(X,0,yc-h/2,yc+h/2)
 return period_integral(a,0,xc-w/2,xc+w/2)/(w*h)
def overlap_count(x,y,w,h,R):
 # Center lattice in integer coordinates. Bounding rectangles may overcount, only conservative.
 def count(a,b):return max(0,int(np.floor(b+1e-12)-np.ceil(a-1e-12)+1))
 expand=count(x-w/2-R,x+w/2+R)*count(y-h/2-R,y+h/2+R)
 full=count(x-w/2+R,x+w/2-R)*count(y-h/2+R,y+h/2-R) if min(w,h)>=2*R else 0
 return max(0,expand-full)
def field_test():
 rng=np.random.default_rng(240)
 for name in ['fine','medium','oily','deep']:
  E=preset(name);X,Y,G=surface(E,256);H,N,A,mask,dx,dy=G;R=np.sqrt(E.fraction/PI)
  tab=bake(E,2,2.,True);pore=preset(name);pore.fraction=1.;base=preset(name);base.fraction=0.
  for tv,tl,phi in [(25,25,180),(55,50,165),(75,65,180),(83,80,170)]:
   v,l=vec(tv,0),vec(tl,phi);av=rayvis(E,X,Y,H,N,v);al=rayvis(E,X,Y,H,N,l);rv=image_spec(E,N,A,v,l,av&al);normal=image_spec(E,N,A,v,l)
   print('field geometry',name,tv,tl,'cone',admitted(E,v,l),'visibility fraction',np.mean(av&al),'normal vs shadow relative',np.linalg.norm(normal-rv)/max(1e-20,np.linalg.norm(rv)),flush=True)
   if not admitted(E,v,l):continue
   total=eval_bake(E,v,l,tab,2);basev=macro(base,v,l);porev=(total-(1-E.fraction)*basev)/E.fraction
   # high sample measured whole period average, separate from macro approximation.
   exactpore=(rv.mean()-(1-np.mean(mask))*basev)/np.mean(mask)
   cap=fres(E,v,unit(v+l))/(4*v[2])*np.sqrt(1+maxslope(E.rho)**2)*sum(w/(PI*a*a) for a,w in zip(E.alpha,E.weights))
   for width,height in [(.25,.25),(.6,.6),(1,1),(1.4,2.2),(2,2),(4.3,2.6),(8,8)]:
    errs=[];viol=0;admit=0;bounds=[]
    for i in range(32):
     xc,yc=rng.uniform(-.5,.5,2);truth=box(rv,xc,yc,width,height);f=box(mask.astype(float),xc,yc,width,height)
     pred=(1-f)*basev+f*porev;ideal=(1-f)*basev+f*exactpore
     nn=unit(box(N,xc,yc,width,height));vx=box(dx,xc,yc,width,height);vy=box(dy,xc,yc,width,height)
     var=max(0,box(dx*dx+dy*dy,xc,yc,width,height)-vx*vx-vy*vy)
     h=unit(v+l);cv=nn@v;cl=nn@l
     mm=0.
     for a,w in zip(E.alpha,E.weights):
      aa=np.sqrt(min(1,a*a+var));mm+=w*Dggx(nn@h,aa)*(2/(smith(cv,aa)+smith(cl,aa)) if min(cv,cl)>0 else 0.)
     mip=fres(E,v,h)/(4*v[2])*mm
     # point shading uses analytic local normal and area at center.
     _,np0,ap,_,_,_=geom(E,np.array(xc),np.array(yc));point=image_spec(E,np0,ap,v,l)
     partial=min(1,overlap_count(xc,yc,width,height,R)*PI*R*R/(width*height))
     # exact full-period cancellation for axis-aligned integer widths. Bound on partial-pore term uses complete disk overcount.
     if abs(width-round(width))<1e-12 and abs(height-round(height))<1e-12:partial=0.
     bound=partial*cap
     # grid sampled model differs slightly from true continuum; pointwise sampled cap is valid, allow spatial discretization tolerance.
     viol+=int(abs(truth-ideal)>bound+2e-5)
     bounds.append(bound);admit+=int(bound<=.05*max(1e-20,truth))
     errs.append([truth,pred,ideal,mip,point,total])
    Z=np.array(errs);dr=np.linalg.norm(Z[:,0]);e=np.linalg.norm(Z[:,1:]-Z[:,0,None],axis=0)/dr
    print('footprint',name,tv,tl,width,height,'coverage LUT/coverage exact/moment mip/point/uniform L2',np.round(e,6),'boundary approx violations',viol,'5% admits',admit,'mean bound',np.mean(bounds),flush=True)
def render_visual():
 E=preset('medium');X,Y,G=surface(E,384);H,N,A,mask,dx,dy=G;tab=bake(E,2,2.,True)
 img=Image.new('RGB',(960,730),(20,22,27));dr=ImageDraw.Draw(img)
 dr.text((8,8),'Authored synthetic pore field: actual local geometry, filtering and coarse pore response',fill=(235,235,235))
 for j,(tv,tl,phi) in enumerate([(35,30,180),(55,50,165),(75,65,180)]):
  v,l=vec(tv,0),vec(tl,phi);q=image_spec(E,N,A,v,l,rayvis(E,X,Y,H,N,v)&rayvis(E,X,Y,H,N,l));gg=image_spec(E,N,A,v,l)
  norm=max(.001,np.quantile(q,.99));vals=[q,gg,np.full_like(q,eval_bake(E,v,l,tab,2)) if admitted(E,v,l) else np.full_like(q,np.nan)]
  for i,z in enumerate(vals):
   if np.any(~np.isfinite(z)):continue
   # Neutral synthetic pigment with constant diffuse base, only spec differs.
   base=np.array([.24,.17,.14]);rgb=np.clip((base[None,None,:]+z[:,:,None]/norm*.65),0,1)**(1/2.2)
   im=Image.fromarray(np.uint8(rgb*255)).resize((310,215),Image.Resampling.BILINEAR);img.paste(im,(5+320*i,40+230*j))
  dr.text((5,258+230*j),f'view {tv}, light {tl}; cone {admitted(E,v,l)}',fill=(240,240,240))
 for i,t in enumerate(['Actual pore rays','Normal map only','Coarse average (refused if outside cone)']):dr.text((5+320*i,24),t,fill=(235,235,235))
 buf=io.BytesIO();img.save(buf,format='PNG');print('IMAGE '+base64.b64encode(buf.getvalue()).decode(),flush=True)
if __name__=='__main__':field_test();render_visual()
