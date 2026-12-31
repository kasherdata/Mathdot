import bpy, math, os, sys, time, numpy as np
from mathutils import Vector
from math import sin, cos, pi
OUT=sys.argv[sys.argv.index('--')+1]; os.makedirs(OUT,exist_ok=True)
W,H=.18,.14; RES=1536
rng=np.random.default_rng(282)
def z(x,y): return .009*cos(2*pi*x/W)*cos(pi*y/H)+.0025*sin(4*pi*y/H)
def xyz(x,y,h=0): return (x,y,z(x,y)+h)
# authored sequins: stylized eight-petal medallion plus four corners/border
centers=[]
def add(x,y,r,metal):
    if abs(x)+r>.087 or abs(y)+r>.067: return
    if any((x-a)**2+(y-b)**2 < (.87*(r+rr))**2 for a,b,rr,*_ in centers): return
    centers.append((x,y,r,metal,float(rng.uniform(-.10,.10)),float(rng.uniform(-.10,.10)),float(rng.uniform(0,2*pi))))
for k in range(8):
    t=k*pi/4
    for i in range(15):
        a=2*pi*i/15
        cx=.035*cos(t)+.017*cos(a)*cos(t)-.008*sin(a)*sin(t)
        cy=.035*sin(t)+.017*cos(a)*sin(t)+.008*sin(a)*cos(t)
        add(cx,cy,.00295,0 if i%5 else 1)
for k in range(15):
    t=k*2*pi/15; add(.011*cos(t),.011*sin(t),.00255,1)
for k in range(8):
    t=k*2*pi/8; add(.005*cos(t),.005*sin(t),.0019,0)
for y in [-.060,.060]:
    for x in np.arange(-.08,.081,.0062): add(float(x),y,.00265,0)
for x in [-.080,.080]:
    for y in np.arange(-.053,.054,.0062):add(x,float(y),.00265,1)
for x in [-.062,.062]:
    for y in [-.042,.042]:
        for k in range(9):
            t=k*2*pi/9; add(x+.009*cos(t),y+.009*sin(t),.00235,0)
def geometry(n):
    vv=[]; ff=[]; mm=[]
    def ring(cx,cy,r,top,tx,ty,rot,zoff):
        return [(cx+r*cos(rot+2*pi*i/n),cy+r*sin(rot+2*pi*i/n),top+r*(tx*cos(rot+2*pi*i/n)+ty*sin(rot+2*pi*i/n))+zoff) for i in range(n)]
    for x,y,r,m,tx,ty,rot in centers:
        start=len(vv)
        # top hole, raised inner cup, outer bevel, outer bottom, inner bottom.
        for rr,hh in [(.24,.00017),(.58,.00077),(1,.00024),(1,.00015),(.24,.00011)]:
            vv+=ring(x,y,r*rr,hh,tx,ty,rot,.00036)
        for k in range(5):
            for i in range(n):
                a=start+k*n+i;b=start+k*n+(i+1)%n;c=start+((k+1)%5)*n+(i+1)%n;d=start+((k+1)%5)*n+i
                ff += [(a,c,b),(a,d,c)]
                mm += [m,m]
        # separate anchor thread arc through central aperture; radius .17mm
        a0=len(vv); nt=8; nr=6; rad=.00017
        for j in range(nt+1):
            t=j/nt; s=r*.31*(2*t-1); hh=.00012+.00075*sin(pi*t)
            dz=.00075*pi*cos(pi*t)/(r*.62)
            tangent=np.array([cos(rot),sin(rot),dz]);tangent=tangent/np.linalg.norm(tangent)
            bit=np.array([-sin(rot),cos(rot),0]); normal=np.cross(tangent,bit)
            p=np.array([x+s*cos(rot),y+s*sin(rot),hh])
            for k in range(nr):
                q=p+rad*(cos(k*2*pi/nr)*bit+sin(k*2*pi/nr)*normal)
                vv.append(tuple(q))
        for j in range(nt):
            for k in range(nr):
                a=a0+j*nr+k;b=a0+j*nr+(k+1)%nr;c=a0+(j+1)*nr+(k+1)%nr;d=a0+(j+1)*nr+k
                ff +=[(a,b,c),(a,c,d)]; mm +=[2,2]
    return np.array(vv),np.array(ff),np.array(mm)
# Independent orthographic top-surface raster from EXACT high poly source
def raster(v,f,m):
    h=np.zeros((RES,RES),dtype=np.float32); mask=np.zeros((RES,RES),np.int8)
    px=(v[:,0]/W+.5)*RES-.5; py=(v[:,1]/H+.5)*RES-.5
    for face,mat in zip(f,m):
        xx=px[face];yy=py[face];zz=v[face,2]
        l=max(0,int(math.ceil(xx.min())));rr=min(RES-1,int(math.floor(xx.max())))
        b=max(0,int(math.ceil(yy.min())));t=min(RES-1,int(math.floor(yy.max())))
        if rr<l or t<b:continue
        x,y=np.meshgrid(np.arange(l,rr+1),np.arange(b,t+1))
        det=(yy[1]-yy[2])*(xx[0]-xx[2])+(xx[2]-xx[1])*(yy[0]-yy[2])
        if abs(det)<1e-10:continue
        a=((yy[1]-yy[2])*(x-xx[2])+(xx[2]-xx[1])*(y-yy[2]))/det
        c=((yy[2]-yy[0])*(x-xx[2])+(xx[0]-xx[2])*(y-yy[2]))/det
        zh=a*zz[0]+c*zz[1]+(1-a-c)*zz[2]
        dst=h[b:t+1,l:rr+1]; dstm=mask[b:t+1,l:rr+1]
        good=(a>=-1e-9)&(c>=-1e-9)&(a+c<=1+1e-9)&(zh>dst)
        dst[good]=zh[good];dstm[good]=mat+1
    return h,mask
v,f,m=geometry(24); vl,fl,ml=geometry(8)
h,mask=raster(v,f,m)
print('QA',len(centers),len(v),len(f),len(vl),len(fl),'map_coverage',np.bincount(mask.flat), 'max height', h.max(),flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def image(name,a):
    im=bpy.data.images.new(name,RES,RES,alpha=True,float_buffer=True)
    im.colorspace_settings.name='Non-Color'
    rgba=np.ones((RES,RES,4),np.float32);rgba[:,:,:3]=a if a.ndim==3 else a[:,:,None]
    im.pixels.foreach_set(rgba.ravel()); im.update()
    return im
clothcol=(.027,.074,.063); colors=[(.63,.32,.071),(.83,.61,.28),(.12,.075,.025)]
mapcolor=np.zeros((RES,RES,3),np.float32);mapcolor[:]=clothcol
rough=np.full((RES,RES),.59,np.float32)
metal=np.zeros((RES,RES),np.float32)
for i,col in enumerate(colors):
    mapcolor[mask==i+1]=col; rough[mask==i+1]=[.27,.24,.64][i];metal[mask==i+1]=[1,1,0][i]
maps=[image('color',mapcolor),image('rough',rough),image('metal',metal),image('height m',h/.002)]
def mat(name,col,r,m=0):
    a=bpy.data.materials.new(name);a.use_nodes=True;p=a.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
    return a
base=mat('cloth',clothcol,.59); bake=mat('baked exact top',clothcol,.59)
for mm in (base,bake):
    nodes=mm.node_tree.nodes; links=mm.node_tree.links;p=nodes.get('Principled BSDF')
    tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=620;tex.inputs['Detail'].default_value=2
    uv=nodes.new('ShaderNodeTexCoord'); links.new(uv.outputs['UV'],tex.inputs['Vector'])
    micro=nodes.new('ShaderNodeBump');micro.inputs['Strength'].default_value=.20;micro.inputs['Distance'].default_value=.00004;links.new(tex.outputs['Fac'],micro.inputs['Height'])
    if mm==base:
        p.inputs['Sheen Weight'].default_value=.18;links.new(micro.outputs['Normal'],p.inputs['Normal'])
    else:
        vals=[]
        for im in maps:
            tx=nodes.new('ShaderNodeTexImage');tx.image=im;tx.interpolation='Linear';links.new(uv.outputs['UV'],tx.inputs['Vector']);vals.append(tx)
        for tx,key in zip(vals,['Base Color','Roughness','Metallic']):links.new(tx.outputs['Color'],p.inputs[key])
        bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=1;bump.inputs['Distance'].default_value=.002;links.new(vals[3].outputs['Color'],bump.inputs['Height']);links.new(micro.outputs['Normal'],bump.inputs['Normal']);links.new(bump.outputs['Normal'],p.inputs['Normal'])
        invert=nodes.new('ShaderNodeMath');invert.operation='SUBTRACT';invert.inputs[0].default_value=1;links.new(vals[2].outputs['Color'],invert.inputs[1]);scale=nodes.new('ShaderNodeMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=.18;links.new(invert.outputs[0],scale.inputs[0]);links.new(scale.outputs[0],p.inputs['Sheen Weight'])
def mesh(name,verts,faces,mats,idx=None):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    for ma in mats:me.materials.append(ma)
    if idx is not None:
        for p,i in zip(me.polygons,idx):p.material_index=int(i)
    return ob
n=120; vv=[xyz((i/n-.5)*W,(j/n-.5)*H) for j in range(n+1) for i in range(n+1)]
ff=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]
ob=mesh('cloth shape',vv,ff,[base,bake]);uv=ob.data.uv_layers.new()
for p in ob.data.polygons:
    p.use_smooth=True
    for li in p.loop_indices:
        x,y,_=vv[ob.data.loops[li].vertex_index];uv.data[li].uv=(x/W+.5,y/H+.5)
mats=[mat('gold',colors[0],.27,1),mat('light gold',colors[1],.24,1),mat('thread',colors[2],.64,0)]
objs=[mesh('full sequins',[xyz(*t) for t in v],f.tolist(),mats,m),mesh('low poly sequins',[xyz(*t) for t in vl],fl.tolist(),mats,ml)]
# Camera and area illumination common across variants
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(); cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO'
def light(name,loc,energy,size,col):
    d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;d.color=col;o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc;aim(o,(0,0,0));return o
key=light('key',(.04,-.08,.19),18,.065,(1,.84,.61))
fill=light('fill',(-.12,.07,.10),7,.12,(.68,.80,1))
rim=light('rim',(.10,.14,.035),8,.055,(1,.87,.68))
world=bpy.data.worlds.new('studio');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.18,.18,.18,1);world.node_tree.nodes['Background'].inputs[1].default_value=.3
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=48;scene.cycles.use_denoising=False;scene.cycles.max_bounces=5
scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX';scene.render.film_transparent=False
views=[('front',0,.21,(0,0,0),-50),('macro',38,.085,(.027,.006,0),-50),('grazing',68,.10,(.022,.013,0),25),('rim',52,.085,(.027,.006,0),110)]
def render(name,ang,scale,target,lightang,mode,res=384):
    for o in objs:o.hide_render=True
    ob.data.materials[0]=bake if mode=='baked' else base
    if mode=='low':objs[1].hide_render=False
    if mode=='full':objs[0].hide_render=False
    cam.location=Vector(target)+Vector((0,-sin(math.radians(ang))*.5,cos(math.radians(ang))*.5));aim(cam,target);cam.data.ortho_scale=scale
    a=math.radians(lightang);key.location=(.14*cos(a),.14*sin(a),.13);aim(key,target)
    scene.render.resolution_x=res;scene.render.resolution_y=res
    scene.render.filepath=os.path.join(OUT,name+'_'+mode+'.png')
    scene.cycles.seed=99
    ts=time.monotonic();bpy.ops.render.render(write_still=True)
    print('RESULT',name,mode,res,round(time.monotonic()-ts,2),flush=True)
for name,ang,scale,target,lightang in views:
    for mode in ['baked','low','full']:render(name,ang,scale,target,lightang,mode)
for i,lightang in enumerate([-75,-30,15,60,105]):
    for mode in ['baked','low','full']:render('motion'+str(i),45,.085,(.027,.006,0),lightang,mode,256)
