"""Synthetic carved translucent calcite/marble-like medallion.
Actual Blender Cycles CPU, matched geometric/material controls, not measured marble.
"""
import bpy,numpy as np,math,sys,json
from mathutils import Vector
from pathlib import Path
PI=np.pi
def geometry():
 nr=112;nt=256;R=.036
 phi=np.arange(nt)*2*PI/nt
 def dist(a,b):return np.arctan2(np.sin(a-b),np.cos(a-b))
 edge=R*(1+.012*np.sin(phi*7)+.007*np.sin(phi*13+.7))
 for a,depth,width in [(1.1,.0024,.065),(-1.2,.0018,.085),(2.8,.0029,.055),(.1,.0012,.04)]:
  edge-=depth*np.exp(-(dist(phi,a)/width)**2)
 verts=[];faces=[]
 # one center each side, radial rings. Sculpted 8-petal raised motif and recessed concentric lines.
 for side in [1,-1]:
  verts.append((0,0,.0055 if side==1 else -.004))
  for k in range(1,nr+1):
   r=k/nr;x=r*edge*np.cos(phi);y=r*edge*np.sin(phi)
   if side==1:
    petals=(.5+.5*np.cos(8*phi+.7*r))**3
    raised=.0036*np.exp(-((r-.49)/.245)**2)*petals
    boss=.0017*np.exp(-(r/.18)**2)
    ring=-.00080*np.exp(-((r-.79)/.020)**2)-.0004*np.exp(-((r-.86)/.018)**2)
    base=.0037*(1-r*r)+.00045
    ripple=.000026*np.sin(1110*x+300*y)*np.sin(900*y+231*x)*(.3+.7*r)
    z=base+raised+boss+ring+ripple
   else:z=np.full(nt,-.00065-.00335*(1-r*r))
   verts.extend(zip(x,y,z))
 count=1+nr*nt
 for side in [0,1]:
  off=side*count
  for j in range(nt):
   q=(j+1)%nt
   tri=(off,off+1+j,off+1+q)
   faces.append(tri if side==0 else tri[::-1])
  for k in range(1,nr):
   a=off+1+(k-1)*nt;b=a+nt
   for j in range(nt):
    q=(j+1)%nt;quad=(a+j,b+j,b+q,a+q)
    faces.append(quad if side==0 else quad[::-1])
 a=1+(nr-1)*nt;b=count+a
 for j in range(nt):
  q=(j+1)%nt;faces.append((a+j,b+j,b+q,a+q))
 mesh=bpy.data.meshes.new('Watertight carved and chipped medallion');mesh.from_pydata(verts,[],faces);mesh.update(calc_edges=True)
 ob=bpy.data.objects.new('Carved calcite medallion',mesh);bpy.context.collection.objects.link(ob)
 for p in mesh.polygons:p.use_smooth=True
 print('GEOMETRY vertices',len(verts),'faces',len(faces),'min rim thickness_mm approx 1.1',flush=True)
 return ob
def material(mode):
 m=bpy.data.materials.new(mode);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 out=nt.nodes.new('ShaderNodeOutputMaterial')
 def link(a,b):nt.links.new(a,b)
 def mathn(op,a,b=None):
  n=nt.nodes.new('ShaderNodeMath');n.operation=op
  if isinstance(a,(int,float)):n.inputs[0].default_value=a
  else:link(a,n.inputs[0])
  if b is not None:
   if isinstance(b,(int,float)):n.inputs[1].default_value=b
   else:link(b,n.inputs[1])
  return n.outputs[0]
 def mix(a,b,f):
  n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type='MIX';link(f,n.inputs[0])
  for x,i in [(a,1),(b,2)]:
   if isinstance(x,tuple):n.inputs[i].default_value=x
   else:link(x,n.inputs[i])
  return n.outputs[0]
 def scalar_mix(a,b,f):return mathn('ADD',a,mathn('MULTIPLY',b-a,f))
 tc=nt.nodes.new('ShaderNodeTexCoord')
 p=nt.nodes.new('ShaderNodeVectorMath');p.operation='SCALE';link(tc.outputs['Object'],p.inputs[0]);p.inputs['Scale'].default_value=1000.
 xyz=nt.nodes.new('ShaderNodeSeparateXYZ');link(p.outputs[0],xyz.inputs[0])
 X,Y,Z=[xyz.outputs[i] for i in range(3)]
 def noise(scale,detail):
  n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail
  link(p.outputs[0],n.inputs['Vector']);return n.outputs['Fac']
 a=noise(.115,3.);b=noise(.58,2.);fine=noise(1.8,2.)
 phase=mathn('ADD',mathn('ADD',mathn('MULTIPLY',X,.43),mathn('MULTIPLY',Y,.17)),mathn('MULTIPLY',Z,.85))
 phase=mathn('ADD',phase,mathn('ADD',mathn('MULTIPLY',mathn('SUBTRACT',a,.5),4.0),mathn('MULTIPLY',mathn('SUBTRACT',b,.5),.55)))
 def band(ph,lo,hi):
  x=mathn('ABSOLUTE',mathn('SINE',ph));n=nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';n.clamp=True
  link(x,n.inputs['Value']);n.inputs['From Min'].default_value=lo;n.inputs['From Max'].default_value=hi
  n.inputs['To Min'].default_value=1.;n.inputs['To Max'].default_value=0.;return n.outputs[0]
 v1=band(phase,.045,.16)
 phase2=mathn('ADD',mathn('ADD',mathn('MULTIPLY',X,-.20),mathn('MULTIPLY',Y,.64)),mathn('ADD',mathn('MULTIPLY',Z,.40),mathn('MULTIPLY',a,3.5)))
 v2=mathn('MULTIPLY',band(phase2,.025,.10),.48)
 vein=mathn('MAXIMUM',v1,v2)
 pale=mix((.72,.69,.62,1),(.90,.88,.81,1),a)
 dark=mix((.09,.07,.045,1),(.30,.25,.18,1),b)
 col=mix(pale,dark,vein)
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.28;bump.inputs['Distance'].default_value=.000055
 link(fine,bump.inputs['Height'])
 rough=scalar_mix(.24,.40,b)
 if mode in ['opaque','sss_0.45','sss_0.75']:
  bs=nt.nodes.new('ShaderNodeBsdfPrincipled');link(col,bs.inputs['Base Color']);link(rough,bs.inputs['Roughness']);link(bump.outputs['Normal'],bs.inputs['Normal'])
  bs.inputs['IOR'].default_value=1.49
  if mode!='opaque':
   bs.inputs['Subsurface Weight'].default_value=float(mode.split('_')[1]);bs.inputs['Subsurface Radius'].default_value=(1.,.9,.72);bs.inputs['Subsurface Scale'].default_value=.0016
  link(bs.outputs[0],out.inputs['Surface'])
 else:
  glass=nt.nodes.new('ShaderNodeBsdfGlass');glass.inputs['IOR'].default_value=1.49
  glass.inputs['Roughness'].default_value=.19;link(bump.outputs['Normal'],glass.inputs['Normal'])
  if mode=='surface_volume':
   # Strong surface-pigment control with homogeneous scattering, same boundary geometry.
   link(mix((.99,.99,.98,1),(.52,.44,.35,1),vein),glass.inputs['Color'])
  else:glass.inputs['Color'].default_value=(.99,.99,.98,1)
  # Matched near-surface microcrystal diffuse fraction, remaining rough dielectric to volume.
  coat=nt.nodes.new('ShaderNodeBsdfDiffuse');link(col,coat.inputs['Color']);link(rough,coat.inputs['Roughness']);link(bump.outputs['Normal'],coat.inputs['Normal'])
  sm=nt.nodes.new('ShaderNodeMixShader');sm.inputs[0].default_value=.12;link(glass.outputs[0],sm.inputs[1]);link(coat.outputs[0],sm.inputs[2]);link(sm.outputs[0],out.inputs['Surface'])
  sc=nt.nodes.new('ShaderNodeVolumeScatter');sc.inputs['Color'].default_value=(.96,.95,.92,1)
  sc.inputs['Anisotropy'].default_value=.10
  ab=nt.nodes.new('ShaderNodeVolumeAbsorption')
  if mode=='volume_veins':
   # Authored heterogeneous RGB medium, not fitted optical coefficients.
   link(scalar_mix(650.,800.,vein),sc.inputs['Density'])
   link(scalar_mix(22.,2300.,vein),ab.inputs['Density'])
   link(mix((.94,.92,.87,1),(.50,.38,.27,1),vein),ab.inputs['Color'])
  else:
   sc.inputs['Density'].default_value=650.
   ab.inputs['Density'].default_value=22.;ab.inputs['Color'].default_value=(.94,.92,.87,1)
  add=nt.nodes.new('ShaderNodeAddShader');link(sc.outputs[0],add.inputs[0]);link(ab.outputs[0],add.inputs[1]);link(add.outputs[0],out.inputs['Volume'])
 return m
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,energy,size,color):
 d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;d.color=color
 o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc;aim(o,(0,0,0));return o
def setup():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.use_denoising=False
 scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.025
 scene.cycles.max_bounces=40;scene.cycles.diffuse_bounces=5;scene.cycles.glossy_bounces=5;scene.cycles.transmission_bounces=8;scene.cycles.volume_bounces=32
 scene.cycles.volume_step_rate=.75
 scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='8';scene.render.film_transparent=True
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=0
 scene.render.threads_mode='FIXED';scene.render.threads=4
 scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.16,.19,.24,1);bg.inputs[1].default_value=.12
 cd=bpy.data.cameras.new('Carved stone camera');cd.type='ORTHO';cd.ortho_scale=.086;cd.clip_start=.001;cd.clip_end=2
 cam=bpy.data.objects.new('Carved stone camera',cd);bpy.context.collection.objects.link(cam);cam.location=(.025,-.058,.105);aim(cam,(0,0,0));scene.camera=cam
 front=light('Front disk',(-.038,-.04,.07),1.4,.065,(1,.92,.83))
 side=light('Grazing disk',(.06,-.025,.021),.8,.038,(.78,.88,1))
 back=light('Back disk',(.015,.03,-.046),2.2,.042,(1,.78,.55))
 return scene,cam,front,side,back
def render(scene,out,name,res,samples,seed=1337):
 scene.cycles.samples=samples;scene.cycles.seed=seed;scene.render.resolution_x=res;scene.render.resolution_y=res
 scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',name,flush=True)
def run():
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 out=Path(args[0] if args else '.');out.mkdir(exist_ok=True)
 scene,cam,front,side,back=setup();ob=geometry()
 modes=['opaque','sss_0.45','sss_0.75','surface_volume','volume_veins']
 mats={n:material(n) for n in modes};ob.data.materials.append(mats['opaque'])
 def lightset(k):
  if k=='front':front.data.energy=.18;side.data.energy=.012;back.data.energy=.003
  elif k=='side':front.data.energy=.025;side.data.energy=.20;back.data.energy=.012
  else:front.data.energy=.012;side.data.energy=.012;back.data.energy=.36
 def choose(n):ob.data.materials[0]=mats[n]
 if '--quick' in args:
  for k in ['front','rim']:
   lightset(k)
   for n in ['opaque','sss_0.75','volume_veins']:
    choose(n);render(scene,out,'preview_'+k+'_'+n,256,32)
  return
 if '--presentation' in args:
  for k in ['front','side','rim']:
   lightset(k)
   for n in ['opaque','sss_0.75','surface_volume','volume_veins']:
    choose(n);render(scene,out,k+'_'+n,256,128 if n in ['surface_volume','volume_veins'] else 64)
  return
 if '--motion' in args:
  for j in range(5):
   theta=-.45+j*.225;side.location=(.065*math.cos(theta),.065*math.sin(theta),.024);aim(side,(0,0,0));lightset('side')
   for n in ['opaque','sss_0.75','volume_veins']:
    choose(n);render(scene,out,'motion_%d_'%j+n,192,64 if n=='volume_veins' else 32)
  return
 # stronger reference seed controls, separately optional.
 for k in ['front','rim']:
  lightset(k)
  for n in modes:
   choose(n);render(scene,out,k+'_'+n,384,64)
  choose('volume_veins');render(scene,out,k+'_volume_veins_repeat',384,64,seed=2828)
if __name__=='__main__':run()
