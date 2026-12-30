from compression import *

from PIL import Image,ImageDraw
import io,base64
def cg(sc,K,E,start,target):
 A=sc['A'];rho=sc['rho'];q=np.max(rho*(K.sum(1)/A)[:,None]);out=[];iterations=[];res=[]
 for ch in range(3):
  D=np.sqrt(A/rho[:,ch]);H=1/D;b=D*E[:,ch];x=D*start[:,ch]
  def mat(z):return z-H*(K@(H*z))
  r=b-mat(x);p=r.copy();vv=r@r;count=1
  for i in range(100):
   if np.max(np.abs(r/D))<=(1-q)*target:break
   a=mat(p);count+=1;step=vv/(p@a);x+=step*p;r-=step*a
   vnew=r@r;p=r+(vnew/vv)*p;vv=vnew
  out.append(x/D);iterations.append(count);res.append(np.max(abs(r/D))/(1-q))
 return np.stack(out,1),np.array(iterations),max(res)
def render(sc,B,sz=(230,170)):
 W,H=sz;eye=np.array([.85,.7,1.55]);f=np.array([4.6,2.5,1.3])-eye;f=f/np.linalg.norm(f);right=np.cross(f,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,f)
 y,x=np.mgrid[:H,:W];d=f[None,None,:]+(.85*(2*(x+.5)/W-1))[...,None]*right +(.85*H/W*(1-2*(y+.5)/H))[...,None]*up
 d=d.reshape(-1,3);d/=np.linalg.norm(d,axis=1)[:,None];origin=np.broadcast_to(eye,d.shape)
 idx,_=hit(sc,origin,d);rgb=np.where(idx[:,None]>=0,B[np.maximum(0,idx)]/np.pi,0).reshape(H,W,3)
 return rgb
def run():
 for name in ['furnished','alcove']:
  sc=scene(name);K=build(sc,14,197);E=sources(sc,name)[:16];B=[exact(sc,K,x) for x in E];F=K/sc['A'][:,None];rho=sc['rho'];W,grp,gs=responses(sc,K);nz=np.count_nonzero(K)
  Kc,sv,sv2,blocks,stored,visits,cnz,exnz,rej=compress(sc,K,.012)
  exact_work=0;comp_work=0;cert_work=0;iters=[];prev=np.zeros_like(E[0]);prev_tail=np.zeros_like(prev);rs=[]
  for e,ref in zip(E,B):
   scale=np.max(ref);target=scale*.0002
   x,ie,eb=cg(sc,K,e,prev,target);prev=x.copy()
   t1=rho*(F@e);t2=rho*(F@t1);tail,it,rb=cg(sc,Kc,t2,prev_tail,target);prev_tail=tail.copy()
   y=e+t1+tail
   approx_res=abs(t2+rho*((Kc/sc['A'][:,None])@tail)-tail)
   er=error_bound(sc,blocks,tail)+approx_res;bound=prop(W,grp,gs,er)
   exact_work+=nz*ie.sum()
   comp_work+=6*nz+visits*it.sum()
   # conservative bound work scalar visits: per-channel source range and gamma weighted factor
   cert_work+=3*sum(2*(len(z[0])+len(z[1])) for z in blocks)+W.size
   iters.append((ie,it))
   rs.append([np.linalg.norm(x-ref)/np.linalg.norm(ref-e),np.linalg.norm(y-ref)/np.linalg.norm(ref-e),np.max(abs(y-ref))/scale,np.max(bound)/scale,np.max(abs(x-ref))/scale,np.max(abs(y-ref)-bound)])
  r=np.array(rs);print(name,'CG counts mean exact,compressed tail',np.array(iters).mean((0,2)),'exact work',exact_work,'compressed incl2 bounces',comp_work,'+certificate',comp_work+cert_work,'ratio incl certificate',(comp_work+cert_work)/exact_work,'mean errors and maxbound',r.mean(0),'max',r.max(0),flush=True)
  if name=='furnished':
   e=E[9];ref=B[9];approx,_=solve_tail(sc,K,Kc,e,2);x=e.copy()
   for j in range(2):x=e+rho*(F@x)
   panels=[('Direct only',render(sc,e)),('Two bounces',render(sc,x)),('Many-bounce dense',render(sc,ref)),('Compressed tail',render(sc,approx))]
   im=Image.new('RGB',(230*2,196*2),(18,20,22));dr=ImageDraw.Draw(im)
   for j,(title,a) in enumerate(panels):
    q=np.clip((a/(a+0.4))**(1/2.2),0,1);p=Image.fromarray(np.uint8(q*255));i=(j%2)*230;y=(j//2)*196;im.paste(p,(i,y+20));dr.text((i+5,y+4),title,fill='white')
   b=io.BytesIO();im.save(b,format='PNG',optimize=True);print('IMAGE '+base64.b64encode(b.getvalue()).decode(),flush=True)
if __name__=='__main__':run()
