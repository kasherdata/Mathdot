"""Opaque flat CPU projection of actual recorded Godot multimesh data, not shader execution.
Run demo --reference --once --record=/path/file.bin then python geometry_preview.py file.bin.
The ordinary comparator uses the same recorded coordinates but a uniform single triangle.
"""
import numpy as np
from PIL import Image,ImageDraw
import sys,math
from pathlib import Path
rows=np.fromfile(sys.argv[1],dtype='<f4').reshape(-1,16)
template=np.array([[-.5,0,0],[.5,0,0],[.30,.52,.65],[-.5,0,0],[.30,.52,.65],[-.30,.52,.65],[-.30,.52,.65],[.30,.52,.65],[0,1,3.0]],float)
leaves=[]
for blade in range(3):
 q=template.copy();q[:,1]*=1-blade*.17;ang=blade*2.12;c=np.cos(ang);v=np.sin(ang);basis=np.array([[c,0,v],[0,1,0],[-v,0,c]]);leaves.extend(q@basis.T)
leaves.extend([[-.34,.88,2.4],[.34,.88,2.4],[0,1.18,3.],[0,.88,2.05],[0,.88,2.75],[0,1.18,3.]])
verts=np.array(leaves).reshape(11,3,3)
base=np.array([.28,.42,.095]); dry=np.array([.62,.49,.25]); earth=np.array([.26,.34,.12]);
def hill(x,z):return .65+.35*np.sin(x*.15)*np.cos(z*.13)+.25*np.sin(z*.19)
tri=[]
for j in range(64):
 for i in range(64):
  x=i*.5;z=j*.5;a=(x,hill(x,z),z);b=(x+.5,hill(x+.5,z),z);c=(x,hill(x,z+.5),z+.5);d=(x+.5,hill(x+.5,z+.5),z+.5);tri.extend([[a,b,c],[b,d,c]])
ground=np.array(tri)
def normalize(v):return v/np.linalg.norm(v)
def render(close,ordinary):
 W,H=960,540;center=np.array([16,1.5,16]);camera=center+np.array([0,2.5,3.7] if close else [0,8.4,11.2]);f=normalize(center-camera);right=normalize(np.cross(f,[0.,1.,0.]));up=np.cross(right,f);focus=H/(2*math.tan(math.radians(20)));basis=np.stack([right,up,f],axis=1)
 mat=rows[:,:12].reshape(-1,3,4);orig=mat[:,:,3];rot=mat[:,:,:3];
 if ordinary:
  ordinary_verts=np.array([[[-.5,0,0],[.5,0,0],[0,1,0]]]);normrot=rot.copy();normrot[:,1,1]=.54;mesh=np.einsum('nij,tkj->ntki',normrot,ordinary_verts)+orig[:,None,None,:];col=np.tile(base,(len(rows),1))[:,None,:];colors=np.broadcast_to(col,(len(rows),1,3)).reshape(-1,3);mesh=mesh.reshape(-1,3,3)
 else:
  mesh=np.einsum('nij,tkj->ntki',rot,verts)+orig[:,None,None,:];col=(base+(dry-base)*rows[:,13,None]);colors=np.repeat(col[:,None,:],11,axis=1);colors[:,0:9:3,:]*=.82;colors[:,1:9:3,:]*=.85;colors[:,2:9:3,:]*=1.16;colors[:,9:,:]=np.where(rows[:,12,None,None]>1.5,np.array([.91,.68,.13]),np.array([.63,.48,.23]));mask=np.ones((len(rows),11),bool);mask[:,9:]=rows[:,12,None]>=.5;mesh=mesh[mask];colors=colors[mask]
 gcols=np.tile(earth,(len(ground),1));mesh=np.concatenate((ground,mesh));colors=np.concatenate((gcols,colors));proj=(mesh-camera)@basis;z=proj[:,:,2];valid=(z.min(axis=1)>0.1);p=proj[valid];cols=colors[valid];m=mesh[valid];xy=np.empty_like(p[:,:,:2]);xy[:,:,0]=W/2+focus*p[:,:,0]/p[:,:,2];xy[:,:,1]=H/2-focus*p[:,:,1]/p[:,:,2];keep=(xy[:,:,0].max(axis=1)>0)&(xy[:,:,0].min(axis=1)<W)&(xy[:,:,1].max(axis=1)>0)&(xy[:,:,1].min(axis=1)<H);p=p[keep];xy=xy[keep];cols=cols[keep];m=m[keep];normal=np.cross(m[:,1]-m[:,0],m[:,2]-m[:,0]);norm=np.linalg.norm(normal,axis=1);normal/=np.maximum(norm[:,None],1e-10);light=.68+.32*np.abs(normal@normalize(np.array([-.45,1.,.6])));cols=np.clip(cols*light[:,None]*255,0,255).astype('uint8');order=np.argsort(p[:,:,2].mean(axis=1))[::-1];im=Image.new('RGB',(W,H),(138,177,214));draw=ImageDraw.Draw(im)
 # painter's ordering (not a z-buffer), diagnostic for shape and distribution only
 for k in order:draw.polygon([tuple(q) for q in xy[k]],fill=tuple(cols[k]))
 draw.rectangle((0,0,W,26),fill=(24,30,35));draw.text((10,7),('Ordinary: single uniform blade' if ordinary else 'Meadow: sampled multimesh geometry')+' | '+('4.47m' if close else '14m')+' | CPU flat geometry, NOT Godot render',fill='white');return im
for close in [False,True]:
 a=render(close,True);b=render(close,False);out=Image.new('RGB',(a.width,a.height*2));out.paste(a,(0,0));out.paste(b,(0,a.height));out.save(Path(__file__).parent/('close.jpg' if close else 'game.jpg'),quality=90)
print(len(rows),'actual recorded instances projected')
