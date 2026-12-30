from compression import *

from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates
import io,base64
def render(sc,B,E,lights,sz=(300,214)):
 W,H=sz;eye=np.array([.78,.46,1.53]);look=np.array([4.5,2.4,1.25]);f=look-eye;f/=np.linalg.norm(f);right=np.cross(f,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,f)
 yy,xx=np.mgrid[:H,:W];d=f[None,None,:]+(.8*(2*(xx+.5)/W-1))[...,None]*right+(.8*H/W*(1-2*(yy+.5)/H))[...,None]*up;d=d.reshape(-1,3);d/=np.linalg.norm(d,axis=1)[:,None]
 origin=np.broadcast_to(eye,d.shape);idx,t=hit(sc,origin,d);valid=idx>=0;pos=origin+np.where(valid,t,0)[:,None]*d
 n=sc['N'][np.maximum(idx,0)];rho=sc['rho'][np.maximum(idx,0)];direct=np.zeros_like(pos)
 for loc,rgb in lights:
  ray=np.asarray(loc)-pos;dist=np.linalg.norm(ray,axis=1);direc=ray/np.maximum(dist[:,None],1e-12);c=np.maximum(0,np.sum(direc*n,axis=1));ii,tt=hit(sc,pos,direc);vis=tt>=dist-1e-5
  direct+=rho*rgb*((c*vis/np.maximum(.01,dist*dist))[:,None])
 # smooth indirect only within same explicitly known planar surface; same rule for all methods
 ind=np.zeros_like(pos);surf=sc['surf'][np.maximum(idx,0)]
 for k,r in enumerate(sc['rects']):
  j=np.flatnonzero(valid&(surf==k));u=(pos[j,r.a]-r.a0)/(r.a1-r.a0)*r.nu-.5;v=(pos[j,r.b]-r.b0)/(r.b1-r.b0)*r.nv-.5
  field=(B-E)[r.ids]
  for ch in range(3):ind[j,ch]=map_coordinates(field[:,:,ch],[u,v],order=1,mode='nearest')
 return ((direct+ind)/np.pi).reshape(H,W,3)
def vis():
 sc=scene('furnished',step=.40);K=build(sc,13,183)
 lights=[]
 for x in np.linspace(2.4,3.5,4):
  for y in np.linspace(1.4,2.4,4):lights.append(([x,y,2.85],np.array([7.5,6.6,5.5])/16))
 lights.append(([4.9,3.2,1.75],np.array([.35,.7,1.2])))
 E=direct(sc,lights,8);B=exact(sc,K,E);Kc,_,_,blocks,stored,visits,*_=compress(sc,K,.012);Y,_=solve_tail(sc,K,Kc,E,2);F=K/sc['A'][:,None];Z=E.copy()
 for j in range(2):Z=E+sc['rho']*(F@Z)
 p=[render(sc,b,E,lights) for b in [E,Z,B,Y]]
 print('rays render',p[0].shape,'compressed frame L2',np.linalg.norm(p[3]-p[2])/np.linalg.norm(p[2]),'2 bounce frame L2',np.linalg.norm(p[1]-p[2])/np.linalg.norm(p[2]),'max comp linear radiance error',np.max(abs(p[3]-p[2])),flush=True)
 H,W,_=p[0].shape;img=Image.new('RGB',(2*W,2*(H+25)),(18,20,22));dr=ImageDraw.Draw(img)
 for i,(name,a) in enumerate(zip(['Direct lighting only','Two-bounce diffuse','Dense multi-bounce reference','Compressed multi-bounce'],p)):
  # common exposure / curve, direct shadows physically traced; indirect interpolation matched all panels
  q=np.clip((a/(a+.34))**(1/2.2),0,1)
  x=(i%2)*W;y=(i//2)*(H+25);img.paste(Image.fromarray(np.uint8(q*255)),(x,y+22));dr.text((x+6,y+4),name,fill='white')
 b=io.BytesIO();img.save(b,format='PNG',optimize=True);print('IMAGE '+base64.b64encode(b.getvalue()).decode(),flush=True)
if __name__=='__main__':vis()
