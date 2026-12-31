"""Original unchanged three-arch plaster courtyard facade. All three modes same mesh, camera, light, PBR map budget.
blender -b -t 4 --python-exit-code 1 --python scene.py -- MAPS OUTPUT
"""
import bpy,sys,os,math,json,time
from pathlib import Path
from mathutils import Vector
P=Path(sys.argv[sys.argv.index('--')+1]);OUT=Path(sys.argv[sys.argv.index('--')+2]);OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def simple(name,c,r=.75,metal=0):
 a=bpy.data.materials.new(name);a.use_nodes=True;p=a.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=metal;return a
def plaster(mode):
 a=simple('front plaster '+mode,(.6,.55,.46),.85);n=a.node_tree.nodes;l=a.node_tree.links;p=n.get('Principled BSDF');uv=n.new('ShaderNodeTexCoord')
 def tex(path,noncolor=False):
  t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
  if noncolor:t.image.colorspace_settings.name='Non-Color'
  l.new(uv.outputs['UV'],t.inputs['Vector']);return t
 l.new(tex(P/(mode+'_base.png')).outputs['Color'],p.inputs['Base Color']);l.new(tex(P/(mode+'_rough.png'),True).outputs['Color'],p.inputs['Roughness'])
 nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.38;l.new(tex(P/'normal.png',True).outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],p.inputs['Normal'])
 return a
modes=[x for x in ['aged','manual','site'] if (P/(x+'_base.png')).exists()];mm=[plaster(x) for x in modes]
side=simple('plaster reveal side',(.43,.395,.33),.86);ledge=simple('weathered limestone coping',(.43,.37,.29),.88);rear=simple('dim courtyard wall',(.40,.35,.28),.85)
floor=simple('aged large stone floor',(.29,.25,.20),.85)
# Common floor geometry and ordinary painted tile roughness/bump only.
n=floor.node_tree.nodes;l=floor.node_tree.links;p=n.get('Principled BSDF');tex=n.new('ShaderNodeTexCoord')
brick=n.new('ShaderNodeTexBrick');brick.inputs['Color1'].default_value=(.34,.29,.23,1);brick.inputs['Color2'].default_value=(.26,.23,.19,1);brick.inputs['Mortar'].default_value=(.15,.13,.11,1);brick.inputs['Scale'].default_value=5.5;brick.inputs['Mortar Size'].default_value=.014;brick.inputs['Brick Width'].default_value=.6;brick.inputs['Row Height'].default_value=.42;l.new(tex.outputs['Generated'],brick.inputs['Vector']);l.new(brick.outputs['Color'],p.inputs['Base Color'])
b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.28;b.inputs['Distance'].default_value=.025;l.new(brick.outputs['Fac'],b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal'])
def cube(name,center,scale,ma):
 bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name;o.scale=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma);return o
verts=[];faces=[];inds=[]
def quad(points,i):
 j=len(verts);verts.extend(points);faces.append(tuple(range(j,j+len(points))));inds.append(i)
def strip(x0,x1,z0,z1):
 # front y0 outward -y: x then z positive => -y
 quad([(x0,0,z0),(x1,0,z1),(x1,0,3.8),(x0,0,3.8)],0)
 quad([(x0,.35,z0),(x0,.35,3.8),(x1,.35,3.8),(x1,.35,z1)],1)
# Whole wall front and rear, exact arches reached from true vertical columns.
bounds=[(-3,-2.65),(-1.35,-.65),(.65,1.35),(2.65,3)]
for x0,x1 in bounds:
 strip(x0,x1,0,0)
 quad([(x0,0,0),(x0,.35,0),(x1,.35,0),(x1,0,0)],1)
for c in [-2,0,2]:
 # sample uniform angular arch, geometry unchanged between maps
 pts=[(c+.65*math.cos(math.pi-i*math.pi/48),1.60+.65*math.sin(math.pi-i*math.pi/48)) for i in range(49)]
 for (x0,z0),(x1,z1) in zip(pts,pts[1:]):
  strip(x0,x1,z0,z1);quad([(x0,0,z0),(x0,.35,z0),(x1,.35,z1),(x1,0,z1)],1)
 for x in [c-.65,c+.65]:quad([(x,0,0),(x,0,1.6),(x,.35,1.6),(x,.35,0)],1)
quad([(-3,0,0),(-3,0,3.8),(-3,.35,3.8),(-3,.35,0)],1)
quad([(3,0,0),(3,.35,0),(3,.35,3.8),(3,0,3.8)],1)
quad([(-3,0,3.8),(3,0,3.8),(3,.35,3.8),(-3,.35,3.8)],1)
me=bpy.data.meshes.new('exact front arch facade');me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new('fixed three arch plaster facade',me);bpy.context.collection.objects.link(ob);me.materials.append(mm[0]);me.materials.append(side);uv=me.uv_layers.new(name='facade_world_uv')
for p,i in zip(me.polygons,inds):
 p.material_index=i
 for li in p.loop_indices:
  x,y,z=verts[me.loops[li].vertex_index];uv.data[li].uv=((x+3)/6,z/3.8)
# Explicit coping and protruding ledges match independently supplied geometry.
cube('continuous drip ledge',(0,.085,3.455),(6.06,.53,.11),ledge) # [-.18,.35]
cube('top coping',(0,.10,3.82),(6.06,.50,.04),ledge) # [-.15,.35]
for c in [-2,0,2]:
 cube('short drip ledge',(c,.105,2.655),(1.72,.49,.11),ledge) # [-.14,.35]
cube('common floor',(0,-1,-.065),(10,6,.13),floor)
cube('rear wall behind openings',(0,2.0,1.8),(9,.20,3.6),rear)
# Small side boundary creates a readable courtyard composition; no material changes.
cube('left courtyard side',(-3.45,1.1,1.7),(.28,2.6,3.4),rear)
cube('right courtyard side',(3.45,1.1,1.7),(.28,2.6,3.4),rear)
bpy.ops.object.camera_add(location=(2.70,-9.6,2.7));cam=bpy.context.object;sc.camera=cam;cam.data.type='PERSP';cam.data.lens=45;cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
aim(cam,(0,0,1.76))
sd=bpy.data.lights.new('soft sunlight','SUN');sd.energy=2.1;sd.angle=math.radians(5);sd.color=(1,.91,.77);sun=bpy.data.objects.new('soft sunlight',sd);bpy.context.collection.objects.link(sun);sun.location=(-4,-5,6);aim(sun,(0,0,1.5))
world=bpy.data.worlds.new('soft sky');sc.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.30,.38,.48,1);world.node_tree.nodes['Background'].inputs[1].default_value=.38
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=48;sc.cycles.seed=278;sc.cycles.use_denoising=False;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=3;sc.cycles.glossy_bounces=2
sc.render.resolution_x=640;sc.render.resolution_y=360;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX'
for i,m in enumerate(modes):
 ob.data.materials[0]=mm[i];sc.render.filepath=str(OUT/(m+'.png'));st=time.monotonic();bpy.ops.render.render(write_still=True);print('RESULT',m,time.monotonic()-st,flush=True)
print('META',json.dumps({'wall_width':6,'wall_height':3.8,'wall_thickness':.35,'arch_centers':[-2,0,2],'arch_radius':.65,'spring':1.60,'geom_vertex_count':len(verts),'geom_face_count':len(faces),'texture_size':[512,512],'modes':modes,'resolution':[640,360],'spp':48,'seed':278}),flush=True)
