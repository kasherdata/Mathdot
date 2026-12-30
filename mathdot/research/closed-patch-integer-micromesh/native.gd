extends SceneTree
func _initialize(): call_deferred("run")
func run():
	var f=FileAccess.open("res://source.jsonl",FileAccess.READ)
	var out=FileAccess.open("res://native_lods.jsonl",FileAccess.WRITE)
	while not f.eof_reached():
		var line=f.get_line()
		if line.is_empty(): continue
		var d=JSON.parse_string(line)
		var p=PackedVector3Array()
		var n=PackedVector3Array()
		var idx=PackedInt32Array(d.indices)
		for i in range(d.positions.size()):
			var a=d.positions[i]
			var b=d.normals[i]
			p.append(Vector3(a[0],a[1],a[2]))
			n.append(Vector3(b[0],b[1],b[2]))
		var ar=[]
		ar.resize(Mesh.ARRAY_MAX)
		ar[Mesh.ARRAY_VERTEX]=p
		ar[Mesh.ARRAY_NORMAL]=n
		ar[Mesh.ARRAY_INDEX]=idx
		var imp=ImporterMesh.new()
		imp.add_surface(Mesh.PRIMITIVE_TRIANGLES,ar)
		imp.generate_lods(60.0,0.0,[])
		var lods=[]
		for i in range(imp.get_surface_lod_count(0)):
			lods.append({"distance":imp.get_surface_lod_size(0,i),"indices":Array(imp.get_surface_lod_indices(0,i))})
		out.store_line(JSON.stringify({"kind":d.kind,"seed":d.seed,"lods":lods}))
		print(d.kind," ",d.seed," ",lods.map(func(x): return x.indices.size()/3))
	quit()
