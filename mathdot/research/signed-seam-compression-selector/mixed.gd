extends SceneTree
func vec(a: Array) -> Vector3:
	return Vector3(float(a[0]),float(a[1]),float(a[2]))
func dist2(a: Vector3,b: Vector3) -> float:
	var x: float = float(a.x)-float(b.x)
	var y: float = float(a.y)-float(b.y)
	var z: float = float(a.z)-float(b.z)
	return x*x+y*y+z*z
func _initialize() -> void:
	var native: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://native.json"))
	var results: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://results.json"))
	var fails := 0
	var rows := 0
	var surfaces := 0
	var compressed_count := 0
	var max_gap := 0.0
	for row in results.rows:
		var s: Dictionary = native.sets[int(row.seed)]
		var mesh := ArrayMesh.new()
		for i in range(12):
			var arrays := []
			arrays.resize(Mesh.ARRAY_MAX)
			var points := PackedVector3Array()
			for p in s.surfaces[i].raw:
				points.append(vec(p))
			arrays[Mesh.ARRAY_VERTEX] = points
			var compress: bool = int(row.selection[i])==1
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_POINTS,arrays,[],{},Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if compress else 0)
			if compress:
				compressed_count += 1
			surfaces += 1
		if mesh.get_surface_count()!=12:
			fails+=1
			continue
		var decoded := []
		for i in range(12):
			var p: PackedVector3Array = mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
			decoded.append(p)
			var compress: bool = int(row.selection[i])==1
			var expected: Array = s.surfaces[i].compressed if compress else s.surfaces[i].raw
			if ((mesh.surface_get_format(i)&Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)!=0)!=compress:
				fails+=1
			if p.size()!=expected.size():
				fails+=1
				continue
			for j in range(p.size()):
				if p[j]!=vec(expected[j]):
					fails+=1
				if dist2(p[j],vec(s.surfaces[i].raw[j]))>0.0002*0.0002:
					fails+=1
		for e in s.edges:
			for j in range(e.li.size()):
				var a: Vector3=decoded[int(e.u)][int(e.li[j])]
				var b: Vector3=decoded[int(e.v)][int(e.ri[j])]
				var gap:=dist2(a,b)
				max_gap=maxf(max_gap,sqrt(gap))
				if gap>float(row.tolerance)*float(row.tolerance):
					fails+=1
		rows+=1
	print("Native mixed-surface sets=",rows," surfaces=",surfaces," compressed=",compressed_count," failures=",fails," max_gap=",max_gap)
	quit(0 if fails==0 and compressed_count>0 else 1)

