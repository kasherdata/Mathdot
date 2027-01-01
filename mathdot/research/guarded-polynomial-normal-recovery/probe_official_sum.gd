extends SceneTree
func vec(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))
func _initialize() -> void:
	var rows: Array = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures.json"))
	var report := []
	var max_regular := 0.0
	var max_degenerate := 0.0
	var fail := 0
	for row in rows:
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		tool.set_smooth_group(0)
		var p: Array = row.vertices
		for i in range(p.size()):
			tool.add_vertex(Vector3.ZERO)
			tool.add_vertex(vec(p[i]))
			tool.add_vertex(vec(p[(i + 1) % p.size()]))
		tool.generate_normals(true)
		var data := tool.commit_to_arrays()
		var actual: Vector3 = data[Mesh.ARRAY_NORMAL][0]
		var sum := Vector3.ZERO
		for i in range(p.size()):
			sum += vec(p[i]).cross(vec(p[(i + 1) % p.size()])).normalized()
		var expected := sum.normalized()
		var e := rad_to_deg(atan2(actual.cross(expected).length(), actual.dot(expected)))
		if int(row.family) == 6:
			max_degenerate = maxf(max_degenerate, e)
		else:
			max_regular = maxf(max_regular, e)
			if e > 0.02:
				fail += 1
		report.append({"family": row.family, "actual": [actual.x,actual.y,actual.z], "expected": [expected.x,expected.y,expected.z], "error_degrees": e})
	var f := FileAccess.open("res://official_sum.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"rows": report, "failures": fail, "max_regular": max_regular, "max_degenerate": max_degenerate}))
	print("SurfaceTool rows=", rows.size(), " regular_failures=", fail, " max_regular=", max_regular, " max_degenerate=", max_degenerate)
	quit(0 if fail == 0 else 1)

