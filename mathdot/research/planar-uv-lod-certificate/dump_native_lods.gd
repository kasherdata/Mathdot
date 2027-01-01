extends SceneTree

const N: int = 32

func get_uv(family: String, x: float, y: float) -> Vector2:
	var uv := Vector2(x, y)
	match family:
		"localized":
			var f := 0.025 * exp(-((x - 0.28) * (x - 0.28) + (y - 0.65) * (y - 0.65)) / (2.0 * 0.075 * 0.075))
			uv += Vector2(0.8, 0.6) * f
		"high_freq":
			var f := 0.012 * sin(TAU * (5.0 * x + 4.0 * y) + 0.3) * cos(TAU * 3.0 * y + 0.3)
			uv += Vector2(0.8, 0.6) * f
	return uv

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		printerr("Supply path to JSON dump after --")
		quit(2)
		return
	var result: Array = []
	for family in ["affine", "localized", "high_freq"]:
		var vertices := PackedVector3Array()
		var normals := PackedVector3Array()
		var uvs := PackedVector2Array()
		var indices := PackedInt32Array()
		var json_positions: Array = []
		var json_uvs: Array = []
		for y in range(N + 1):
			for x in range(N + 1):
				var point := Vector3(x, y, 0)
				vertices.append(point)
				normals.append(Vector3(0, 0, 1))
				var uv := get_uv(family, float(x) / N, float(y) / N)
				uvs.append(uv)
				json_positions.append([vertices[-1].x, vertices[-1].y, vertices[-1].z])
				json_uvs.append([uvs[-1].x, uvs[-1].y])
		for y in range(N):
			for x in range(N):
				var a := y * (N + 1) + x
				var b := a + 1
				var c := b + N + 1
				var d := a + N + 1
				for i in [a, b, c, a, c, d]:
					indices.append(i)
		var arrays: Array = []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = vertices
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_INDEX] = indices
		var mesh := ImporterMesh.new()
		mesh.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.generate_lods(60.0, 0.0, [])
		var lods: Array = []
		for i in range(mesh.get_surface_lod_count(0)):
			lods.append({"size": mesh.get_surface_lod_size(0, i), "indices": Array(mesh.get_surface_lod_indices(0, i))})
		result.append({"family": family, "positions": json_positions, "uvs": json_uvs, "base_indices": Array(indices), "lods": lods})
	var file := FileAccess.open(args[0], FileAccess.WRITE)
	if file == null:
		printerr("Could not write dump")
		quit(2)
		return
	file.store_string(JSON.stringify(result))
	file.close()
	print("Wrote native LOD fixture: ", args[0])
	quit()
