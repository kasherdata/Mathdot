"""CPU diagnostic using actual Godot mesh vertices/normals/materials, camera
transforms, and live lighting state. Not native render: Gouraud direct light and
z-buffer approximation, no native exposure, shadows, AO, GI, DOF or bloom."""
import sys,json,math,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-10)
def render(data,shot,added=True,w=480,h=270):
 camera=np.array(shot['camera']);basis=np.array(shot['basis']);focal=h*.5/math.tan(math.radians(shot['fov'])*.5)
 bg=np.array(data['background']);image=np.empty((h,w,3),np.float32);image[:]=bg;zbuf=np.full((h,w),np.inf)
 sun=unit(np.array(data['sun_dir']));sun_color=np.array(data['sun_color'])*data['sun_energy']*.5
 ambient=np.array(data['ambient_color'])*data['ambient']
 lights=shot['lights'] if added else shot['lights'][-1:] if data['mode']=='tavern' else []
 for mesh in data['meshes']:
  p=np.array(mesh['points']);n=unit(np.array(mesh['normals']));indices=np.array(mesh['indices']).reshape(-1,3)
  view=unit(camera-p);cam=(p-camera)@basis.T;zz=-cam[:,2];safe=np.maximum(zz,.02)
  xy=np.stack([w*.5+cam[:,0]*focal/safe,h*.5-cam[:,1]*focal/safe],axis=1)
  base=np.array(mesh['color']);lum=ambient+np.maximum(n@sun,0)[:,None]*sun_color
  spec=np.zeros_like(lum)
  for light in lights:
   delta=np.array(light['pos'])-p;dist=np.linalg.norm(delta,axis=1);l=unit(delta)
   cutoff=np.maximum(0,1-(dist/light['radius'])**2)**2
   radiance=light['energy']*np.array(light['color'])*((cutoff/(.20+dist**2))[:,None])
   lum+=np.maximum(np.sum(n*l,axis=1),0)[:,None]*radiance
   spec+=np.maximum(np.sum(n*unit(l+view),axis=1),0)[:,None]**30*radiance*.035
  color=base*lum+spec
  for idx in indices:
   z=zz[idx]
   if min(z)<.035:continue
   q=xy[idx];minimum=np.maximum(0,np.floor(q.min(0)).astype(int));maximum=np.minimum([w-1,h-1],np.ceil(q.max(0)).astype(int))
   x0,y0=minimum;x1,y1=maximum
   if x1<x0 or y1<y0:continue
   a,b,c=q;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
   if abs(den)<1e-7:continue
   yy,xx=np.mgrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5
   b0=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
   b1=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;b2=1-b0-b1
   iz=b0/z[0]+b1/z[1]+b2/z[2];valid=(b0>=0)&(b1>=0)&(b2>=0)&(iz>1e-8)
   d=1/np.maximum(iz,1e-8);zblock=zbuf[y0:y1+1,x0:x1+1];valid&=d<zblock
   if not valid.any():continue
   weights=np.stack([b0/z[0],b1/z[1],b2/z[2]],axis=-1)*d[:,:,None]
   rgb=weights@color[idx];image[y0:y1+1,x0:x1+1][valid]=rgb[valid];zblock[valid]=d[valid]
 out=Image.fromarray(np.rint(255*np.sqrt(np.clip(1-np.exp(-image),0,1))).astype('uint8'),'RGB')
 draw=ImageDraw.Draw(out);draw.rectangle((0,0,w,24),fill=(16,19,24));draw.text((7,5),shot['label']+' | '+('context fill' if added else 'ordinary light only')+' | style '+str(shot['style']),fill='white')
 return out
def main(folder,out):
 out.mkdir(exist_ok=True)
 for mode in ['tavern','noon','moon']:
  data=json.loads((folder/('cinematic_'+mode+'.json')).read_text())
  atlas=Image.new('RGB',(480*2,270*4))
  for j,k in enumerate([0,1,3,4]):
   s=data['shots'][k]
   for i,added in enumerate([False,True]):atlas.paste(render(data,s,added),(i*480,j*270))
  atlas.thumbnail((1120,1260));atlas.save(out/(mode+'_comparison.jpg'),quality=81,optimize=True)
  seq=Image.new('RGB',(480*3,270*2))
  for j,s in enumerate(data['shots'][1:]):seq.paste(render(data,s),(j%3*480,j//3*270))
  seq.thumbnail((1440,900));seq.save(out/(mode+'_sequence.jpg'),quality=81,optimize=True)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
