"""Independent CPU visualization of recorded actual Godot surface arrays.
Apply the exact shader's corner-height rule to the recorded static vertices and
solver states; flat geometric shading, no native GPU/lighting claim."""
import json, argparse, pathlib, gzip
import numpy as np
from PIL import Image,ImageDraw
class Raster:
    def __init__(self,eye,target,size):
        self.w,self.h=size;self.eye=np.array(eye);self.forward=np.array(target)-self.eye;self.forward/=np.linalg.norm(self.forward)
        self.right=np.cross(self.forward,[0,1,0]);self.right/=np.linalg.norm(self.right);self.up=np.cross(self.right,self.forward)
        self.f=self.h/2/np.tan(np.radians(20));self.zbuf=np.full((self.h,self.w),np.inf);self.rgb=np.full((self.h,self.w,3),[54,63,69],np.uint8)
    def mesh(self,v,indices,col,thickness=None,normals=None):
        t=v-self.eye;z=t@self.forward
        if np.any(z<.05):
            z=np.maximum(z,.0001)
        pts=np.column_stack((self.w/2+(t@self.right)*self.f/z,self.h/2-(t@self.up)*self.f/z))
        for tri in indices:
            if min(z[tri])<.05:continue
            if thickness is not None and max(thickness[tri])<.0008:continue
            p=pts[tri];lo=np.maximum(np.floor(p.min(axis=0)).astype(int),[0,0]);hi=np.minimum(np.ceil(p.max(axis=0)).astype(int),[self.w-1,self.h-1])
            if np.any(lo>hi):continue
            va=p[1]-p[0];vb=p[2]-p[0];det=va[0]*vb[1]-va[1]*vb[0]
            if abs(det)<1e-10:continue
            xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5)
            u=((xx-p[0,0])*vb[1]-(yy-p[0,1])*vb[0])/det
            w=(va[0]*(yy-p[0,1])-va[1]*(xx-p[0,0]))/det
            zz=1/((1-u-w)/z[tri[0]]+u/z[tri[1]]+w/z[tri[2]])
            view=self.zbuf[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
            ok=(u>=-1e-7)&(w>=-1e-7)&(u+w<=1+1e-7)&(zz<view)
            if thickness is not None:
                thick=zz*((1-u-w)*thickness[tri[0]]/z[tri[0]]+u*thickness[tri[1]]/z[tri[1]]+w*thickness[tri[2]]/z[tri[2]])
                ok&=(thick>=.0008)
            if not np.any(ok):continue
            vv=v[tri];n=np.cross(vv[1]-vv[0],vv[2]-vv[0]);n/=max(np.linalg.norm(n),1e-12)
            if n@ (self.eye-vv.mean(axis=0))<0:n=-n
            light=np.array([-.45,.85,-.30]);light/=np.linalg.norm(light)
            shade=.53+.47*max(0,n@light)
            view[ok]=zz[ok]
            if normals is not None:
                sn=.53+.47*np.maximum(0,normals[tri]@light)
                sh=zz*((1-u-w)*sn[0]/z[tri[0]]+u*sn[1]/z[tri[1]]+w*sn[2]/z[tri[2]])
                self.rgb[lo[1]:hi[1]+1,lo[0]:hi[0]+1][ok]=np.uint8(np.clip(sh[ok,None]*col*255,0,255))
            else:self.rgb[lo[1]:hi[1]+1,lo[0]:hi[0]+1][ok]=np.uint8(np.clip(col*255*shade,0,255))
    def box(self,b):
        corners=np.array([[x,y,z] for x in [-1,1] for y in [-1,1] for z in [-1,1]])
        v=corners*np.array(b["size"])/2+b["position"]
        fs=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]
        tri=np.array([[f[0],f[1],f[2]] for f in fs]+[[f[0],f[2],f[3]] for f in fs])
        self.mesh(v,tri,np.array(b["color"]))
    def image(self,label):
        im=Image.fromarray(self.rgb);d=ImageDraw.Draw(im)
        d.rectangle((0,0,self.w,22),fill="#20262b");d.text((6,4),label,fill="white")
        return im
def preprocess(mesh):
    g=mesh["grid"];nx,nz=int(g["nx"]),int(g["nz"]);base=np.array(g["base"]);exp=np.array(g["exposed"],bool);present=np.array(g["present"],bool)
    uv=np.array(mesh["uv"]);uv2=np.array(mesh["uv2"]);cid=np.floor(uv*[nx,nz]).astype(int);vid=np.rint(uv2*[nx,nz]).astype(int)
    own=cid[:,1]*nx+cid[:,0];n=len(own)
    layers=[]
    for offset in [[0,0],[-1,0],[1,0],[0,-1],[0,1]]:
        idx=np.zeros((n,4),int);weight=np.zeros((n,4));shelter=np.zeros(n,bool)
        for i,(x,z) in enumerate([(-1,-1),(0,-1),(-1,0),(0,0)]):
            a=vid+[x,z]+offset;inb=(a[:,0]>=0)&(a[:,0]<nx)&(a[:,1]>=0)&(a[:,1]<nz)
            k=np.clip(a[:,1]*nx+a[:,0],0,nx*nz-1)
            same=np.abs(base[k]-base[own])<.002
            shelter|=inb&same&present[k]&(~exp[k]);weight[:,i]=inb&same&exp[k];idx[:,i]=k
        total=weight.sum(axis=1);weight/=np.maximum(total[:,None],1)
        weight[shelter]=0
        layers.append((idx,weight))
    return np.array(mesh["vertices"]),np.array(mesh["indices"]).reshape(-1,3),np.array(mesh["top"]),np.array(mesh["normal"]),layers,float(g["spacing"])
def draw(record,prepared,tick,eye,target,size):
    times=np.array([f["tick"] for f in record["frames"]]);lo=max(0,min(len(times)-1,int(np.searchsorted(times,tick,side="right")-1)));hi=min(len(times)-1,lo+1)
    a=0 if hi==lo else np.clip((tick-times[lo])/(times[hi]-times[lo]),0,1)
    ras=Raster(eye,target,size)
    for b in record["boxes"]:ras.box(b)
    for i,(v,tri,top,normals,layers,spacing) in enumerate(prepared):
        depth=(1-a)*np.array(record["frames"][lo]["depth"][i])+a*np.array(record["frames"][hi]["depth"][i])
        thickness,lx,rx,lz,rz=[(depth[idx]*weight).sum(axis=1) for idx,weight in layers]
        pos=v.copy();pos[:,1]+=thickness*top
        nn=normals.copy();sel=(top>.5)&(normals[:,1]>.5);smooth=np.column_stack((lx-rx,np.full(len(lx),2*spacing),lz-rz));smooth/=np.maximum(np.linalg.norm(smooth,axis=1)[:,None],1e-12);nn[sel]=smooth[sel];ras.mesh(pos,tri,np.array([.92,.96,.99]),thickness,nn)
    return ras.image(f"Actual Godot mesh + drift CPU evaluation | tick {tick:.1f}")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("record");p.add_argument("out");p.add_argument("--fixture-dir");args=p.parse_args();out=pathlib.Path(args.out)
    record=json.load(gzip.open(args.record,"rt") if args.record.endswith(".gz") else open(args.record));
    if "frames" not in record:
        folder=pathlib.Path(args.fixture_dir);parts=int((folder/"fixture.parts").read_text());data=b"".join((folder/f"fixture.{i:02d}.gzpart").read_bytes() for i in range(parts));record["frames"]=json.loads(gzip.decompress(data))["frames"]
    prepared=[preprocess(m) for m in record["meshes"]]
    target=[6,.45,5];eye=[6,10.4,-5.2]
    ticks=[0,24,52,54,96,220]
    sheet=Image.new("RGB",(3*560,2*315))
    for i,t in enumerate(ticks):
        img=draw(record,prepared,t,eye,target,(560,315));sheet.paste(img,((i%3)*560,(i//3)*315))
    sheet.save(out/"season.jpg",quality=92)
    draw(record,prepared,54,[8,3.7,-.1],[4.8,.3,4.2],(960,540)).save(out/"tracks-close.jpg",quality=92)
    draw(record,prepared,52,[4.8,4.7,4.5],[2.4,.7,8.5],(960,540)).save(out/"eaves-close.jpg",quality=92)
    times=[0,12,24,36,48,52,53,53.5,54,58,70,90,110,150,220]
    imgs=[draw(record,prepared,t,eye,target,(400,225)).convert("P",palette=Image.Palette.ADAPTIVE) for t in times]
    imgs[0].save(out/"season.gif",save_all=True,append_images=imgs[1:],duration=160,loop=0,optimize=True)
