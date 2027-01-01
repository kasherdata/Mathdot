extends SceneTree
func make_mesh(mode, shapes):
	var mesh=ArrayMesh.new()
	for i in shapes.size():
		mesh.add_blend_shape("Shape%d" % i)
	mesh.blend_shape_mode=mode
	var base=[]
	base.resize(Mesh.ARRAY_MAX)
	base[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(10,0,0),Vector3(11,0,0),Vector3(10,1,0)])
	var blends=[]
	for points in shapes:
		var arr=[]
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX]=PackedVector3Array(points)
		blends.append(arr)
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,base,blends)
	return mesh
func _initialize():
	var rel=make_mesh(Mesh.BLEND_SHAPE_MODE_RELATIVE,[[Vector3(2,0,0),Vector3(2,0,0),Vector3(2,0,0)]])
	var norm=make_mesh(Mesh.BLEND_SHAPE_MODE_NORMALIZED,[[Vector3(12,0,0),Vector3(13,0,0),Vector3(12,1,0)],[Vector3(13,0,0),Vector3(14,0,0),Vector3(13,1,0)]])
	var ri=MeshInstance3D.new()
	ri.mesh=rel
	get_root().add_child(ri)
	ri.set_blend_shape_value(0,1.0)
	var ni=MeshInstance3D.new()
	ni.mesh=norm
	get_root().add_child(ni)
	ni.set_blend_shape_value(0,1.0)
	ni.set_blend_shape_value(1,1.0)
	print("relative aabb=",rel.get_aabb()," raw_weight=",ri.get_blend_shape_value(0)," expected_xmax=13 inside=",rel.get_aabb().has_point(Vector3(13,0,0)))
	print("normalized aabb=",norm.get_aabb()," weights=",ni.get_blend_shape_value(0),",",ni.get_blend_shape_value(1)," convex_expected_x=13.5 inside=",norm.get_aabb().has_point(Vector3(13.5,0,0))," extrapolated_expected_x=16 inside=",norm.get_aabb().has_point(Vector3(16,0,0)))
	ri.custom_aabb=AABB(Vector3(10,-0.001,-0.001),Vector3(3.001,1.002,0.002))
	print("custom relative=",ri.custom_aabb," inside=",ri.custom_aabb.has_point(Vector3(13,0,0)))
	ri.free()
	ni.free()
	quit()
