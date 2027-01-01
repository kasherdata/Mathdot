# How far light spreads: a flat plate, lit on one half only, seen from above.
import bpy,sys,math,numpy as np
sys.path.insert(0,'/tmp/w'); from lib import exr
alb=(.62,.36,.24)
def run(alb,radius,method='RANDOM_WALK'):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.samples=256; c.use_denoising=False; c.max_bounces=64
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=(.3,.3,.05); o.location=(0,0,-.025)
    m=bpy.data.materials.new('m'); m.use_nodes=True; b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]; b.inputs['Base Color'].default_value=(*alb,1); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0
    if radius: b.subsurface_method=method; b.inputs['Subsurface Weight'].default_value=1; b.inputs['Subsurface Radius'].default_value=radius; b.inputs['Subsurface Scale'].default_value=.001
    o.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=1); q=bpy.context.object; q.location=(.5,0,1.0); q.visible_camera=False
    k=bpy.data.materials.new('k'); k.use_nodes=True; kb=[n for n in k.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]; kb.inputs['Base Color'].default_value=(0,0,0,1); kb.inputs['Specular IOR Level'].default_value=0; q.data.materials.append(k)
    l=bpy.data.lights.new('l','SUN'); l.energy=math.pi; l.angle=0; lo=bpy.data.objects.new('l',l); s.collection.objects.link(lo)
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(cam); cam.location=(0,0,.5); cam.data.type='ORTHO'; cam.data.ortho_scale=.06; s.camera=cam
    s.render.resolution_x,s.render.resolution_y=240,60; s.view_settings.view_transform='Raw'; s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_depth='32'; s.render.filepath='/tmp/w/out/step'; bpy.ops.render.render(write_still=True)
    return exr('/tmp/w/out/step.exr').mean(0)
import re
K=np.array([[float(x) for x in l.split(',')] for l in re.findall(r'vec4\(([^)]*)\)',open('/home/user/mathdot/servers/rendering/renderer_rd/shaders/effects/subsurface_scattering.glsl').read().split('#ifdef USE_REAL_SIZE')[1])])
x=(np.arange(240)+.5)/4-30 # mm; lit for x<0
at=[-20,-10,-6,-4,-2,-1,-.4,.4,1,2,4,6,10,20]
def show(n,v):
    for c,ch in enumerate('RGB'): print('%-22s %s'%(n,ch),' '.join('%.3f'%np.interp(a,x,v[:,c]) for a in at))
print(' '*24,at)
S=np.zeros((240,3))
for w in K:
    for sd in(-1,1):
        S+=w[:3]*(.5 if w[3]==0 else 1)*((x+sd*w[3])<0)[:,None]
show('engine table',S)
for n,al,ra,me in(('cycles walk',alb,(3.67,1.37,.68),'RANDOM_WALK'),('cycles walk, gray .5',(.5,.5,.5),(3.67,1.37,.68),'RANDOM_WALK'),('cycles walk skin',alb,(3.67,1.37,.68),'RANDOM_WALK_SKIN')):
    v=run(al,ra,me); show(n,v/v[:20].mean(0))
