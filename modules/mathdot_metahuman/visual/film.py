"""Diagnostic CPU projected triangles from actual headless Godot pose capture.
Uses painter triangle ordering, not Godot's renderer and not a hair transparency preview."""
import json,sys,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

def render(frame, distance, width=600, height=340):
    image=Image.new("RGB",(width,height),(28,37,45))
    draw=ImageDraw.Draw(image)
    camera=np.array([0.,1.+distance*.35,distance])
    target=np.array([0.,1.,0.])
    f=(target-camera);f/=np.linalg.norm(f)
    right=np.cross(f,[0.,1.,0.]);right/=np.linalg.norm(right)
    up=np.cross(right,f)
    focal=height/(2*math.tan(math.radians(40)/2))
    def project(p):
        delta=p-camera
        z=delta@f
        x=width/2+focal*(delta@right)/z
        y=height/2-focal*(delta@up)/z
        return np.stack([x,y],axis=-1),z
    for k in np.arange(-4,5,0.5):
        for points in [[[k,0,-4],[k,0,4]],[[-4,0,k],[4,0,k]]]:
            coords,z=project(np.array(points))
            if min(z)>.02: draw.line([tuple(c) for c in coords],fill=(46,56,65),width=1)
    polys=[]
    sun=np.array([-.4,.8,.5]);sun/=np.linalg.norm(sun)
    for mesh in frame["meshes"]:
        p=np.asarray(mesh["points"],dtype=float)
        if not len(mesh["indices"]): continue
        ids=np.asarray(mesh["indices"]).reshape(-1,3)
        xy,z=project(p)
        tri=p[ids]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        normal /= np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-10)
        # Double-sided diagnostic; real face culling/alpha and lighting not modeled.
        shade=np.clip(.4+.6*np.abs(normal@sun),0,1)
        rgb=np.array(mesh["color"])*255
        for ix,d in enumerate(ids):
            if min(z[d])<=.02:continue
            polys.append((float(z[d].mean()),xy[d],tuple(map(int,np.clip(rgb*shade[ix],0,255)))))
    for _,coords,color in sorted(polys,key=lambda x:-x[0]):
        draw.polygon([tuple(p) for p in coords],fill=color)
    draw.text((8,7),f"Godot pose frame {frame['frame']} | {distance} m camera",fill=(245,245,245))
    return image
frames=json.loads(Path(sys.argv[1]).read_text())
contact=Image.new("RGB",(600*len(frames),680))
for i,frame in enumerate(frames):
    for j,d in enumerate([14,3]):
        contact.paste(render(frame,d),(600*i,340*j))
contact.save(sys.argv[2],quality=90)

