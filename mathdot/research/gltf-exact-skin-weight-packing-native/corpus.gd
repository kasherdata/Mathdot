extends SceneTree
func find_mesh(n:Node)->ArrayMesh:
	if n is MeshInstance3D and n.mesh is ArrayMesh:return n.mesh
	for ch in n.get_children():
		var m=find_mesh(ch)
		if m!=null:return m
	return null
func measure(row:Dictionary,opt:bool)->Dictionary:
	var doc=GLTFDocument.new();doc.mathdot_exact_skin_weight_packing=opt
	var state=GLTFState.new()
	var err=doc.append_from_file("res://%s.glb"%row.name,state)
	if err!=OK:return {"error":err}
	var n=doc.generate_scene(state)
	var m=find_mesh(n)
	if m==null:return {"error":"no mesh"}
	var arr=m.surface_get_arrays(0)
	var verts:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
	var bones:PackedInt32Array=arr[Mesh.ARRAY_BONES]
	var weights:PackedFloat32Array=arr[Mesh.ARRAY_WEIGHTS]
	var count=int(row.n)
	var sum_bad=0;var weight_bad=0;var max_deficit=0;var malformed=0;var seen={}
	for i in verts.size():
		var p=verts[i]
		var tri=int(floor(p.x/2.0));var v=1 if roundi(p.x)%2 else 2 if p.y>.5 else 0
		var id=tri*3+v
		if id<0 or id>=int(row.N) or seen.has(id):malformed+=1;continue
		seen[id]=true
		var orig=row.codes[id]
		var total=0
		for j in count:
			var code=roundi(weights[i*count+j]*65535.0)
			total+=code
			if not orig.has(str(bones[i*count+j])) or code!=int(orig[str(bones[i*count+j])]):weight_bad+=1
		if total!=65535:sum_bad+=1
		max_deficit=max(max_deficit,65535-total)
	n.free()
	return {"vertices":verts.size(),"seen":seen.size(),"code_checks":verts.size()*count,"weight_bad":weight_bad,"sum_bad":sum_bad,"max_deficit":max_deficit,"malformed":malformed}
func _initialize():
	call_deferred("run")
func run():
	var manifest=JSON.parse_string(FileAccess.get_file_as_string("res://corpus_expected.json"))
	var results=[]
	var failed=false
	for row in manifest:
		var a=measure(row,false)
		var b=measure(row,true)
		results.append({"name":row.name,"ordinary":a,"opted":b})
		if b.has("error") or b.weight_bad!=0 or b.sum_bad!=0 or b.malformed!=0 or b.seen!=int(row.N):failed=true
	print("NATIVE_SKIN_CORPUS ",JSON.stringify({"results":results,"failed":failed}))
	quit(1 if failed else 0)
