from monte_carlo import *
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

def vis_dyn():
 o,n,E0,E1=old_new('furnished',.45,0);J0,P0=table(o,13,819);J1,P1=table(n,13,819)
 B0=solveP(P0,o['rho'],E0);B1=solveP(P1,n['rho'],E1)
 full,fc=sample_paths(J0,J1,P0,P1,o['rho'],n['rho'],E0,E1,B0,'full',.72,2,6,891,True)
 pair,pc=sample_paths(J0,J1,P0,P1,o['rho'],n['rho'],E0,E1,B0,'paired',.72,0,4,827,True)
 full=full.mean(1);pair=pair.mean(1)
 lights=[([1.1,2.,2.45],np.array([4.6,4.,3.3])),([4.2,3.2,1.6],np.array([.6,1.2,2.2]))]
 panels=[('Current dense reference',B1),('Stale cached diffuse',B0),('Full diffuse path, ~27 rays/patch',full),('Paired correction, ~29 rays/patch',pair)]
 H=214;W=300;img=Image.new('RGB',(2*W,2*(H+25)),(18,20,22));dr=ImageDraw.Draw(img)
 for i,(name,a) in enumerate(panels):
  q=render(n,a,E1,lights,sz=(W,H));err=np.linalg.norm(a-B1)/np.linalg.norm(B1);print(name,'patch total L2',err,'negative patch values',np.count_nonzero(a<0),flush=True)
  q=np.maximum(0,q);q=np.clip((q/(q+.34))**(1/2.2),0,1)
  x=(i%2)*W;y=(i//2)*(H+25);img.paste(Image.fromarray(np.uint8(q*255)),(x,y+22));dr.text((x+6,y+4),name,fill='white')
 print('actual mean physical ray counts per patch',fc*6,pc*4,flush=True)
 b=io.BytesIO();img.quantize(colors=160).save(b,format='PNG',optimize=True);print('IMAGE '+base64.b64encode(b.getvalue()).decode(),flush=True)
if __name__=='__main__':vis_dyn()
