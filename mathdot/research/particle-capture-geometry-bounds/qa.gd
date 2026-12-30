extends SceneTree
func _initialize():
 call_deferred("run")
func v(q:Vector3): return [q.x,q.y,q.z]
func b(bb:AABB): return [v(bb.position),v(bb.size)]
func m(t:Transform3D): return [v(t.basis.x),v(t.basis.y),v(t.basis.z),v(t.origin)]
func make_mesh(size:Vector3,offset:Vector3):
 var bm=BoxMesh.new()
 bm.size=size
 var a=bm.surface_get_arrays(0)
 var verts:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
 for i in range(verts.size()): verts[i]+=offset
 a[Mesh.ARRAY_VERTEX]=verts
 var am=ArrayMesh.new()
 am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
 return am
func sample_transform(p:Vector3, ss:Vector3, deg:float):
 return Transform3D(Basis(Vector3.UP,deg_to_rad(deg)).scaled_local(ss),p)
func run():
 var meshes={
  "center":make_mesh(Vector3(2,2,2),Vector3.ZERO),
  "offset":make_mesh(Vector3(2,2,2),Vector3(12,0,0)),
  "thin":make_mesh(Vector3(1,.3,4),Vector3(-1,2,0)),
 }
 var controls=[]
 var I=Transform3D.IDENTITY
 var cases=[
 ["unit",["center"],[sample_transform(Vector3.ZERO,Vector3.ONE,0)],[1],I,true],
 ["offset",["offset"],[sample_transform(Vector3.ZERO,Vector3.ONE,0)],[1],I,true],
 ["large_scale",["center"],[sample_transform(Vector3.ZERO,Vector3(5,1,1),0)],[1],I,true],
 ["small_scale",["center"],[sample_transform(Vector3.ZERO,Vector3(.2,.4,.9),10)],[1],I,true],
 ["rotation",["center"],[sample_transform(Vector3.ZERO,Vector3.ONE,0),sample_transform(Vector3(30,0,0),Vector3.ONE,180)],[1,1],I,true],
 ["rotation_120",["center"],[sample_transform(Vector3(0,2,4),Vector3.ONE,0),sample_transform(Vector3(30,0,0),Vector3.ONE,120)],[1,1],I,true],
 ["rotation_all",["center"],[sample_transform(Vector3(30,4,0),Vector3.ONE,180)],[1],I,true],
 ["rotated_scale_offset",["offset"],[sample_transform(Vector3(5,1,2),Vector3(3,2,1),63)],[1],I,true],
 ["global_emitter_inverse",["center"],[sample_transform(Vector3(10,0,0),Vector3(5,1,1),0)],[1],sample_transform(Vector3(10,0,0),Vector3(.5,1,2),0),false],
 ["multi_pass",["center","offset","thin"],[sample_transform(Vector3(3,-4,1),Vector3(2,1,3),48),sample_transform(Vector3(-2,2,-5),Vector3(1,2,1),23)],[1,1],I,true],
 ["inactive_history",["center"],[sample_transform(Vector3.ZERO,Vector3.ONE,0),sample_transform(Vector3(1000,1000,1000),Vector3.ONE,0)],[1,65536],I,true],
 ]
 var results={}
 for q in cases:
  var result={"mesh_bounds":[],"transforms":[],"truth_bounds":[],"flags":q[3],"emitter":m(q[4]),"local":q[5]}
  for k in q[1]: result.mesh_bounds.append(b(meshes[k].get_aabb()))
  for i in range(q[2].size()):
   var t:Transform3D=q[2][i]
   result.transforms.append(m(t))
   if (q[3][i]&1)==0: continue
   if !q[5]: t=q[4].affine_inverse()*t
   for k in q[1]:
    var mesh:Mesh=meshes[k]
    var bounds=t*mesh.get_aabb()
    var corners=[]
    for p in mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]: corners.append(v(t*p))
    result.truth_bounds.append({"mesh":k,"particle":i,"aabb":b(bounds),"vertices":corners})
  results[q[0]]=result
 var mat=ParticleProcessMaterial.new()
 mat.scale_max=5
 mat.scale_min=5
 mat.angle_max=180
 mat.angle_min=180
 var author={"scale_min":mat.scale_min,"scale_max":mat.scale_max,"angle_min":mat.angle_min,"angle_max":mat.angle_max}
 print(JSON.stringify({"cases":results,"material_readback":author}))
 quit()
