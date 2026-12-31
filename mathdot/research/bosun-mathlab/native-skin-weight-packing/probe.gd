extends SceneTree
func collect_arrays(m: ArrayMesh)->Dictionary:
	var a=m.surface_get_arrays(0)
	if a.size()!=Mesh.ARRAY_MAX or a[Mesh.ARRAY_WEIGHTS]==null:return {"failed":true}
	var w:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
	var b:PackedInt32Array=a[Mesh.ARRAY_BONES]
	var v:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var n=int(w.size()/v.size())
	var sums=[]
	var rows=[]
	for i in v.size():
		var s=0
		var codes=[]
		var bones=[]
		for j in n:
			var q=roundi(w[i*n+j]*65535.0)
			s+=q
			codes.append(q)
			bones.append(b[i*n+j])
		sums.append(s)
		rows.append({"bones":bones,"codes":codes})
	return {"n":n,"vertices":v.size(),"sums":sums,"rows":rows,"flag8":bool(m.surface_get_format(0)&Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)}
func find_mesh(n:Node)->ArrayMesh:
	if n is MeshInstance3D and n.mesh is ArrayMesh:return n.mesh
	for ch in n.get_children():
		var m=find_mesh(ch)
		if m!=null:return m
	return null
func direct(codes:Array,D:float,normalize:bool)->Dictionary:
	var a=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3.ZERO,Vector3.RIGHT,Vector3.UP])
	var w=PackedFloat32Array()
	var b=PackedInt32Array()
	var normalized_values=PackedFloat32Array()
	var sum32=PackedFloat32Array([0.0])
	for q in codes:
		normalized_values.append(float(q)/D)
		sum32[0]+=normalized_values[-1]
	if normalize and sum32[0]>0:
		for i in normalized_values.size():normalized_values[i]/=sum32[0]
	for i in 3:
		for j in codes.size():
			w.append(normalized_values[j]);b.append(j)
	a[Mesh.ARRAY_WEIGHTS]=w;a[Mesh.ARRAY_BONES]=b
	var m=ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{},Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
	return collect_arrays(m)
func _initialize():
	call_deferred("run")
func run():
	var result={}
	for name in ["u16","u16_permuted","u8"]:
		var doc=GLTFDocument.new()
		var state=GLTFState.new()
		var err=doc.append_from_file("res://%s.glb"%name,state)
		if err!=OK:result[name]={"error":err};continue
		var n=doc.generate_scene(state)
		var m=find_mesh(n)
		result[name]=collect_arrays(m) if m!=null else {"failed":true}
		n.free()
	for c in [[2159,10113,9438,6123,11375,13519,10910,1898],[0,64,0,33,0,67,0,91]]:
		var D=65535.0 if c[0]>0 else 255.0
		result["direct_%d_raw"%int(D)]=direct(c,D,false)
		result["direct_%d_normalized"%int(D)]=direct(c,D,true)
	print("NATIVE_SKIN_WEIGHT ",JSON.stringify(result))
	quit()
