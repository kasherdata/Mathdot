extends SceneTree

func _initialize():
	var argv = OS.get_cmdline_user_args()
	var file = argv[0] if argv.size() > 0 else "res://fixture_source.json"
	var data = JSON.parse_string(FileAccess.get_file_as_string(file))
	if data == null:
		push_error("Cannot read fixture source")
		quit(2)
		return
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://assets"))
	var count := 0
	for key in data.meshes:
		var s = data.meshes[key]
		var v := PackedVector3Array()
		var n := PackedVector3Array()
		var uv := PackedVector2Array()
		var ii := PackedInt32Array()
		for a in s.p: v.append(Vector3(a[0],a[1],a[2]))
		for a in s.n: n.append(Vector3(a[0],a[1],a[2]))
		for a in s.uv: uv.append(Vector2(a[0],a[1]))
		for a in s.i: ii.append(int(a))
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = v
		arr[Mesh.ARRAY_NORMAL] = n
		arr[Mesh.ARRAY_TEX_UV] = uv
		arr[Mesh.ARRAY_INDEX] = ii
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		var path := "res://assets/" + str(key) + ".res"
		if ResourceSaver.save(mesh,path,ResourceSaver.FLAG_COMPRESS) != OK:
			push_error("Resource save failed " + path)
			quit(3)
			return
		var read := ResourceLoader.load(path,"ArrayMesh",ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
		var back := read.surface_get_arrays(0)
		if back[Mesh.ARRAY_VERTEX] != v or back[Mesh.ARRAY_INDEX] != ii or back[Mesh.ARRAY_TEX_UV] != uv:
			push_error("Mesh resource readback differs: " + path)
			quit(4)
			return
		print("MESH ",key," ",v.size()," vertices ",ii.size()/3," triangles")
		count += 1
	for key in data.heightmaps:
		var s = data.heightmaps[key]
		var v := PackedFloat32Array()
		for a in s.values: v.append(float(a))
		var image := Image.create_from_data(int(s.size),int(s.size),false,Image.FORMAT_RF,v.to_byte_array())
		var path := "res://assets/" + str(key) + "-height.res"
		if ResourceSaver.save(image,path,ResourceSaver.FLAG_COMPRESS) != OK:
			push_error("Height resource save failed")
			quit(5)
			return
		var read := ResourceLoader.load(path,"Image",ResourceLoader.CACHE_MODE_IGNORE) as Image
		if not read or read.get_width() != int(s.size) or read.get_height() != int(s.size) or read.get_data() != image.get_data():
			push_error("Height resource dimensions differ")
			quit(6)
			return
		print("HEIGHT ",key," ",s.size,"x",s.size)
		count += 1
	print("GENERATED ",count)
	quit()
