extends SceneTree
# Actual imported ArrayMesh arrays, not simulated importer arithmetic.
const TOL := 0.001
const EXPECTED := Vector3(0.5773502691896258, 0.5773502691896258, -0.5773502691896258)
const NEAR_DIRECTIONS := [Vector3(1, 1, -1), Vector3(-1, -1, 1), Vector3(1, 1.0000001, -1), Vector3(1, 0.9999999, -1), Vector3(-1, -0.9999999, 1), Vector3(1, 1.00001, -1), Vector3(1, 0.99999, -1), Vector3(1, 1.001, -1), Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1), Vector3(0.3, 0.4, 0.5)]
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
func read_one(name: String, expected: Vector3, uncompressed: bool, extended: bool = false) -> void:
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
	var count := 3 * (NEAR_DIRECTIONS.size() if extended else 1)
	if not need(vertices.size() == count and normals.size() == count and tangents.size() == count*4, name + " expected vertices/normals and tangent scalars"):
		return
	need(arr[Mesh.ARRAY_TEX_UV] == null or (arr[Mesh.ARRAY_TEX_UV] is PackedVector2Array and arr[Mesh.ARRAY_TEX_UV].is_empty()), name + " no UVs")
	var valid := true
	var details: Array[Dictionary] = []
	var groups: Array[int] = []
	groups.resize(NEAR_DIRECTIONS.size() if extended else 1)
	groups.fill(0)
	for i in range(count):
		var group := floori((vertices[i].x + 0.5) / 4.0) if extended else 0
		if not need(group >= 0 and group < groups.size(), name + " vertex group index"):
			return
		groups[group] += 1
		var authored: Vector3 = NEAR_DIRECTIONS[group].normalized() if extended else expected
		var n := normals[i]
		var t := Vector3(tangents[4*i], tangents[4*i+1], tangents[4*i+2])
		var w: float = tangents[4*i+3]
		var length_n := n.length()
		var length_t := t.length()
		var perpendicular := n.dot(t)
		var deviation := n.distance_to(authored)
		# Independent authored unit normal, tangent norm, dot product and handedness.
		var ok := n.is_finite() and t.is_finite() and is_finite(w) and absf(length_n-1) <= TOL and absf(length_t-1) <= TOL and absf(perpendicular) <= TOL and deviation <= TOL and absf(absf(w)-1) <= TOL
		valid = valid and ok
		details.append({"group": group, "position": as_list(vertices[i]), "authored": as_list(authored), "normal": as_list(n), "tangent": as_list(t), "w": w, "normal_length": length_n, "tangent_length": length_t, "normal_tangent_dot": perpendicular, "authored_normal_deviation": deviation, "frame_valid": ok})
	rows.append({"case": name, "format": fmt, "compressed": compressed, "final_frame_valid": valid, "vertices": details})
	for group in groups:
		need(group == 3, name + " exactly three vertices per authored normal")
	need(valid, name + " every actual packed frame valid")
func _run() -> void:
	read_one("ordinary", Vector3(0, 0, 1), true)
	read_one("near_parallel", EXPECTED, true)
	read_one("near_parallel_compressed", EXPECTED, false)
	read_one("near_directions", Vector3.ZERO, true, true)
	read_one("near_directions_compressed", Vector3.ZERO, false, true)
	# Native source-formula diagnostic amplifies no claim about actual packed mesh.
	var source_tangent := Vector3(EXPECTED.z, -EXPECTED.x, EXPECTED.y).cross(EXPECTED.normalized()).normalized()
	need(source_tangent.length() <= TOL, "source formula reproduces collinear defect")
	need(rows.size() == 5, "all five observations recorded")
	var output := {"capture_ok": errors.is_empty(), "errors": errors, "tolerance": TOL, "raw_source_formula_tangent": as_list(source_tangent), "raw_source_formula_norm": source_tangent.length(), "rows": rows}
	print("NATIVE_OBJ_TANGENT_QA=" + JSON.stringify(output))
	quit(0 if errors.is_empty() else 1)
