extends SceneTree

var failures: Array[String] = []
func check(ok: bool, label: String) -> void:
	if not ok:
		failures.append(label)

func find_mesh(node: Node) -> MeshInstance3D:
	if node is MeshInstance3D:
		return node
	for child in node.get_children():
		var found := find_mesh(child)
		if found != null:
			return found
	return null

func get_codes(row: Dictionary, opt: bool) -> Dictionary:
	var document := GLTFDocument.new()
	check(not document.mathdot_exact_skin_weight_packing, "option must default false")
	if opt:
		document.mathdot_exact_skin_weight_packing = true
	check(document.mathdot_exact_skin_weight_packing == opt, "property roundtrip")
	var state := GLTFState.new()
	var bytes := JSON.stringify(row.document).to_utf8_buffer()
	var err := document.append_from_buffer(bytes, "", state)
	if err != OK:
		return {"ok": false, "error": err}
	var root := document.generate_scene(state)
	if root == null:
		return {"ok": false, "error": "no scene"}
	var mi := find_mesh(root)
	if mi == null or mi.mesh == null or mi.mesh.get_surface_count() != 1:
		root.free()
		return {"ok": false, "error": "missing mesh"}
	var mesh := mi.mesh as ArrayMesh
	if mesh == null:
		root.free()
		return {"ok": false, "error": "not ArrayMesh"}
	var arrays := mesh.surface_get_arrays(0)
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var count := int(row.count)
	var out: Array = []
	for w in weights:
		out.append(roundi(float(w) * 65535.0))
	var use8 := (mesh.surface_get_format(0) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS) != 0
	root.free()
	return {"ok": true, "count": count, "use8": use8, "codes": out}

func _initialize() -> void:
	var rows: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	if not rows is Array:
		printerr("Missing fixture")
		quit(1)
		return
	var results: Array = []
	for row in rows:
		var baseline := get_codes(row, false)
		var opted := get_codes(row, true)
		var label := String(row.name)
		results.append({"name": label, "default": baseline, "opted": opted})
		if bool(row.eligible):
			check(baseline.ok and opted.ok, label + " eligible fixture failed import")
			if baseline.ok and opted.ok:
				check(baseline.use8 == (int(row.count) == 8) and opted.use8 == baseline.use8, label + " influence count")
				check(baseline.codes.size() == 3 * int(row.count) and opted.codes.size() == baseline.codes.size(), label + " vertex count")
				for i in baseline.codes.size():
					check(baseline.codes[i] == int(row.expectedDefault[i % int(row.count)]), label + " default packed code")
				for i in opted.codes.size():
					check(opted.codes[i] == int(row.expectedOpt[i % int(row.count)]), label + " exact packed code")
		else:
			check(baseline == opted, label + " malformed/unsupported source must retain default result")
	print("MATHDOT_GLTF_SKIN_PACKING_RESULTS ", JSON.stringify(results))
	print("MATHDOT_GLTF_SKIN_PACKING_SUMMARY ", JSON.stringify({"cases": rows.size(), "failures": failures}))
	quit(0 if failures.is_empty() else 1)
