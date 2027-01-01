"""Render actual Godot-recorded BoxMesh geometry via independent CPU z-buffer.
Not Godot's renderer, no PBR/shadows; all authored furniture positions/material
colors are exactly the recorded scene. Camera convention +Y up (Godot)."""
import argparse,json,pathlib
import numpy as np
from PIL import Image,ImageDraw
def render(record, eye, path, size=(640,360)):
    w,h=size
    eye=np.array(eye);target=np.array([4,.5,3.5])
    forward=target-eye;forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,1,0]);right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    f=h/2/np.tan(np.radians(20))
    zbuf=np.full((h,w),np.inf)
    rgb=np.full((h,w,3),[38,42,43],dtype=np.uint8)
    corners=np.array([[a,b,c] for a in [-1,1] for b in [-1,1] for c in [-1,1]])
    faces=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]
    for box in record["boxes"]:
        v=(corners*np.array(box["size"])/2)@np.array(box["basis"])+box["position"]
        t=v-eye;z=t@forward
        if np.any(z<.05):continue
        pts=np.column_stack((w/2+(t@right)*f/z,h/2-(t@up)*f/z))
        for face in faces:
            vv=v[face];n=np.cross(vv[1]-vv[0],vv[2]-vv[0]);n/=max(np.linalg.norm(n),1e-12)
            if np.dot(n,eye-vv.mean(axis=0))<0:n=-n
            light=np.array([-.4,.85,-.45]);light/=np.linalg.norm(light)
            shade=.5+.5*max(0,np.dot(n,light))
            color=np.uint8(np.clip(np.array(box["color"])*255*shade,0,255))
            for a,b,c in [(face[0],face[1],face[2]),(face[0],face[2],face[3])]:
                p=pts[[a,b,c]]
                low=np.maximum(np.floor(p.min(axis=0)).astype(int),[0,0]);hi=np.minimum(np.ceil(p.max(axis=0)).astype(int),[w-1,h-1])
                if np.any(low>hi):continue
                xx,yy=np.meshgrid(np.arange(low[0],hi[0]+1)+.5,np.arange(low[1],hi[1]+1)+.5)
                va=p[1]-p[0];vb=p[2]-p[0];det=va[0]*vb[1]-va[1]*vb[0]
                if abs(det)<1e-10:continue
                u=((xx-p[0,0])*vb[1]-(yy-p[0,1])*vb[0])/det
                v1=(va[0]*(yy-p[0,1])-va[1]*(xx-p[0,0]))/det
                zz=1/((1-u-v1)/z[a]+u/z[b]+v1/z[c])
                view=zbuf[low[1]:hi[1]+1,low[0]:hi[0]+1]
                ok=(u>=-1e-7)&(v1>=-1e-7)&(u+v1<=1+1e-7)&(zz<view)
                view[ok]=zz[ok];rgb[low[1]:hi[1]+1,low[0]:hi[0]+1][ok]=color
    img=Image.fromarray(rgb);draw=ImageDraw.Draw(img)
    draw.rectangle((0,0,w,21),fill=(25,30,33));draw.text((7,4),f"{record['room']} {record['seed']} | {record['props']} props | actual Godot geometry / CPU view",fill=(230,230,230))
    img.save(path,quality=90)
    return img
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder");args=p.parse_args()
    folder=pathlib.Path(args.folder)
    sheet=Image.new("RGB",(4*480,3*270))
    for i in range(12):
        r=json.loads((folder/f"room{i}.json").read_text())
        img=render(r,[4,11,-5.3],folder/f"room{i}.jpg",(480,270))
        sheet.paste(img,((i%4)*480,(i//4)*270))
    sheet.save(folder/"room-grid.jpg",quality=90)
    r=json.loads((folder/"room4.json").read_text())
    render(r,[8.8,6.3,-1.5],folder/"tavern-close.jpg",(960,540))
    for i,eye in enumerate([[4,11,-5.3],[6,10,-4],[8,8,-3],[8.8,6.3,-1.5]]):
        render(r,eye,folder/f"tavern-move{i}.jpg")
