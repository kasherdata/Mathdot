extends SceneTree

var failures: Array[String] = []
var rd: RenderingDevice

func check(ok: bool, label: String) -> void:
	if not ok:
		failures.append(label)

func uniform(binding: int, rid: RID) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding = binding
	u.add_id(rid)
	return u

func run_shader(path: String, fixture: Dictionary, use8: bool, keep_volume: bool, has_skeleton: bool) -> PackedByteArray:
	var source := RDShaderSource.new()
	source.source_compute = FileAccess.get_file_as_string(path)
	var spirv := rd.shader_compile_spirv_from_source(source)
	if spirv == null or not spirv.compile_error_compute.is_empty():
		printerr("Shader compilation failed: ", path, " ", spirv.compile_error_compute if spirv != null else "null")
		return PackedByteArray()
	var shader := rd.shader_create_from_spirv(spirv)
	var pipe := rd.compute_pipeline_create(shader)
	var n := int(fixture.count)
	var vertex_data: PackedByteArray = String(fixture.vertices).hex_decode()
	var bone_data: PackedByteArray = String(fixture.bones).hex_decode()
	var skin_data: PackedByteArray = String(fixture.skin8 if use8 else fixture.skin4).hex_decode()
	var dummy := PackedByteArray()
	dummy.resize(16)
	var dst := rd.storage_buffer_create(vertex_data.size())
	var blend_weights := rd.storage_buffer_create(dummy.size(), dummy)
	var src := rd.storage_buffer_create(vertex_data.size(), vertex_data)
	var skin := rd.storage_buffer_create(skin_data.size(), skin_data)
	var blend_shapes := rd.storage_buffer_create(dummy.size(), dummy)
	var bones := rd.storage_buffer_create(bone_data.size(), bone_data)
	var set0 := rd.uniform_set_create([uniform(1, dst), uniform(2, blend_weights)], shader, 0)
	var set1 := rd.uniform_set_create([uniform(0, src), uniform(1, skin), uniform(2, blend_shapes)], shader, 1)
	var set2 := rd.uniform_set_create([uniform(0, bones)], shader, 2)
	var pc := PackedByteArray()
	pc.resize(96)
	var values := [1, 1, int(has_skeleton), 0, n, 3, 8 if use8 else 4, 4 if use8 else 2, 0, 0, 2, int(keep_volume)]
	for i in values.size():
		pc.encode_u32(4 * i, values[i])
	# Last 48 bytes are unused 2D transform pairs, zero-initialized.
	var cl := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl, pipe)
	rd.compute_list_bind_uniform_set(cl, set0, 0)
	rd.compute_list_bind_uniform_set(cl, set1, 1)
	rd.compute_list_bind_uniform_set(cl, set2, 2)
	rd.compute_list_set_push_constant(cl, pc, 96)
	rd.compute_list_dispatch(cl, (n + 63) >> 6, 1, 1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var result := rd.buffer_get_data(dst)
	for rid in [set0, set1, set2, pipe, shader, dst, blend_weights, src, skin, blend_shapes, bones]:
		rd.free_rid(rid)
	return result

func tangent_sign(code: int) -> int:
	return 1 if ((code >> 16) & 65535) >= 32768 else -1

func tangent_dir(code: int) -> Vector3:
	var x := float(code & 65535) / 65535.0 * 2.0 - 1.0
	var y := absf(float((code >> 16) & 65535) / 65535.0 * 2.0 - 1.0) * 2.0 - 1.0
	var z := 1.0 - absf(x) - absf(y)
	var q := maxf(-z, 0.0)
	return Vector3(x - q * signf(x), y - q * signf(y), z).normalized()

func angle_deg(a: Vector3, b: Vector3) -> float:
	return rad_to_deg(atan2(a.cross(b).length(), a.dot(b)))

func compare(fixture: Dictionary, original: PackedByteArray, candidate: PackedByteArray, use8: bool) -> Dictionary:
	var n := int(fixture.count)
	var result := {"eight": use8, "cases": n, "eligible": 0, "baseline_wrong_sign": 0, "candidate_wrong_sign": 0, "refused_parity": 0, "proper_noop": 0, "max_tangent_direction_change_deg": 0.0}
	check(original.size() == n * 20 and candidate.size() == n * 20, "bad output byte count")
	if original.size() != n * 20 or candidate.size() != n * 20:
		return result
	for i in n:
		var row: Dictionary = fixture.rows[i]
		for j in 3:
			check(original.decode_u32(i * 12 + j * 4) == candidate.decode_u32(i * 12 + j * 4), "position changed " + str(i))
		var off := n * 12 + i * 8
		check(original.decode_u32(off) == candidate.decode_u32(off), "normal bits changed " + str(i))
		var o := original.decode_u32(off + 4)
		var c := candidate.decode_u32(off + 4)
		if not bool(row.eligible):
			check(o == c, "refusal changed tangent " + str(i))
			result.refused_parity += int(o == c)
			continue
		result.eligible += 1
		var wanted := int(row.expectedSign)
		result.baseline_wrong_sign += int(tangent_sign(o) != wanted)
		result.candidate_wrong_sign += int(tangent_sign(c) != wanted)
		check(tangent_sign(c) == wanted, "wrong repaired tangent sign " + str(i) + " " + String(row.label))
		var direction_change := angle_deg(tangent_dir(o), tangent_dir(c))
		result.max_tangent_direction_change_deg = maxf(float(result.max_tangent_direction_change_deg), direction_change)
		check(direction_change <= 0.05, "unexpected tangent direction change " + str(i))
		var y := (o >> 16) & 65535
		if not bool(row.flip) and absf(float(y) - 32767.5) > 2.0:
			check(o == c, "proper-det non-seam tangent changed " + str(i))
			result.proper_noop += int(o == c)
	return result

func _initialize() -> void:
	var fixture: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://inputs.json"))
	if not fixture is Dictionary:
		printerr("Missing fixture")
		quit(2)
		return
	rd = RenderingServer.create_local_rendering_device()
	if rd == null:
		printerr("No local RenderingDevice. Run on a supported GPU renderer, not the dummy headless renderer.")
		quit(2)
		return
	var report: Array = []
	for use8 in [false, true]:
		var original := run_shader("res://baseline.comp", fixture, use8, false, true)
		var candidate := run_shader("res://candidate.comp", fixture, use8, false, true)
		report.append(compare(fixture, original, candidate, use8))
		var keep_orig := run_shader("res://baseline.comp", fixture, use8, true, true)
		var keep_candidate := run_shader("res://candidate.comp", fixture, use8, true, true)
		check(keep_orig.size() == int(fixture.count) * 20 and keep_orig == keep_candidate, "keep_volume exclusion parity")
	var no_orig := run_shader("res://baseline.comp", fixture, false, false, false)
	var no_candidate := run_shader("res://candidate.comp", fixture, false, false, false)
	check(no_orig.size() == int(fixture.count) * 20 and no_orig == no_candidate, "no-skeleton exclusion parity")
	print("MATHDOT_RD_SKIN_FRAME ", JSON.stringify({"report": report, "failures": failures}))
	rd.free()
	quit(0 if failures.is_empty() else 1)
