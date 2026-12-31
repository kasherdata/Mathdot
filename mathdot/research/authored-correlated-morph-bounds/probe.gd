extends SceneTree
func _initialize():
	var mesh = ArrayMesh.new()
	mesh.add_blend_shape("A")
	mesh.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_RELATIVE
	var base = []
	base.resize(Mesh.ARRAY_MAX)
	base[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(10,0,0),Vector3(11,0,0),Vector3(10,1,0)])
	var delta = []
	delta.resize(Mesh.ARRAY_MAX)
	delta[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(2,0,0),Vector3(2,0,0),Vector3(2,0,0)])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,base,[delta])
	var b=mesh.get_aabb()
	var out=mesh.surface_get_blend_shape_arrays(0)
	print("bounds=",b," stored=",out[0][Mesh.ARRAY_VERTEX]," expected_xmax=13 contains=",b.has_point(Vector3(13,0,0)))
	quit()
