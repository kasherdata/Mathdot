extends SceneTree
const OUT := "res://generated/"
var failures: Array[String] = []
var rows: Dictionary = {}
var raw_arrays: Dictionary = {}

func check(ok: bool, label: String) -> void:
	if not ok:
		failures.append(label)
		push_error(label)

func _initialize() -> void:
	call_deferred("_run")

func read_v3(f: FileAccess, n: int) -> PackedVector3Array:
	var p := f.get_buffer(n * 12).to_float32_array()
	var a := PackedVector3Array()
	a.resize(n)
	for j in n:
		a[j] = Vector3(p[3*j],p[3*j+1],p[3*j+2])
	return a

func read_source() -> Dictionary:
	var f := FileAccess.open("res://source_meshes.bin", FileAccess.READ)
	check(f != null, "source binary exists")
	if f == null:
		return {}
	check(f.get_buffer(4).get_string_from_ascii() == "ORN1", "source magic")
	var res: Dictionary = {}
	var count := f.get_32()
	for z in count:
		var name := f.get_buffer(f.get_32()).get_string_from_utf8()
		var surfaces: Array = []
		for k in f.get_32():
			var n := f.get_32()
			var ni := f.get_32()
			var a: Array = []
			a.resize(Mesh.ARRAY_MAX)
			a[Mesh.ARRAY_VERTEX] = read_v3(f,n)
			a[Mesh.ARRAY_NORMAL] = read_v3(f,n)
			a[Mesh.ARRAY_TANGENT] = f.get_buffer(n*16).to_float32_array()
			a[Mesh.ARRAY_INDEX] = f.get_buffer(ni*4).to_int32_array()
			surfaces.append(a)
		res[name] = surfaces
	check(f.get_position()==f.get_length(),"source byte exact EOF")
	return res

func material(k: int) -> StandardMaterial3D:
	var colors := [Color(0.82,0.46,0.10),Color(0.48,0.22,0.045),Color(0.035,0.19,0.24),Color(0.19,0.026,0.047)]
	var m := StandardMaterial3D.new()
	m.resource_name = "Ornament_Material_%d" % k
	m.albedo_color = colors[k].linear_to_srgb()
	m.metallic = [0.98,0.94,0.65,0.68][k]
	m.roughness = [0.26,0.39,0.31,0.38][k]
	m.cull_mode = BaseMaterial3D.CULL_BACK
	return m

func hash_bytes(a: PackedByteArray) -> String:
	var h := HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	if not a.is_empty():
		h.update(a)
	return h.finish().hex_encode()

func surface_info(mesh: ArrayMesh) -> Dictionary:
	var totals: Dictionary = {"vertex_bytes":0,"attribute_bytes":0,"index_bytes":0,"skin_bytes":0,"lod_index_bytes":0,"vertices":0,"triangles":0,"surfaces":[]}
	for k in mesh.get_surface_count():
		var d: Dictionary = RenderingServer.mesh_get_surface(mesh.get_rid(), k)
		# RenderingServer data is actual native packed vertex/index representation, not a calculated stride.
		if d.is_empty():
			var saved: Array = mesh.get("_surfaces")
			if k < saved.size():
				d = saved[k]
		check(d.has("vertex_data"),"native surface data available %s %d" % [mesh.resource_name,k])
		var v: PackedByteArray = d.get("vertex_data",PackedByteArray())
		var a: PackedByteArray = d.get("attribute_data",PackedByteArray())
		var i: PackedByteArray = d.get("index_data",PackedByteArray())
		var s: PackedByteArray = d.get("skin_data",PackedByteArray())
		var lob := 0
		for lod in d.get("lods",[]):
			lob += lod.get("index_data",PackedByteArray()).size()
		var row: Dictionary = {"format":int(d.get("format",0)),"vertex_bytes":v.size(),"attribute_bytes":a.size(),"index_bytes":i.size(),"skin_bytes":s.size(),"lod_index_bytes":lob,"vertices":mesh.surface_get_array_len(k),"triangles":mesh.surface_get_array_index_len(k)/3,"vertex_hash":hash_bytes(v),"attribute_hash":hash_bytes(a),"index_hash":hash_bytes(i),"skin_hash":hash_bytes(s)}
		for field in ["vertex_bytes","attribute_bytes","index_bytes","skin_bytes","lod_index_bytes","vertices","triangles"]:
			totals[field] += row[field]
		totals["surfaces"].append(row)
	totals["packed_total"] = totals.vertex_bytes+totals.attribute_bytes+totals.index_bytes+totals.skin_bytes+totals.lod_index_bytes
	return totals

func make_mesh(name: String, surfaces: Array, compress: bool) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	mesh.resource_name = name
	for k in surfaces.size():
		var flags := Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if compress else 0
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,surfaces[k],[],{},flags)
		check(mesh.get_surface_count()==k+1,"surface added "+name)
		if mesh.get_surface_count() == k+1:
			mesh.surface_set_material(k,material(k))
			mesh.surface_set_name(k,"material_%d"%k)
	return mesh

func compare_arrays(mesh: ArrayMesh, original: Array, compressed: bool, label: String) -> Dictionary:
	var pos_max := 0.0
	var angle_max := 0.0
	var tangent_max := 0.0
	var ortho_max := 0.0
	var normal_len_err := 0.0
	var index_count := 0
	var mismatches := 0
	var vertices := 0
	var bad_w := 0
	var bound_max := 0.0
	for k in original.size():
		var input: Array = original[k]
		var actual := mesh.surface_get_arrays(k)
		var p: PackedVector3Array = input[Mesh.ARRAY_VERTEX]
		var q: PackedVector3Array = actual[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = input[Mesh.ARRAY_NORMAL]
		var g: PackedVector3Array = actual[Mesh.ARRAY_NORMAL]
		var t: PackedFloat32Array = input[Mesh.ARRAY_TANGENT]
		var h: PackedFloat32Array = actual[Mesh.ARRAY_TANGENT]
		var i: PackedInt32Array = input[Mesh.ARRAY_INDEX]
		var j: PackedInt32Array = actual[Mesh.ARRAY_INDEX]
		check(p.size()==q.size() and n.size()==g.size() and i.size()==j.size() and h.size()==t.size(),"array lengths "+label)
		if q.size()!=p.size() or g.size()!=n.size() or j.size()!=i.size() or h.size()!=t.size():
			continue
		vertices += p.size()
		var aabb := AABB(p[0],Vector3.ZERO)
		for a in p:
			aabb = aabb.expand(a)
		var bound := aabb.size.length()/65535.0+0.000002 if compressed else 0.000001
		bound_max=max(bound_max,bound)
		for z in p.size():
			var d := p[z].distance_to(q[z])
			pos_max = max(pos_max,d)
			if d>bound: mismatches += 1
			var u := n[z].normalized()
			var v := g[z].normalized()
			angle_max=max(angle_max,rad_to_deg(atan2(u.cross(v).length(),u.dot(v))))
			var ta := Vector3(t[z*4],t[z*4+1],t[z*4+2]).normalized()
			var tb := Vector3(h[z*4],h[z*4+1],h[z*4+2]).normalized()
			tangent_max=max(tangent_max,rad_to_deg(atan2(ta.cross(tb).length(),ta.dot(tb))))
			ortho_max=max(ortho_max,abs(v.dot(tb)))
			normal_len_err=max(normal_len_err,abs(g[z].length()-1.0))
			if signf(t[z*4+3]) != signf(h[z*4+3]): bad_w+=1
		index_count+=i.size()
		check(i==j,"indices exact "+label+" %d"%k)
	check(mismatches==0,"position quantization bound "+label)
	check(bad_w==0,"tangent sign exact "+label)
	check(angle_max<1.0 and tangent_max<1.0 and ortho_max<0.02,"normal/tangent ≤1 degree "+label)
	return {"vertices":vertices,"indices":index_count,"position_max":pos_max,"position_bound_max":bound_max,"position_violations":mismatches,"normal_deg_max":angle_max,"tangent_deg_max":tangent_max,"normal_length_error_max":normal_len_err,"normal_tangent_dot_abs_max":ortho_max,"tangent_sign_mismatch":bad_w}

func save_reload(name: String, mesh: ArrayMesh, arrays: Array, compressed: bool) -> Dictionary:
	var raw_path := OUT+name+"_plain.res"
	var path := OUT+name+".res"
	check(ResourceSaver.save(mesh,raw_path)==OK,"plain save "+name)
	check(ResourceSaver.save(mesh,path,ResourceSaver.FLAG_COMPRESS)==OK,"file compress save "+name)
	var reread := ResourceLoader.load(path,"ArrayMesh",ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
	check(reread!=null,"resource load "+name)
	var before := surface_info(mesh)
	var after := surface_info(reread)
	check(before==after,"exact native packed hashes and sizes reload "+name)
	var errors := compare_arrays(reread,arrays,compressed,name)
	var both: Dictionary = {"native":after,"decoded":errors,"plain_disk_bytes":FileAccess.open(raw_path,FileAccess.READ).get_length(),"compressed_disk_bytes":FileAccess.open(path,FileAccess.READ).get_length(),"sha256":FileAccess.get_sha256(path)}
	check(after.packed_total>0,"native bytes nonzero "+name)
	return both

func compact(a: Array, idx: PackedInt32Array) -> Array:
	var used: Dictionary = {}
	var p := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var i := PackedInt32Array()
	for old in idx:
		if not used.has(old):
			used[old]=p.size()
			p.append(a[Mesh.ARRAY_VERTEX][old])
			n.append(a[Mesh.ARRAY_NORMAL][old])
			for z in 4: t.append(a[Mesh.ARRAY_TANGENT][old*4+z])
		i.append(used[old])
	var o: Array=[]
	o.resize(Mesh.ARRAY_MAX)
	o[Mesh.ARRAY_VERTEX]=p
	o[Mesh.ARRAY_NORMAL]=n
	o[Mesh.ARRAY_TANGENT]=t
	o[Mesh.ARRAY_INDEX]=i
	return o

func importer_controls() -> Dictionary:
	var imp := ImporterMesh.new()
	var fine: Array = raw_arrays.fine
	for k in fine.size():
		imp.add_surface(Mesh.PRIMITIVE_TRIANGLES,fine[k],[],{},material(k),"material_%d"%k)
	var begin := Time.get_ticks_usec()
	imp.generate_lods(25.0,60.0,[])
	var elapsed := Time.get_ticks_usec()-begin
	var levels: Array = []
	var lod_mesh := imp.get_mesh()
	check(lod_mesh != null,"official importer mesh")
	var full_info := surface_info(lod_mesh)
	check(ResourceSaver.save(lod_mesh,OUT+"native_importer_lods.res",ResourceSaver.FLAG_COMPRESS)==OK,"save native importer with LODs")
	var picked: Dictionary={"low":[],"mid":[]}
	var targets: Dictionary={}
	for k in imp.get_surface_count():
		var source := imp.get_surface_arrays(k)
		var l: Array = []
		for j in imp.get_surface_lod_count(k):
			var ix := imp.get_surface_lod_indices(k,j)
			l.append({"lod":j,"edge":imp.get_surface_lod_size(k,j),"triangles":ix.size()/3})
		levels.append(l)
		for q in ["low","mid"]:
			var target: int = raw_arrays[q][k][Mesh.ARRAY_INDEX].size()/3
			var best: PackedInt32Array = source[Mesh.ARRAY_INDEX]
			var distance: int = absi(best.size()/3-target)
			for j in imp.get_surface_lod_count(k):
				var ix := imp.get_surface_lod_indices(k,j)
				var e := absi(ix.size()/3-target)
				if e<distance:
					distance=e
					best=ix
			picked[q].append(compact(source,best))
	for q in ["low","mid"]:
		var nm: String = "official_nearest_"+q+"_attr"
		var r:=make_mesh(nm,picked[q],true)
		rows[nm]=save_reload(nm,r,picked[q],true)
		targets[q]=rows[nm].native.triangles
	return {"levels":levels,"elapsed_CPU_usec":elapsed,"native_all_LOD_buffers":full_info,"nearest_selected_triangles":targets,"note":"Official ImporterMesh generated automatic levels; selected closest per material independently. Counts may not exactly match original authored tiers. Forced compact static copies contain no auto LOD."}

func _run() -> void:
	DirAccess.make_dir_recursive_absolute(OUT)
	raw_arrays=read_source()
	for label in raw_arrays:
		for flag in [false,true]:
			var name: String=label+("_attr" if flag else "_raw")
			var mesh:=make_mesh(name,raw_arrays[label],flag)
			rows[name]=save_reload(name,mesh,raw_arrays[label],flag)
			print(name, " ", rows[name].native.packed_total, " bytes; triangles ",rows[name].native.triangles)
	var importer := importer_controls()
	var report := {"engine":Engine.get_version_info(),"native_resources":rows,"official_importer":importer,"failures":failures}
	var f:=FileAccess.open(OUT+"native_report.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(report,"\t"))
	print("NATIVE_GENERATION_FAILURES ",failures.size())
	quit(0 if failures.is_empty() else 1)
