"""CPU diagnostic from actual Godot gallery mesh arrays + live local-light state.
This cannot evaluate native GPU shaders, translucency, refraction or shadows. It mirrors
the analytic vertex deformation and uses a simple point-light proxy onto reconstructed
gallery floor/cylinder/wall geometry of the same authored dimensions."""
import json, sys, math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

def geometry(rec, base):
    p=np.array(base["points"],float)
    piv=np.array(base["pivots"],float).reshape(-1,4)[:,:3]
    kind=rec["kind"];s=rec["phase"];u=rec["progress"];elapsed=rec["elapsed"]
    if kind in [8,9]:
        rise=.02+.53*u if s==0 else .55+.45*u if s==1 else 1
        p[:,1]*=rise
        if kind==8 and s>=2:
            sh=u*.15 if s==2 else .15+u
            dr=piv+np.array([0,.5,0])
            p+=dr/np.maximum(np.linalg.norm(dr,axis=1)[:,None],1e-8)*sh*.55
            p[:,1]-=.4*sh*sh
    if kind in [6,7,11]:
        ident=piv@np.array([51.7,17.3,43.1])
        p[:,1]+=np.sin(elapsed*3+ident)*.12
        if s>=2:
            move=u*.2 if s==2 else .2+u*.5
            dr=piv+.001
            p+=dr/np.maximum(np.linalg.norm(dr,axis=1)[:,None],1e-8)*move
            if kind==7:p[:,1]-=move*move*.4
    p=p@np.array(rec["basis"])
    return p,np.array(base["indices"]).reshape(-1,3),np.array(base["colors"])

def render(rec,base,mode,ambient,sun,distance,w=420,h=260):
    image=Image.new("RGB",(w,h),(32,49,68) if mode=="day" else (8,13,22))
    draw=ImageDraw.Draw(image,"RGBA")
    camera=np.array([distance*.85,distance*.5+.2,distance*.52]) if rec["kind"]==2 else np.array([0.,distance*.5+.2,distance])
    target=np.array([0.,.65,0.])
    f=target-camera;f/=np.linalg.norm(f)
    right=np.cross(f,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,f)
    focal=h/(2*math.tan(math.radians(40)/2))
    def project(points):
        delta=points-camera;z=delta@f
        xy=np.stack([w/2+focal*(delta@right)/z,h/2-focal*(delta@up)/z],axis=-1)
        return xy,z
    light=np.array(rec["light_position"]);tint=np.array(rec["color"])
    def floor_light(center,normal,base_color):
        dr=light-center;r=np.linalg.norm(dr)
        cutoff=max(0.0,1-(r/rec["radius"])**2)**2
        dot=max(0,np.dot(dr/max(r,1e-6),normal))
        direct=rec["energy"]*dot*cutoff/(.55+r*r)
        e=np.asarray(base_color)*(ambient*.65+sun*.24+direct*tint)
        return tuple(np.rint(255*np.sqrt(np.clip(1-np.exp(-e),0,1))).astype(int))+(255,)
    # CPU approximation of the actual gallery plane, from the same dimensions.
    polys=[]
    step=.19
    for x in np.arange(-2.1,2.1,step):
        for z0 in np.arange(-1.9,1.9,step):
            p=np.array([[x,0,z0],[x+step,0,z0],[x+step,0,z0+step],[x,0,z0+step]])
            xy,z=project(p)
            if min(z)<.05:continue
            color=floor_light(p.mean(axis=0),np.array([0,1,0]),[.29,.30,.32])
            polys.append((float(z.mean()),xy,color))
    if mode=="dungeon":
        for x in np.arange(-2.1,2.1,step):
            for y in np.arange(0,2,step):
                p=np.array([[x,y,-1.8],[x+step,y,-1.8],[x+step,y+step,-1.8],[x,y+step,-1.8]])
                xy,z=project(p)
                if min(z)>.05: polys.append((float(z.mean()),xy,floor_light(p.mean(axis=0),np.array([0,0,1]),[.29,.30,.32])))
    # Cylindrical original gallery pillar, reconstructed analytically for CPU preview.
    for j in range(18):
        angles=[2*np.pi*j/18,2*np.pi*(j+1)/18]
        p=np.array([[1+.25*np.cos(angles[0]),0,.4+.25*np.sin(angles[0])],[1+.25*np.cos(angles[1]),0,.4+.25*np.sin(angles[1])],[1+.2*np.cos(angles[1]),.65,.4+.2*np.sin(angles[1])],[1+.2*np.cos(angles[0]),.65,.4+.2*np.sin(angles[0])]])
        xy,z=project(p);normal=np.array([np.cos(np.mean(angles)),0,np.sin(np.mean(angles))])
        if min(z)>.05:polys.append((float(z.mean()),xy,floor_light(p.mean(axis=0),normal,[.3,.31,.33])))
    p,ids,colors=geometry(rec,base)
    if len(p):
        xy,z=project(p);tri=p[ids]
        normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-8)
        view=camera-tri.mean(axis=1);view/=np.maximum(np.linalg.norm(view,axis=1)[:,None],1e-8)
        edge=(1-np.abs((view*normals).sum(axis=1)))**2
        c=colors[ids].mean(axis=1)
        em=c[:,:3]*tint*(.65+rec["energy_ratio"]*.45+edge[:,None]*.22)
        rgb=np.rint(255*np.sqrt(np.clip(em,0,1))).astype(int)
        a=np.rint(255*np.clip(c[:,3]*rec["alpha"],0,1)).astype(int)
        for j,ix in enumerate(ids):
            if min(z[ix])>.05:
                polys.append((float(z[ix].mean()),xy[ix],tuple(rgb[j])+(int(a[j]),)))
    for _,xy,c in sorted(polys,key=lambda p:-p[0]):
        draw.polygon([tuple(pt) for pt in xy],fill=c)
    draw.rectangle([0,0,w,23],fill=(12,17,24,230))
    draw.text((7,5),f"{rec['name']} | {distance}m | actual light {rec['energy']:.2f}",fill=(245,245,245,255))
    return image

def gallery(data,distance,output):
    sample=data["samples"][2]["spells"];bases=data["samples"][0]["spells"]
    atlas=Image.new("RGB",(420*4,260*3))
    for k,(rec,base) in enumerate(zip(sample,bases)):
        atlas.paste(render(rec,base,data["mode"],data["ambient_energy"],data["sun_energy"],distance),(420*(k%4),260*(k//4)))
    atlas.thumbnail((1260,1170)); atlas.save(output,quality=78,optimize=True)

def timeline(data,output):
    ids=[0,1,5,8,9,10]
    atlas=Image.new("RGB",(420*4,260*len(ids)))
    for row,k in enumerate(ids):
        base=data["samples"][0]["spells"][k]
        for col,sample in enumerate(data["samples"]):
            cell=render(sample["spells"][k],base,data["mode"],data["ambient_energy"],data["sun_energy"],3)
            ImageDraw.Draw(cell).text((7,24),f"{sample['time']:.2f} seconds",fill="white")
            atlas.paste(cell,(420*col,260*row))
    atlas.thumbnail((1260,1170)); atlas.save(output,quality=78,optimize=True)

folder=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
for mode in ["day","night","dungeon"]:
    data=json.loads((folder/f"mathdot_spells_{mode}.json").read_text())
    for d in [14,3]:gallery(data,d,out/f"{mode}_{d}m.jpg")
    if mode=="dungeon":timeline(data,out/"dungeon_timeline.jpg")

