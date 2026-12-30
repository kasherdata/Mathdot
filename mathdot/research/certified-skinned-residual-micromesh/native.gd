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
		var t=PackedFloat32Array()
		var uv=PackedVector2Array()
		var bones=PackedInt32Array()
		var weights=PackedFloat32Array()
		var mp=PackedVector3Array()
		var mn=PackedVector3Array()
		var mt=PackedFloat32Array()
		for i in range(d.P.size()):
			var a=d.P[i];var b=d.N[i];var c=d.T[i];var q=d.D[i];var e=d.N1[i];var g=d.T1[i]
			p.append(Vector3(a[0],a[1],a[2]));n.append(Vector3(b[0],b[1],b[2]));t.append_array(PackedFloat32Array([c[0],c[1],c[2],1.0]))
			mp.append(Vector3(a[0]+q[0],a[1]+q[1],a[2]+q[2]));mn.append(Vector3(e[0],e[1],e[2]));mt.append_array(PackedFloat32Array([g[0],g[1],g[2],1.0]))
			var u=d.UV[i];uv.append(Vector2(u[0],u[1]))
			bones.append_array(PackedInt32Array([0,1,0,0]));var w=float(d.W[i]);weights.append_array(PackedFloat32Array([1.0-w,w,0,0]))
		var arr=[];arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX]=p;arr[Mesh.ARRAY_NORMAL]=n;arr[Mesh.ARRAY_TANGENT]=t;arr[Mesh.ARRAY_TEX_UV]=uv;arr[Mesh.ARRAY_BONES]=bones;arr[Mesh.ARRAY_WEIGHTS]=weights;arr[Mesh.ARRAY_INDEX]=PackedInt32Array(d.indices)
		var blend=[];blend.resize(Mesh.ARRAY_MAX);blend[Mesh.ARRAY_VERTEX]=mp;blend[Mesh.ARRAY_NORMAL]=mn;blend[Mesh.ARRAY_TANGENT]=mt
		var all=[]
		for pose in [[0.0,0.0],[90.0,45.0],[90.0,-45.0]]:
			var imp=ImporterMesh.new();imp.add_blend_shape("flex");imp.set_blend_shape_mode(Mesh.BLEND_SHAPE_MODE_NORMALIZED)
			var blends:Array[Array]=[blend]
			imp.add_surface(Mesh.PRIMITIVE_TRIANGLES,arr,blends)
			var basis=Basis(Vector3.UP,deg_to_rad(pose[0]))*Basis(Vector3.BACK,deg_to_rad(pose[1]));var pivot=Vector3(0,0,.3)
			var transforms=[Transform3D.IDENTITY,Transform3D(basis,pivot-basis*pivot)]
			imp.generate_lods(60.0,0.0,transforms)
			var lods=[]
			for j in range(imp.get_surface_lod_count(0)):
				lods.append({"distance":imp.get_surface_lod_size(0,j),"indices":Array(imp.get_surface_lod_indices(0,j))})
			all.append({"pose":pose,"lods":lods})
		out.store_line(JSON.stringify({"kind":d.kind,"seed":d.seed,"morphs":1,"bones":2,"pose_lods":all}))
		print(d.kind," ",d.seed," ",all.map(func(x):return x.lods.map(func(y):return y.indices.size()/3)))
	quit()
