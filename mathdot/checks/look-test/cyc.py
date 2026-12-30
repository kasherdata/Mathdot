# Path traced reference with Cycles of the glb that main.gd exports. Usage: cyc.py glb cam out.exr samples w h
import bpy,sys,math,numpy as np
from mathutils import Vector,Matrix
glb,cam,out,spp,W,H=sys.argv[1:7]
CAMS={"yard":((4.9,1.7,5.6),(-1.6,1.5,-5.0),62.0),"hall":((-5.3,1.65,-13.6),(1.6,1.15,-8.2),66.0),"metal":((0.55,1.12,-7.35),(-0.35,0.83,-8.62),40.0),"plants":((-1.2,1.25,-2.0),(-3.9,0.62,-4.0),46.0),"cloth":((0.7,1.25,-9.0),(3.2,0.5,-11.9),50.0)}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'
sc.cycles.samples=int(spp); sc.cycles.use_denoising=True; sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.max_bounces=12; sc.cycles.diffuse_bounces=8; sc.cycles.sample_clamp_indirect=20; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
sc.render.resolution_x=int(W); sc.render.resolution_y=int(H); sc.render.resolution_percentage=100
g2b=lambda p: Vector((p[0],-p[2],p[1]))
e,t,fov=CAMS[cam]; e=g2b(e); t=g2b(t)
c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o
o.location=e; o.rotation_euler=(t-e).to_track_quat('-Z','Y').to_euler(); c.sensor_fit='VERTICAL'; c.angle_y=math.radians(fov); c.clip_start=.02
# Sun: Godot energy E lights a white wall with radiance E, Cycles with E/pi.
R=Matrix.Rotation(math.radians(28),3,'Y')@Matrix.Rotation(math.radians(-38),3,'X'); d=R@Vector((0,0,-1)); d=g2b(d)
s=bpy.data.lights.new('s','SUN'); s.energy=6*math.pi; s.angle=math.radians(.53)
lin=lambda v: ((v+.055)/1.055)**2.4
s.color=(lin(1.0),lin(.93),lin(.82)); so=bpy.data.objects.new('s',s); so.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(so)
# Same sky as World.SKY_CODE, as a picture.
h=512; w=1024; v=(np.arange(h)+.5)/h; y=np.sin((v-.5)*np.pi)
hz=np.array([.675,.765,.9]); ze=np.array([.162,.324,.72]); gr=np.array([.27,.243,.216])
col=np.where((y>=0)[:,None],hz+(ze-hz)*np.sqrt(np.clip(y,0,1))[:,None],gr)
px=np.ones((h,w,4),'f4'); px[...,:3]=col[:,None,:]
im=bpy.data.images.new('sky',w,h,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(px.ravel()); im.update()
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; nt=wd.node_tree; bg=next(n for n in nt.nodes if n.type=='BACKGROUND'); en=nt.nodes.new('ShaderNodeTexEnvironment'); en.image=im; nt.links.new(en.outputs[0],bg.inputs[0])
sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'; sc.render.filepath=out
sc.view_settings.view_transform='Raw' if 'Raw' in [i.name for i in type(sc.view_settings).bl_rna.properties['view_transform'].enum_items] else sc.view_settings.view_transform
bpy.ops.render.render(write_still=True)
r=bpy.data.images.load(out); a=np.empty(int(W)*int(H)*4,'f4'); r.pixels.foreach_get(a); np.save(out.replace('.exr','.npy'),a.reshape(int(H),int(W),4)[::-1,:,:3])
