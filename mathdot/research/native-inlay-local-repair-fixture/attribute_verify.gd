extends SceneTree
func _initialize() -> void:
	var rows: Array = []
	var failures: Array[String] = []
	for m in 2:
		for mode in ["fine", "raw", "repair", "uniform", "macro"]:
			var f := FileAccess.open("res://generated/%d-%s.meshbin" % [m, mode], FileAccess.READ)
			f.seek(8)
			var vc := f.get_32()
			f.get_32()
			f.get_32()
			var p := PackedVector3Array()
			var n := PackedVector3Array()
			var uv := PackedVector2Array()
			var tang := PackedFloat32Array()
			p.resize(vc)
			n.resize(vc)
			uv.resize(vc)
			tang.resize(vc * 4)
			for i in vc:
				p[i] = Vector3(f.get_float(), f.get_float(), f.get_float())
				n[i] = Vector3(f.get_float(), f.get_float(), f.get_float())
				uv[i] = Vector2(f.get_float(), f.get_float())
				for j in 4:
					tang[i*4+j] = f.get_float()
			for compressed in [false, true]:
				var suffix := "-compressed" if compressed else ""
				var mesh := ResourceLoader.load("res://native/%d-%s%s.res" % [m, mode, suffix], "ArrayMesh", ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
				var a := mesh.surface_get_arrays(0)
				var nn: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
				var tt: PackedFloat32Array = a[Mesh.ARRAY_TANGENT]
				var vv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
				var max_angle := 0.0
				var max_dot := 0.0
				var max_len_error := 0.0
				var sign_errors := 0
				var bad := 0
				for i in vc:
					var a0 := Vector3(tang[4*i], tang[4*i+1], tang[4*i+2])
					var b0 := Vector3(tt[4*i], tt[4*i+1], tt[4*i+2])
					if not b0.is_finite() or not nn[i].is_finite():
						bad += 1
					max_angle = maxf(max_angle, rad_to_deg(acos(clampf(a0.normalized().dot(b0.normalized()), -1.0, 1.0))))
					max_dot = maxf(max_dot, absf(nn[i].normalized().dot(b0.normalized())))
					max_len_error = maxf(max_len_error, absf(b0.length()-1.0))
					if signf(tang[i*4+3]) != signf(tt[i*4+3]):
						sign_errors += 1
				if sign_errors != 0 or bad != 0 or (not compressed and vv != uv):
					failures.append("%d %s %s" % [m, mode, compressed])
				rows.append({"motif":m, "mode":mode, "compressed":compressed, "max_tangent_deg":max_angle, "max_normal_tangent_abs_dot":max_dot, "max_tangent_length_error":max_len_error, "tangent_sign_errors":sign_errors, "nonfinite":bad, "uv_exact":vv == uv})
				print(rows.back())
	var out := FileAccess.open("res://native/attribute-results.json", FileAccess.WRITE)
	out.store_string(JSON.stringify({"rows":rows, "failures":failures}, "\t"))
	print("ATTRIBUTE_VERIFY rows=", rows.size(), " failures=", failures.size())
	quit(0 if failures.is_empty() else 1)
