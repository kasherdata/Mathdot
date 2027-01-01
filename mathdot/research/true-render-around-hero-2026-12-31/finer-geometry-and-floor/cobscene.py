import bpy,bmesh
bpy.ops.wm.open_mainfile(filepath='/tmp/w/scene.blend')
o=[o for o in bpy.data.objects if o.name.startswith('sponza')][0]
bm=bmesh.new(); bm.from_mesh(o.data); mi=[m.name for m in o.data.materials].index('Material_9')
bad=[f for f in bm.faces if f.material_index==mi and f.normal.z>.95 and abs(f.calc_center_median().z)<.05]; print('floor faces',len(bad)); bmesh.ops.delete(bm,geom=bad,context='FACES'); bm.to_mesh(o.data)
me=bpy.data.meshes.new('Cobble'); X,Y=30,14; me.from_pydata([(-X,-Y,0),(X,-Y,0),(X,Y,0),(-X,Y,0)],[],[(0,1,2,3)]); uv=me.uv_layers.new(name='UVMap')
for l in me.loops: v=me.vertices[l.vertex_index].co; uv.data[l.index].uv=(v.x/2,v.y/2)
c=bpy.data.objects.new('Cobble',me); bpy.context.scene.collection.objects.link(c)
m=bpy.data.materials.new('Cobble'); m.use_nodes=True; me.materials.append(m); nt=m.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value=.75
def im(f,cs): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load('/tmp/w/tx/'+f); t.image.colorspace_settings.name=cs; return t
nt.links.new(im('cob_c.png','sRGB').outputs[0],b.inputs[0]); k=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(im('cob_n.png','Non-Color').outputs[0],k.inputs[1]); nt.links.new(k.outputs[0],b.inputs['Normal'])
bpy.ops.wm.save_as_mainfile(filepath='/tmp/w/cob.blend'); bpy.ops.export_scene.gltf(filepath='/tmp/w/cob.glb',export_format='GLB',export_tangents=True,export_yup=True,export_animations=False)
