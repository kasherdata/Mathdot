"""Synthetic neutral cheek-like curved skin material swatch, Blender Cycles CPU.
Physical scale meters; procedural assets only. No measured identity or reconstruction.
Modes: skin microgeometry, sheen, curved vellus, straight vellus, smooth/no displacement.
"""
import bpy, numpy as np, math, sys, os, json
from mathutils import Vector
from pathlib import Path
PI=np.pi
AX=np.array([.012,.009,.016])
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-30)
def wrinkle(P):
 # Authored micron-scale shallow curves and gentle raised borders. Coordinates in mm.
 x=P[...,0]*1000;z=P[...,2]*1000;y=P[...,1]*1000
 u=(z+.16*np.sin(x*.75)+.09*np.sin(x*2.4)+.06*np.sin(z*.9))/1.22
 v=(x+.17*np.sin(z*.91)+.12*np.sin(x*.8))/2.15
 g1=np.exp(-(np.sin(PI*u)/.23)**2);g2=np.exp(-(np.sin(PI*v)/.20)**2)
 a=.013+.010*(.5+.5*np.sin(.91*x+.43*z))
 return 1e-3*(-a*g1-.009*g2+.004*np.cos(x*1.6+z*1.2)+.003*np.sin(z*3.1-x*.8))
def surface(n,displaced=True):
 p=n*AX;N=unit(n/AX)
 if displaced:p=p+wrinkle(p)[...,None]*N
 return p,N
def make_skin(name,micro=True):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=384,ring_count=192,radius=1)
 obj=bpy.context.object;obj.name=name
 xyz=np.array([v.co[:] for v in obj.data.vertices]);P,N=surface(xyz,micro)
 obj.data.vertices.foreach_set('co',P.astype(np.float32).ravel());obj.data.update()
 for p in obj.data.polygons:p.use_smooth=True
 return obj
def skinmat(sheen=0.0):
 m=bpy.data.materials.new('Authored neutral matte skin');m.use_nodes=True;nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(.45,.22,.15,1)
 bs.inputs['Roughness'].default_value=.43
 bs.inputs['Subsurface Weight'].default_value=.20
 bs.inputs['Subsurface Radius'].default_value=(1.,.48,.26)
 bs.inputs['Subsurface Scale'].default_value=.00072
 bs.inputs['IOR'].default_value=1.45
 bs.inputs['Specular IOR Level'].default_value=.35
 bs.inputs['Sheen Weight'].default_value=sheen
 bs.inputs['Sheen Roughness'].default_value=.52
 bs.inputs['Sheen Tint'].default_value=(.95,.73,.53,1)
 tc=nt.nodes.new('ShaderNodeTexCoord')
 def noise(scale,detail=2.):
  x=nt.nodes.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=detail
  nt.links.new(tc.outputs['Generated'],x.inputs['Vector']);return x
 n=noise(19,3.)
 ramp=nt.nodes.new('ShaderNodeValToRGB').color_ramp
 # obtain its owning node via name
 rn=next(x for x in nt.nodes if x.type=='VALTORGB')
 ramp.elements[0].position=.18;ramp.elements[0].color=(.36,.145,.095,1)
 ramp.elements[1].position=.83;ramp.elements[1].color=(.56,.30,.21,1)
 nt.links.new(n.outputs['Fac'],rn.inputs['Fac']);nt.links.new(rn.outputs['Color'],bs.inputs['Base Color'])
 nr=noise(65,2.)
 mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs['To Min'].default_value=.32;mr.inputs['To Max'].default_value=.52
 nt.links.new(nr.outputs['Fac'],mr.inputs['Value']);nt.links.new(mr.outputs['Result'],bs.inputs['Roughness'])
 hi=noise(180,2.);b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.25;b.inputs['Distance'].default_value=.000022
 nt.links.new(hi.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],bs.inputs['Normal'])
 return m
def hairmat():
 m=bpy.data.materials.new('Low-pigment translucent vellus fibers');m.use_nodes=True;nt=m.node_tree
 for n in list(nt.nodes):nt.nodes.remove(n)
 h=nt.nodes.new('ShaderNodeBsdfHairPrincipled');h.model='CHIANG';h.parametrization='MELANIN'
 h.inputs['Melanin'].default_value=.018;h.inputs['Melanin Redness'].default_value=.25
 h.inputs['Roughness'].default_value=.38;h.inputs['Radial Roughness'].default_value=.36
 h.inputs['IOR'].default_value=1.55;h.inputs['Offset'].default_value=math.radians(2.)
 h.inputs['Random Color'].default_value=.06;h.inputs['Random Roughness'].default_value=.08
 out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(h.outputs[0],out.inputs['Surface']);return m
def roots(seed=1703,density=4.16):
 rng=np.random.default_rng(seed)
 # area-weighted distribution on actual ellipsoid, approximate displacement effect small.
 S=unit(rng.normal(size=(120000,3)));J=np.prod(AX)*np.linalg.norm(S/AX,axis=1)
 area=4*PI*np.mean(J)*1e6
 count=round(area*density)
 normals=[]
 while sum(len(x) for x in normals)<count:
  x=unit(rng.normal(size=(count*2,3)));J=np.prod(AX)*np.linalg.norm(x/AX,axis=1)
  good=rng.uniform(0,np.prod(AX)/AX.min(),len(x))<=J
  normals.append(x[good])
 n=np.concatenate(normals)[:count];P,N=surface(n,True)
 # authored tangential growth direction follows surface, varying with location.
 g=np.broadcast_to([.25,0,-1.],P.shape).copy()
 g-=np.sum(g*N,axis=1)[:,None]*N;small=np.linalg.norm(g,axis=1)<.1
 g[small]=np.cross(N[small],[1.,0,0]);g=unit(g);B=unit(np.cross(N,g))
 phi=rng.normal(0,np.deg2rad(32),count);g=g*np.cos(phi)[:,None]+B*np.sin(phi)[:,None]
 length=np.clip(rng.lognormal(np.log(.78),.31,count),.25,1.65)*.001
 diameter=np.clip(rng.normal(.017,.004,count),.010,.028)*.001
 root_angle=np.deg2rad(np.clip(rng.normal(48,12,count),20,78))
 tip_angle=np.deg2rad(np.clip(rng.normal(12,8,count),2,35))
 # Curves integrate unit tangent directions along arc length, taper derived from known strand length.
 points=[P-.002e-3*N]
 steps=6
 for k in range(steps):
  s=(k+.5)/steps;ang=root_angle*(1-s)+tip_angle*s
  D=N*np.sin(ang)[:,None]+g*np.cos(ang)[:,None]
  points.append(points[-1]+D*length[:,None]/steps)
 curved=np.stack(points,axis=1)
 t=np.linspace(0,1,steps+1)
 straight=curved[:,0,None,:]+(curved[:,-1:,:]-curved[:,0,None,:])*t[None,:,None]
 rad=diameter[:,None]/2*(.18+.82*(1-t[None,:])**.45)
 # Root/length/diameter units recorded; metric curvature and projected cross section.
 print('ROOTS area_mm2',area,'count',count,'density',count/area,'length_mm mean',length.mean()*1e3,
 'diam_um mean',diameter.mean()*1e6,'curve max deviation_um',np.max(np.linalg.norm(curved-straight,axis=2))*1e6,flush=True)
 return curved,straight,rad,P,N,length,diameter,area
def make_hair(points,rad,material,name):
 c=bpy.data.hair_curves.new(name)
 c.add_curves([points.shape[1]]*len(points))
 c.position_data.foreach_set('vector',points.astype(np.float32).ravel())
 att=c.attributes.new('radius','FLOAT','POINT');att.data.foreach_set('value',rad.astype(np.float32).ravel())
 obj=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(obj);c.materials.append(material)
 return obj
def aim(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,energy,diam,color,target):
 d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=diam;d.color=color
 ob=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(ob);ob.location=loc;aim(ob,target);return ob
def setup(out):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU'
 scene.cycles.samples=32;scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.035
 scene.cycles.max_bounces=8;scene.cycles.diffuse_bounces=4;scene.cycles.glossy_bounces=4;scene.cycles.transmission_bounces=6
 scene.cycles.transparent_max_bounces=8;scene.cycles.use_denoising=False
 scene.render.resolution_percentage=100;scene.render.resolution_x=384;scene.render.resolution_y=384
 scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
 scene.render.image_settings.color_depth='8';scene.render.film_transparent=True
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=0.
 scene.render.threads_mode='FIXED';scene.render.threads=4
 scene.world.color=(.025,.025,.025)
 scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.12,.15,.20,1);bg.inputs[1].default_value=.18
 camd=bpy.data.cameras.new('Macro camera');camd.type='ORTHO';camd.ortho_scale=.014;camd.clip_start=.0005;camd.clip_end=1.0
 cam=bpy.data.objects.new('Macro camera',camd);bpy.context.collection.objects.link(cam);scene.camera=cam
 cam.location=(.006,-.060,.004);aim(cam,(.006,0,.001))
 front=light('Large front key',(-.018,-.024,.019),.085,.026,(1,.86,.74),(.003,0,0))
 back=light('Rear grazing rim',(.025,.022,.018),.22,.020,(.78,.88,1),(.010,0,0))
 fill=light('Soft frontal bounce',(.010,-.026,-.014),.017,.034,(1,.89,.75),(.006,0,0))
 return scene,cam,front,back,fill
def render(scene,out,name,samples=40,res=384,seed=812,denoise=False):
 scene.cycles.samples=samples;scene.cycles.seed=seed;scene.cycles.use_denoising=denoise;scene.render.resolution_x=res;scene.render.resolution_y=res
 scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
 print('RENDERED',name,flush=True)
def run():
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 out=Path(args[0] if args else '.');out.mkdir(exist_ok=True)
 quick='--quick' in args
 scene,cam,front,back,fill=setup(out)
 skin=make_skin('Micro-wrinkle geometry',True);smooth=make_skin('Smooth geometry',False)
 mat=skinmat();skin.data.materials.append(mat);smooth.data.materials.append(mat)
 curved,straight,rad,P,N,length,diameter,area=roots()
 m=hairmat();hair=make_hair(curved,rad,m,'Curved tapered vellus');simple=make_hair(straight,rad,m,'Straight chord vellus')
 sub_ids=np.arange(len(curved))[::2];sub_points=curved[sub_ids,:1,:]+.65*(curved[sub_ids]-curved[sub_ids,:1,:]);sub=make_hair(sub_points,.65*rad[sub_ids],m,'Subtle short fine vellus')
 print('SUBTLE count',len(sub_ids),'density',len(sub_ids)/area,'length_mm',length[sub_ids].mean()*650,'diam_um',diameter[sub_ids].mean()*650000,flush=True)
 def choose(mode):
  skin.hide_render=mode=='smooth';smooth.hide_render=mode!='smooth';hair.hide_render=mode!='curved';simple.hide_render=mode!='straight';sub.hide_render=mode!='subtle'
  she=0. if not mode.startswith('sheen') else float(mode.split('_')[1])
  mat.node_tree.nodes.get('Principled BSDF').inputs['Sheen Weight'].default_value=she
 def illumination(kind):
  if kind=='rim':
   front.data.energy=.028;back.data.energy=.15;fill.data.energy=.012
  elif kind=='front':
   front.data.energy=.20;back.data.energy=.015;fill.data.energy=.025
  else:
   front.data.energy=.06;back.data.energy=.12;fill.data.energy=.017
 if '--presentation' in args:
  for kind in ['rim','front']:
   illumination(kind)
   for mode in ['skin','sheen_0.3','straight','curved','subtle']:
    choose(mode);render(scene,out,'presentation_'+kind+'_'+mode,48,384)
  return
 if quick:
  illumination('rim')
  for mode in ['skin','curved','sheen_0.3']:
   choose(mode);render(scene,out,'preview_'+mode,24,256)
  return
 still=['rim'] if '--rim-only' in args else ['front'] if '--front-only' in args else [] if '--motion-only' in args else ['rim','front']
 for kind in still:
  illumination(kind)
  for mode in ['smooth','skin','sheen_0.15','sheen_0.3','sheen_0.6','curved','straight']:
   choose(mode);render(scene,out,kind+'_'+mode,64,384)
 # motion: identical geometry, moving camera and light, fewer samples; keep seed constant.
 for k in ([] if '--rim-only' in args or '--front-only' in args else range(5)):
  t=(k-2)*.0025
  cam.location=(.006+t,-.060,.004+0.003*t);aim(cam,(.006,0,.001))
  back.location=(.025,.022+2*t,.018);aim(back,(.010,0,0));illumination('rim')
  for mode in ['skin','sheen_0.3','curved','straight']:
   choose(mode);render(scene,out,'motion_%d_'%k+mode,20,192)
 # Independent noise control at central pose high-quality same exposure.
 cam.location=(.006,-.060,.004);aim(cam,(.006,0,.001))
 back.location=(.025,.022,.018);aim(back,(.010,0,0));illumination('rim');choose('curved')
 if 'rim' in still:render(scene,out,'rim_curved_repeat',64,384,seed=2041)
 (out/'geometry.json').write_text(json.dumps({'area_mm2':area,'count':len(P),'length_mm':float(length.mean()*1e3),'diam_um':float(diameter.mean()*1e6),'max_curve_deviation_um':float(np.max(np.linalg.norm(curved-straight,axis=2))*1e6)}))
if __name__=='__main__':run()
