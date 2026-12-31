"""Actual Blender CPU PBR material gate for authored absorbing clear coat.
No explicit volume reference: derived exact primary-direction Beer factor fed to same physical PBR closure.
blender -b -t 4 --python-exit-code 1 --python gate.py -- OUT
"""
import bpy,sys,os,math,time,json,numpy as np
from mathutils import Vector
from math import sin,cos,pi
OUT=sys.argv[sys.argv.index('--')+1];os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
N=512; xx,yy=np.meshgrid((np.arange(N)+.5)/N,(np.arange(N)+.5)/N)
# Same source known authored optical depth and base reflectance for all modes.
# Broad variable thickness d in mm, sigma channel attenuation per mm.
dwood=.45+1.25*(.5+.5*np.sin(2*pi*xx+.35*np.sin(2*pi*yy)))
dmetal=.42+1.22*np.exp(-((xx-.53)**2+(yy-.50)**2)*8)
# Wood grain as broad procedurally authored base color, not extra bump/detail.
grain=.52+.20*np.sin(2*pi*(13*xx+1.8*np.sin(2*pi*yy)+.30*np.sin(5*pi*yy)))+.11*np.sin(2*pi*(33*xx+2.4*yy));grain=np.clip(grain,0,1)
woodbase=np.stack((.28+.31*grain,.195+.24*grain,.096+.15*grain),axis=-1)
metalbase=np.broadcast_to(np.array([.66,.67,.63]),(N,N,3)).copy()
# Mild amber lacquer; green enamel. Optical depths from author units, not measured real materials.
sigmawood=np.array([.105,.35,.95]);sigmametal=np.array([.74,.18,.55])
def image(name,a):
    im=bpy.data.images.new(name,N,N,alpha=True,float_buffer=True);im.colorspace_settings.name='Non-Color'
    rgba=np.ones((N,N,4),np.float32);rgba[:,:,:3]=a;im.pixels.foreach_set(rgba.ravel());im.update();return im
maps=[]
for name,base,depth,sigma in [('wood',woodbase,dwood,sigmawood),('enamel',metalbase,dmetal,sigmametal)]:
    tau=depth[:,:,None]*sigma[None,None,:]; maps.append((image(name+' raw base',base),image(name+' normal-baked base',base*np.exp(-2*tau)),image(name+' normal coat tint',np.exp(-2*tau)),image(name+' authored optical depth',tau)))
def mat(name,col,rough,metallic=0):
    a=bpy.data.materials.new(name);a.use_nodes=True;p=a.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metallic;return a
def set_input(nodes,links,node,index,arg):
    if hasattr(arg,'is_output'):links.new(arg,node.inputs[index])
    else:node.inputs[index].default_value=arg
def material(k,mode):
    a=mat(('wood' if k==0 else 'enamel')+' '+mode,(.4,.4,.4),.46 if k==0 else .31,0 if k==0 else 1)
    nodes=a.node_tree.nodes;links=a.node_tree.links;p=nodes.get('Principled BSDF')
    p.inputs['Coat Weight'].default_value=1;p.inputs['Coat Roughness'].default_value=.17;p.inputs['Coat IOR'].default_value=1.5
    # no separate base dielectric Fresnel on wood: retain ordinary PBR closure unchanged across modes
    uv=nodes.new('ShaderNodeTexCoord')
    def tex(im):
        t=nodes.new('ShaderNodeTexImage');t.image=im;links.new(uv.outputs['UV'],t.inputs['Vector']);return t.outputs['Color']
    raw,baked,tint,tau=maps[k]
    links.new(tex(baked if mode=='baked' else raw),p.inputs['Base Color'])
    if mode=='coat_view':links.new(tex(tint),p.inputs['Coat Tint'])
    if mode=='two_angle':
        # Blender v4.3.2 native Coat Tint internally raises supplied tint to 1/mu_t(view).
        # Hence supply exp[-tau*(1+mu_t(view)/mu_t(light))] to give exact central-direction two-way absorption.
        # This is an authored primary-direction optical model, NOT a complete path tracer for true volume.
        g=nodes.new('ShaderNodeNewGeometry');N=g.outputs['Normal'];V=g.outputs['Incoming']
        d=nodes.new('ShaderNodeRGB');d.name='authored light to surface direction';d.outputs[0].default_value=(0,0,1,1)
        def mathn(op,a,b=None):
            n=nodes.new('ShaderNodeMath');n.operation=op;set_input(nodes,links,n,0,a)
            if b is not None:set_input(nodes,links,n,1,b)
            return n.outputs[0]
        def dot(a,b):
            n=nodes.new('ShaderNodeVectorMath');n.operation='DOT_PRODUCT';set_input(nodes,links,n,0,a);set_input(nodes,links,n,1,b);return n.outputs['Value']
        def mt(mu):
            mu2=mathn('MULTIPLY',mu,mu);r=mathn('MULTIPLY',mathn('SUBTRACT',1,mu2),1/2.25);return mathn('SQRT',mathn('MAXIMUM',mathn('SUBTRACT',1,r),0))
        v=mt(dot(N,V));l=mt(mathn('MAXIMUM',dot(N,d.outputs[0]),0));scale=mathn('MULTIPLY',mathn('ADD',1,mathn('DIVIDE',v,l)),-1)
        mul=nodes.new('ShaderNodeVectorMath');mul.operation='SCALE';links.new(tex(tau),mul.inputs[0]);links.new(scale,mul.inputs['Scale'])
        sep=nodes.new('ShaderNodeSeparateXYZ');links.new(mul.outputs['Vector'],sep.inputs[0])
        out=nodes.new('ShaderNodeCombineXYZ')
        for i in range(3):links.new(mathn('EXPONENT',sep.outputs[i]),out.inputs[i])
        links.new(out.outputs[0],p.inputs['Coat Tint'])
    return a
modes=['raw','baked','coat_view','two_angle'];mats=[[material(k,m) for m in modes] for k in range(2)]
floor=mat('dark studio ground',(.055,.065,.08),.73);sidewood=mat('warm wood side',(.21,.12,.06),.6);sidemetal=mat('neutral metal side',(.33,.36,.38),.34,1)
def mesh(name,v,f,uvs,k,side):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(mats[k][0]);me.materials.append(side)
    u=me.uv_layers.new();pts=uvs
    for p in me.polygons:
      p.use_smooth=True
      for i in p.loop_indices:u.data[i].uv=pts[me.loops[i].vertex_index]
    return ob
# wood gently curved rectangular lacquered lid. Top UV, common geometry.
n=48;v=[];uvs=[]
for j in range(n+1):
 for i in range(n+1):
    u=i/n;w=j/n;x=.148*(u-.5);y=.108*(w-.5);z=.015+.020*(1-(2*u-1)**2)*(1-(2*w-1)**2)
    v.append((x-.109,y,z));uvs.append((u,w))
f=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]
boundary=list(range(n+1))+[j*(n+1)+n for j in range(1,n+1)]+[n*(n+1)+i for i in range(n-1,-1,-1)]+[j*(n+1) for j in range(n-1,0,-1)]
o0=len(v)
for q in boundary:v.append((v[q][0],v[q][1],.001));uvs.append(uvs[q])
topcount=len(f)
for j,q in enumerate(boundary):f.append((q,boundary[(j+1)%len(boundary)],o0+(j+1)%len(boundary),o0+j))
f.append(tuple(reversed(range(o0,len(v)))))
wood=mesh('lacquered curved wood lid',v,f,uvs,0,sidewood)
for p in wood.data.polygons:
 if p.index>=topcount:p.material_index=1;p.use_smooth=False
# enamel circular low domed metal decorative plate, no engravings.
rings=24;spokes=96;v=[(.106,0,.036)];uvs=[(.5,.5)];f=[]
for j in range(1,rings+1):
 r=j/rings
 for i in range(spokes):
    t=2*pi*i/spokes;x=.074*r*cos(t);y=.074*r*sin(t);z=.015+.021*(1-r*r)
    v.append((x+.106,y,z));uvs.append((.5+.5*r*cos(t),.5+.5*r*sin(t)))
for i in range(spokes):f.append((0,1+i,1+(i+1)%spokes))
for j in range(rings-1):
 a=1+j*spokes;b=a+spokes
 for i in range(spokes):f.append((a+i,b+i,b+(i+1)%spokes,a+(i+1)%spokes))
mstart=len(f);a=1+(rings-1)*spokes;b=len(v)
for i in range(spokes):v.append((v[a+i][0],v[a+i][1],.002));uvs.append(uvs[a+i])
for i in range(spokes):f.append((a+i,b+i,b+(i+1)%spokes,a+(i+1)%spokes))
f.append(tuple(reversed(range(b,len(v)))))
metal=mesh('rounded tinted enamel medallion',v,f,uvs,1,sidemetal)
for p in metal.data.polygons:
 if p.index>=mstart:p.material_index=1;p.use_smooth=False
bpy.ops.mesh.primitive_plane_add(size=20);bpy.context.object.data.materials.append(floor)
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.445
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
sun=bpy.data.lights.new('single directional key','SUN');sun.energy=3.0;sun.angle=math.radians(2.0);sun.color=(1,.96,.88)
light=bpy.data.objects.new('single directional key',sun);bpy.context.collection.objects.link(light)
world=bpy.data.worlds.new('dim neutral studio');sc.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.18,.22,1);world.node_tree.nodes['Background'].inputs[1].default_value=.10
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=64;sc.cycles.use_denoising=False;sc.cycles.max_bounces=4;sc.cycles.seed=199
sc.render.resolution_x=sc.render.resolution_y=256;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX'
def render(label,view,lang,az,mode):
    va=math.radians(view);la=math.radians(lang);aa=math.radians(az)
    cam.location=Vector((0,-cos(pi/2-va)*.9,sin(pi/2-va)*.9+.018));aim(cam,(0,0,.018))
    L=Vector((sin(la)*cos(aa),sin(la)*sin(aa),cos(la)));light.location=L*2;aim(light,(0,0,0))
    idx=modes.index(mode);wood.data.materials[0]=mats[0][idx];metal.data.materials[0]=mats[1][idx]
    if mode=='two_angle':
       # RGB socket cannot encode signed directions reliably, use combine XYZ and replace links.
       # Set vector through unbounded Value constant nodes feeding DOT_PRODUCT input.
       for k in range(2):
         n=mats[k][idx].node_tree.nodes;links=mats[k][idx].node_tree.links;node=n.get('authored light to surface direction')
         node.outputs[0].default_value=(*L,1)
         # float defaults may clamp negative RGB in node UI/compiler; ensure actual signed component via Vector Math ADD.
         old=[link.to_socket for link in list(links) if link.from_node==node]
         vec=n.get('known signed L')
         if vec is None:vec=n.new('ShaderNodeCombineXYZ');vec.name='known signed L'
         for j in range(3):vec.inputs[j].default_value=L[j]
         for to in old:links.new(vec.outputs[0],to)
    sc.render.filepath=os.path.join(OUT,label+'_'+mode+'.png')
    ts=time.monotonic();bpy.ops.render.render(write_still=True);print('RESULT',label,mode,time.monotonic()-ts,flush=True)
# primary view: common moderate key. held-out grazing light and grazing camera.
for label,view,la,az in [('ordinary',24,31,210),('light_grazing',24,68,210),('view_grazing',63,20,210)]:
 for mode in modes:render(label,view,la,az,mode)
print('META',json.dumps({'depth_mm_wood':[float(dwood.min()),float(dwood.max())],'depth_mm_metal':[float(dmetal.min()),float(dmetal.max())],'sigma_per_mm':[sigmawood.tolist(),sigmametal.tolist()],'eta':1.5,'coat_roughness':.17,'resolution':[256,256],'ortho_width':.445,'seed':199,'spp':64}),flush=True)
