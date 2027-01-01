#!/usr/bin/env python3
'''Original numerical FEM snapshots: offline CPU geometry visualization.
Not a Godot render; camera matches neutral fixture orthographic view, but
lighting/raster and support geometry deliberately labeled separate. Uses
actual saved nodal arrays, no invented deformation or interpolation.
'''
import numpy as np, math,argparse
from PIL import Image,ImageDraw
from pathlib import Path
W,H=640,360;size=.62
cam=np.array([.62,.25,1.0]);target=np.array([0.,0.,-.025]);look=target-cam;look/=np.linalg.norm(look);right=np.cross(look,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,look)
light=np.array([-.4,.55,.75]);light/=np.linalg.norm(light)

def cylinder(center,axis,r,half,n=64):
    axis=np.array(axis,float);axis/=np.linalg.norm(axis);u=np.cross(axis,np.eye(3)[np.argmin(np.abs(axis))]);u/=np.linalg.norm(u);v=np.cross(axis,u);a=np.arange(n)*2*np.pi/n;rad=r*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*v);vtx=np.vstack([center-half*axis+rad,center+half*axis+rad,center-half*axis,center+half*axis]);tri=[]
    for i in range(n):
        j=(i+1)%n;tri.extend([(i,j,j+n),(i,j+n,i+n),(2*n,j,i),(2*n+1,i+n,j+n)])
    return vtx,np.asarray(tri)

def zrender(img,zbuf,vertices,faces,color):
    # Ordinary barycentric z-buffer of closed linear triangle surface.
    pp=np.stack(((vertices-target)@right/size*H+W/2,H/2-(vertices-target)@up/size*H,(vertices-cam)@look),axis=1)
    p=pp[faces];n=np.cross(vertices[faces[:,1]]-vertices[faces[:,0]],vertices[faces[:,2]]-vertices[faces[:,0]]);m=np.linalg.norm(n,axis=1);n=np.divide(n,m[:,None],out=np.zeros_like(n),where=m[:,None]>1e-18)
    # Both-sided display (closed geometry, outward normals should agree).
    # Cylinder winding is conventional; normal lighting source is fixed in
    # local coordinates rather than falsely matching world-light shadows.
    shade=.35+.65*np.maximum(n@light,0)
    for k,q in enumerate(p):
        x0=max(0,int(np.floor(q[:,0].min())));x1=min(W-1,int(np.ceil(q[:,0].max())));y0=max(0,int(np.floor(q[:,1].min())));y1=min(H-1,int(np.ceil(q[:,1].max())));
        if x1<x0 or y1<y0:continue
        v0=q[1,:2]-q[0,:2];v1=q[2,:2]-q[0,:2];den=v0[0]*v1[1]-v0[1]*v1[0]
        if abs(den)<1e-10:continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1];d0=xx+.5-q[0,0];d1=yy+.5-q[0,1];b=(d0*v1[1]-d1*v1[0])/den;c=(v0[0]*d1-v0[1]*d0)/den;a=1-b-c;depth=a*q[0,2]+b*q[1,2]+c*q[2,2];z=zbuf[y0:y1+1,x0:x1+1];mask=(a>=-1e-8)&(b>=-1e-8)&(c>=-1e-8)&(depth<z);z[mask]=depth[mask];img[y0:y1+1,x0:x1+1][mask]=np.uint8(np.clip(np.asarray(color)*shade[k],0,255))

def box(lo,hi):
    x=np.array([[a,b,c] for a in [lo[0],hi[0]] for b in [lo[1],hi[1]] for c in [lo[2],hi[2]]]);t=np.array([[0,2,1],[2,3,1],[4,5,6],[6,5,7],[0,4,2],[2,4,6],[1,3,5],[3,7,5],[0,1,4],[1,5,4],[2,6,3],[3,6,7]]);return x,t

def line_overlay(im,vertices,faces):
    q=np.stack(((vertices-target)@right/size*H+W/2,H/2-(vertices-target)@up/size*H),axis=1);draw=ImageDraw.Draw(im,'RGBA')
    for i,j in set(tuple(sorted((int(t[k]),int(t[(k+1)%3])))) for t in faces for k in range(3)):draw.line([tuple(q[i]),tuple(q[j])],fill=(205,208,214,90),width=1)

def smooth(a,b,t):
    x=np.clip((t-a)/(b-a),0,1);return x*x*(3-2*x)

def render(arr,idx,scene,R,mirror_pair=False):
    rgb=np.zeros((H,W,3),np.uint8)+np.array([33,36,40],np.uint8);depth=np.full((H,W),np.inf); barrel,faces=cylinder(np.array([0.,0.,-.32]),[0,1,0],.32,.24)
    zrender(rgb,depth,barrel,faces,[130,130,130]);mesh=arr['local'][idx]*R;faces=arr['surface'];off=1.08*R
    left=mesh+[-off,0,0];right_mesh=mesh+[off,0,0]
    zrender(rgb,depth,left,faces,[212,212,212])
    if mirror_pair:right_mesh=left*np.array([-1,1,1]);right_faces=faces[:,[0,2,1]]
    else:right_faces=faces
    zrender(rgb,depth,right_mesh,right_faces,[212,212,212]);im=Image.fromarray(rgb);t=float(arr['time'][idx]);cl=smooth(.3,2,t)-smooth(3,3.12 if scene=='release' else 4.2,t)
    if scene=='front_press':
        front=R+.002-(.027/.065)*R*cl;v,f=box([-3*R,-2*R,front],[3*R,2*R,front+.004]);line_overlay(im,v,f)
    if scene in ['side_press','release']:
        side=(2.08*R+.002)+((1.04*R)-(2.08*R+.002))*cl
        for s in [-1,1]:
            x=s*side;v,f=box([x-.002,-2*R,0],[x+.002,2*R,2*R]);line_overlay(im,v,f)
    ImageDraw.Draw(im).text((10,8),f'INDEPENDENT FEM | {scene} | {t:.3f}s', fill='white')
    return im

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',default='reference-geometry-sheet.png');args=p.parse_args();scenes=[('lean75','neutral-dynamic-poses/n4-lean75-240.npz',.065,False),('inverted','neutral-dynamic-poses/n4-inverted-240.npz',.065,False),('backward_tilt','neutral-dynamic-poses/n4-backward_tilt-240.npz',.065,False),('facing_down','neutral-dynamic-poses/n4-facing_down-240.npz',.065,False),('front_press','neutral-dynamic-poses/n4-front_press-240.npz',.065,False),('release','neutral-slide-damping/n3-critical-240.npz',.065,True),('sudden_stop','neutral-dynamic-refined/n4-bdf2-stop-240.npz',.065,False)]
    times=[0.,1.2,2.8,3.2,4.2,5.];out=Image.new('RGB',(W*len(times)//2,H*len(scenes)//2+36),'#222222');draw=ImageDraw.Draw(out);draw.text((8,6),'Independent numerical reference, NOT native engine, geometry/no matched material or shadows',fill='white')
    for i,(scene,file,R,pair) in enumerate(scenes):
        if not Path(file).exists():draw.text((6,36+i*H//2),'Pending: '+scene,fill='white');continue
        with np.load(file) as npz:
            arr={k:npz[k] for k in ['local','surface','time']}
        for j,t in enumerate(times):
            idx=int(np.argmin(np.abs(arr['time']-t)));pic=render(arr,idx,scene,R,pair);out.paste(pic.resize((W//2,H//2),Image.Resampling.LANCZOS),(j*W//2,36+i*H//2))
    out.save(args.output)
if __name__=='__main__':main()
