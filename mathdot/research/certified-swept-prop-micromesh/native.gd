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
		var uv=PackedVector2Array()
		var idx=PackedInt32Array()
		for i in range(d.positions.size()):
			var x=d.positions[i]
			var y=d.normals[i]
			p.append(Vector3(x[0],x[1],x[2]))
			n.append(Vector3(y[0],y[1],y[2]))
			uv.append(Vector2(float(i/65)/64.0,float(i%65)/64.0))
		for i in range(64):
			for j in range(64):
				var a=i*65+j
				var b=(i+1)*65+j
				var c=a+1
				var q=b+1
				idx.append_array(PackedInt32Array([a,q,b,a,c,q]))
		var arr=[]
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX]=p
		arr[Mesh.ARRAY_NORMAL]=n
		arr[Mesh.ARRAY_TEX_UV]=uv
		arr[Mesh.ARRAY_INDEX]=idx
		var imp=ImporterMesh.new()
		imp.add_surface(Mesh.PRIMITIVE_TRIANGLES,arr)
		imp.generate_lods(60.0,0.0,[])
		var lods=[]
		for i in range(imp.get_surface_lod_count(0)):
			lods.append({"size":imp.get_surface_lod_size(0,i),"indices":Array(imp.get_surface_lod_indices(0,i))})
		out.store_line(JSON.stringify({"kind":d.kind,"seed":d.seed,"lods":lods}))
		print(d.kind," ",d.seed," ",lods.map(func(x): return x.indices.size()/3))
	quit()
