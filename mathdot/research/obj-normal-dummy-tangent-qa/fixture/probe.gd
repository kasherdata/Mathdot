extends SceneTree
# Actual imported ArrayMesh arrays, not simulated importer arithmetic.
const TOL := 0.001
const EXPECTED := Vector3(0.5773502691896258, 0.5773502691896258, -0.5773502691896258)
var errors: Array[String] = []
var rows: Array[Dictionary] = []
func _initialize() -> void:
	call_deferred("_run")
func need(ok: bool, description: String) -> bool:
	if not ok:
		errors.append(description)
		push_error("OBJ_FIXTURE_INTEGRITY " + description)
	return ok
func as_list(v: Vector3) -> Array:
	return [v.x, v.y, v.z]
func read_one(name: String, expected: Vector3, uncompressed: bool) -> void:
	var path := "res://" + name + ".obj"
	var config := ConfigFile.new()
	if not need(config.load(path + ".import") == OK, name + " import metadata"):
		return
	var artifact: String = config.get_value("remap", "path", "")
	if not need(config.get_value("remap", "importer", "") == "wavefront_obj" and not artifact.is_empty() and FileAccess.file_exists(artifact), name + " wavefront import remap"):
		return
	need(config.get_value("params", "generate_tangents", false) == true, name + " explicit tangent option")
	need(config.get_value("params", "force_disable_mesh_compression", not uncompressed) == uncompressed, name + " explicit compression option")
	var mesh := ResourceLoader.load(path, "Mesh", ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
	if not need(mesh != null, name + " actual mesh loaded"):
		return
	if not need(mesh.get_surface_count() == 1, name + " one surface"):
		return
	var fmt: int = mesh.surface_get_format(0)
	var compressed := (fmt & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES) != 0
	need(compressed == (not uncompressed), name + " actual surface compression flag")
	var arr := mesh.surface_get_arrays(0)
	if not need(arr.size() == Mesh.ARRAY_MAX, name + " arrays"):
		return
	if not need(arr[Mesh.ARRAY_VERTEX] is PackedVector3Array and arr[Mesh.ARRAY_NORMAL] is PackedVector3Array and arr[Mesh.ARRAY_TANGENT] is PackedFloat32Array, name + " array types"):
		return
	var vertices: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var tangents: PackedFloat32Array = arr[Mesh.ARRAY_TANGENT]
	if not need(vertices.size() == 3 and normals.size() == 3 and tangents.size() == 12, name + " three vertices/normals and twelve tangent scalars"):
		return
	need(arr[Mesh.ARRAY_TEX_UV] == null or (arr[Mesh.ARRAY_TEX_UV] is PackedVector2Array and arr[Mesh.ARRAY_TEX_UV].is_empty()), name + " no UVs")
	var valid := true
	var details: Array[Dictionary] = []
	for i in range(3):
		var n := normals[i]
		var t := Vector3(tangents[4*i], tangents[4*i+1], tangents[4*i+2])
		var w: float = tangents[4*i+3]
		var length_n := n.length()
		var length_t := t.length()
		var perpendicular := n.dot(t)
		var deviation := n.distance_to(expected)
		# Independent authored unit normal, tangent norm, dot product and handedness.
		var ok := n.is_finite() and t.is_finite() and is_finite(w) and absf(length_n-1) <= TOL and absf(length_t-1) <= TOL and absf(perpendicular) <= TOL and deviation <= TOL and absf(absf(w)-1) <= TOL
		valid = valid and ok
		details.append({"position": as_list(vertices[i]), "normal": as_list(n), "tangent": as_list(t), "w": w, "normal_length": length_n, "tangent_length": length_t, "normal_tangent_dot": perpendicular, "authored_normal_deviation": deviation, "frame_valid": ok})
	rows.append({"case": name, "format": fmt, "compressed": compressed, "final_frame_valid": valid, "vertices": details})
	if name == "ordinary":
		need(valid, "ordinary positive-control frame")
func _run() -> void:
	read_one("ordinary", Vector3(0, 0, 1), true)
	read_one("near_parallel", EXPECTED, true)
	read_one("near_parallel_compressed", EXPECTED, false)
	# Native source-formula diagnostic amplifies no claim about actual packed mesh.
	var source_tangent := Vector3(EXPECTED.z, -EXPECTED.x, EXPECTED.y).cross(EXPECTED.normalized()).normalized()
	need(source_tangent.length() <= TOL, "source formula reproduces collinear defect")
	need(rows.size() == 3, "all three observations recorded")
	var output := {"capture_ok": errors.is_empty(), "errors": errors, "tolerance": TOL, "raw_source_formula_tangent": as_list(source_tangent), "raw_source_formula_norm": source_tangent.length(), "rows": rows}
	print("NATIVE_OBJ_TANGENT_QA=" + JSON.stringify(output))
	quit(0 if errors.is_empty() else 1)
