import bpy,json
from pathlib import Path
root=Path(__file__).parent/'rocketbox_source'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(root/'Export/Female_Adult_15_facial.fbx'),use_image_search=False)
# Source FBX uses a 0.01 armature object scale. The glTF exporter otherwise
# generates meter-space mesh vertices beneath the scaled armature, giving the
# imported local mesh a 1.7cm transformed AABB although the skeleton is adult-size.
# Apply only the armature object scale via Blender, preserving bone world rest.
arm=next(o for o in bpy.data.objects if o.type=='ARMATURE')
# The source Take001 action keys the original centimetre armature object scale.
# The derivative deliberately exports no source animation, so clear that
# object action before applying scale; otherwise export resets it to .01.
arm.animation_data_clear()
bpy.ops.object.select_all(action='DESELECT');arm.select_set(True);bpy.context.view_layer.objects.active=arm
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.context.view_layer.update()
# Relink the exact bounded, original MIT image dependency; no other files.
for img in list(bpy.data.images):
 name=Path(img.filepath.replace('\\','/')).name
 base=Path(name).stem
 matches=list((root/'Derived').glob(base+'.*'))
 if len(matches)==1:
  img.filepath=str(matches[0]);img.reload();img.pack()
# Rig stays intact. Preserve source base color/normal and alpha; source specular
# maps are not roughness, so don't reinterpret them. Ordinary roughness .60.
for m in bpy.data.materials:
 if not m.use_nodes:continue
 nodes=m.node_tree.nodes;links=m.node_tree.links
 bs=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
 if bs is None:continue
 for link in list(bs.inputs['Roughness'].links):links.remove(link)
 bs.inputs['Roughness'].default_value=.60
 bs.inputs['Metallic'].default_value=0
 for n in nodes:
  if n.type=='TEX_IMAGE' and n.image is not None:
   if 'normal' in n.image.filepath:n.image.colorspace_settings.name='Non-Color'
   elif 'specular' in n.image.filepath:n.image.colorspace_settings.name='Non-Color'
 # The historical default specular scalar gets a normal dielectric proxy.
 spec_in=bs.inputs.get('Specular IOR Level')
 if spec_in is not None:
  for link in list(spec_in.links):links.remove(link)
  spec_in.default_value=.5
 if 'opacity' in m.name:
  color=next((n for n in nodes if n.type=='TEX_IMAGE' and n.image and 'opacity_color' in n.image.filepath),None)
  if color is not None:
   links.new(color.outputs['Color'],bs.inputs['Base Color']);links.new(color.outputs['Alpha'],bs.inputs['Alpha'])
   if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'
# No external .fbx dependencies; GLB embeds resized color and normal maps.
out=Path(__file__).parent/'assets'/'avatar';out.mkdir(parents=True,exist_ok=True)
path=out/'rocketbox_f018.glb'
bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_animations=False,export_morph=True,export_morph_normal=True,export_skins=True,export_apply=False)
print('DERIVED',path.stat().st_size)
print('MESH',[(x.name,len(x.data.vertices),len(x.data.shape_keys.key_blocks) if x.data.shape_keys else 0) for x in bpy.data.objects if x.type=='MESH'])
