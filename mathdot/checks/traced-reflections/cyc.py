# Path traced reference with Cycles. cyc.py scene.glb info.json camera out.raw samples width height
import bpy,sys,math,json,numpy as np
from mathutils import Vector
glb,info,cam,out,spp,W,H=sys.argv[1:8]; I=json.load(open(info)); W=int(W); H=int(H)
g2b=lambda p: Vector((p[0],-p[2],p[1])); lin=lambda v: ((v+.055)/1.055)**2.4 if v>.04 else v/12.92
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
# Godot 4.8 writes glowing colors to glTF as if they were linear and brightened, so undo that.
for m in bpy.data.materials:
    b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.node_tree else None
    if b and b.inputs['Emission Strength'].default_value>0:
        k=b.inputs['Emission Color']; k.default_value=[lin(lin(v)) for v in k.default_value[:3]]+[1]
sc=bpy.context.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'
cy.samples=int(spp); cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
cy.max_bounces=10; cy.diffuse_bounces=6; cy.sample_clamp_indirect=20; cy.caustics_reflective=False; cy.caustics_refractive=False
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
e,t,fov=I["cams"][cam]; e=g2b(e); t=g2b(t)
c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o
o.location=e; o.rotation_euler=(t-e).to_track_quat('-Z','Y').to_euler(); c.sensor_fit='VERTICAL'; c.angle_y=math.radians(fov); c.clip_start=.02
if I["sun_energy"]>0: # Godot energy E lights a white wall with radiance E, Cycles with E/pi.
    s=bpy.data.lights.new('s','SUN'); s.energy=I["sun_energy"]*math.pi; s.angle=math.radians(.1); s.color=[lin(v) for v in I["sun_color"]]
    so=bpy.data.objects.new('s',s); so.rotation_euler=g2b(I["sun"]).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(so)
h=512; w=1024; y=np.sin(((np.arange(h)+.5)/h-.5)*np.pi); hz,ze,gr=map(np.array,I["sky"])
col=np.where((y>=0)[:,None],hz+(ze-hz)*np.sqrt(np.clip(y,0,1))[:,None],gr); px=np.ones((h,w,4),'f4'); px[...,:3]=col[:,None,:]
im=bpy.data.images.new('sky',w,h,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(px.ravel()); im.update()
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; nt=wd.node_tree; bg=next(n for n in nt.nodes if n.type=='BACKGROUND'); en=nt.nodes.new('ShaderNodeTexEnvironment'); en.image=im; nt.links.new(en.outputs[0],bg.inputs[0])
sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'; sc.render.filepath=out+'.exr'
sc.view_settings.view_transform='Raw'
bpy.ops.render.render(write_still=True)
r=bpy.data.images.load(out+'.exr'); a=np.empty(W*H*4,'f4'); r.pixels.foreach_get(a); a.reshape(H,W,4)[::-1,:,:3].astype('f4').tofile(out)
