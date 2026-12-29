extends SceneTree
var state:int = 0x731b5d21
func rnd() -> float:
	state = (state ^ (state << 13)) & 0xffffffff
	state = (state ^ (state >> 17)) & 0xffffffff
	state = (state ^ (state << 5)) & 0xffffffff
	return float(state) / 4294967296.0
func vec(v: Vector3) -> Array:
	return [v.x,v.y,v.z]
func make_mesh(p: PackedVector3Array, compress: bool) -> Array:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = p
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_POINTS, arrays, [], {}, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if compress else 0)
	if mesh.get_surface_count() != 1:
		return []
	if compress and (mesh.surface_get_format(0) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES) == 0:
		return []
	var decoded: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var out := []
	for v in decoded:
		out.append(vec(v))
	return out
func _initialize() -> void:
	var sets := []
	var fail := 0
	var changed := 0
	for seed in range(32):
		var surfaces := []
		var centers := []
		var edges := []
		for i in range(12):
			@warning_ignore("integer_division")
			centers.append(Vector3(float(i % 4),float(i / 4),0.2*rnd()))
			surfaces.append(PackedVector3Array())
		var pairs := []
		for i in range(12):
			if i % 4 < 3:
				pairs.append([i,i+1])
			if i < 8:
				pairs.append([i,i+4])
		if seed % 4 == 3:
			pairs.append([0,5])
			pairs.append([5,10])
		for pair in pairs:
			var u: int = pair[0]
			var v: int = pair[1]
			var midpoint: Vector3 = (centers[u]+centers[v])*0.5
			var pu: PackedVector3Array = surfaces[u]
			var pv: PackedVector3Array = surfaces[v]
			var li := []
			var ri := []
			for j in range(3):
				var pos := midpoint+Vector3((rnd()-0.5)*0.7,(rnd()-0.5)*0.7,(rnd()-0.5)*0.9)
				li.append(pu.size())
				ri.append(pv.size())
				pu.append(pos)
				pv.append(pos)
			surfaces[u]=pu
			surfaces[v]=pv
			edges.append({"u":u,"v":v,"li":li,"ri":ri})
		var native := []
		for i in range(12):
			var p: PackedVector3Array = surfaces[i]
			var c: Vector3 = centers[i]
			# Private original points establish deliberately different AABB charts.
			p.append(c-Vector3(0.3+2*rnd(),0.3+2*rnd(),0.3+2*rnd()))
			p.append(c+Vector3(0.3+2*rnd(),0.3+2*rnd(),0.3+2*rnd()))
			for j in range(4+floori(rnd()*20)):
				p.append(c+Vector3(rnd()-0.5,rnd()-0.5,rnd()-0.5))
			var raw := make_mesh(p,false)
			var compressed := make_mesh(p,true)
			if raw.size()!=p.size() or compressed.size()!=p.size():
				fail += 1
				continue
			for k in range(raw.size()):
				if raw[k] != compressed[k]:
					changed += 1
			native.append({"raw":raw,"compressed":compressed,"cost":p.size()*4})
		if native.size() == 12:
			sets.append({"seed":seed,"surfaces":native,"edges":edges})
	var out := FileAccess.open("res://native.json",FileAccess.WRITE)
	out.store_string(JSON.stringify({"sets":sets,"failures":fail,"changed_vertices":changed}))
	print("Seam packing sets=",sets.size()," failures=",fail," changed_vertices=",changed)
	quit(0 if fail==0 and changed>0 else 1)

