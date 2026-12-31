"""High-resolution same-source authored seam masks and geometry-height projection.
No baked illumination; local chart metric approximates physical UV footprint.
"""
from pathlib import Path
import sys,numpy as np
from PIL import Image
from design import *
W,H=2048,1024;AA=.00009
def raster(paths,radii,lifts,kind):
 A=np.zeros((H,W),np.float32);Z=np.zeros_like(A)
 for pts,rad,hl in zip(paths,radii,lifts):
  for i in range(len(pts)-1):
   a,b=pts[i],pts[i+1];r=float(rad);uvm=.5*(a+b);u,v=uvm;eps=1e-5
   J=np.column_stack([(panel(u+eps,v)-panel(u-eps,v))/(2*eps),(panel(u,v+eps)-panel(u,v-eps))/(2*eps)])
   # Local surface metric, stronger than fixed rectangular UV scaling.
   sv=np.linalg.svd(J,compute_uv=False);pad=np.array([(r+AA)/sv[-1]+2/W,(r+AA)/sv[-1]+2/H])
   lo=np.maximum(0,np.floor((np.minimum(a,b)-pad)*[W,H]).astype(int));hi=np.minimum([W-1,H-1],np.ceil((np.maximum(a,b)+pad)*[W,H]).astype(int))
   ii=np.arange(lo[0],hi[0]+1);jj=np.arange(lo[1],hi[1]+1)
   U,V=np.meshgrid((ii+.5)/W,(jj+.5)/H);X=(U-a[0]);Y=(V-a[1]);G=J.T@J;d=b-a
   t=np.clip((X*(G@d)[0]+Y*(G@d)[1])/max(1e-20,d@G@d),0,1);X-=t*d[0];Y-=t*d[1];dist=np.sqrt(np.maximum(0,G[0,0]*X*X+2*G[0,1]*X*Y+G[1,1]*Y*Y))
   mask=np.clip((r+AA-dist)/(2*AA),0,1)
   if kind=='welt':height=.00065+.00120*np.sqrt(np.maximum(0,1-(dist/r)**2))
   elif kind=='thread':height=(1-t)*hl[i]+t*hl[i+1]+r*np.sqrt(np.maximum(0,1-(dist/r)**2))
   else:height=np.zeros_like(dist)
   height=np.maximum(0,height)*mask
   # PNG top rows correspond v=1 in Blender.
   iy=H-1-jj;sel=np.ix_(iy,ii);A[sel]=np.maximum(A[sel],mask);Z[sel]=np.maximum(Z[sel],height)
 return A,Z
def save(p,name,a,z):
 Image.fromarray(np.rint(a*255).astype(np.uint8)).save(p/(name+'_mask.png'))
 Image.fromarray(np.rint(np.clip(z/.003,0,1)*65535).astype(np.uint16)).save(p/(name+'_height.png'))
def run():
 p=Path(sys.argv[1]);p.mkdir(exist_ok=True)
 welt,seam,stitches,L1,L2,pitch=setup()
 Wp=np.vstack([welt,welt[0]])
 A,Z=raster([Wp],[.00230],[np.zeros(len(Wp))],'welt');save(p,'welt',A,Z)
 T=[x[0] for x in stitches];R=[x[1] for x in stitches];L=[x[2] for x in stitches];A,Z=raster(T,R,L,'thread');save(p,'thread',A,Z)
 # Same dark stitch-root marks for all variants; near-circular points.
 ends=[np.stack([q[i],q[i]+np.array([1e-8,0])]) for q in T for i in [0,-1]]
 A,Z=raster(ends,[.00055]*len(ends),[np.zeros(2)]*len(ends),'hole');save(p,'hole',A,Z)
 print('BAKE',W,H,'stitches',len(stitches),'pitch_mm',pitch*1000,'welt_len',L1,'seam_len',L2,flush=True)
if __name__=='__main__':run()
