extends SceneTree
func _initialize():
	var arguments = OS.get_cmdline_user_args()
	var dir = arguments[0]
	var source = JSON.parse_string(FileAccess.get_file_as_string(dir + "/source.json"))
	var result = {}
	for key in source:
		var s = source[key]
		var v = PackedVector3Array()
		var n = PackedVector3Array()
		var uv = PackedVector2Array()
		var ii = PackedInt32Array()
		for a in s.vertices: v.append(Vector3(a[0],a[1],a[2]))
		for a in s.normals: n.append(Vector3(a[0],a[1],a[2]))
		for a in s.uv: uv.append(Vector2(a[0],a[1]))
		for a in s.indices: ii.append(int(a))
		var arr = []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX]=v
		arr[Mesh.ARRAY_NORMAL]=n
		arr[Mesh.ARRAY_TEX_UV]=uv
		arr[Mesh.ARRAY_INDEX]=ii
		var im = ImporterMesh.new()
		im.add_surface(Mesh.PRIMITIVE_TRIANGLES, arr)
		im.generate_lods(60., 25., [])
		var va=[]
		var actual=im.get_surface_arrays(0)[Mesh.ARRAY_VERTEX]
		for a in actual: va.append([a.x,a.y,a.z])
		var lods=[]
		for j in range(im.get_surface_lod_count(0)):
			lods.append({"size":im.get_surface_lod_size(0,j), "indices":Array(im.get_surface_lod_indices(0,j))})
		result[key]={"vertices":va,"lods":lods}
		print(key," native vertices ",va.size()," LODs ",lods.size())
	var file=FileAccess.open(dir+"/native.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(result))
	file.close()
	quit()
