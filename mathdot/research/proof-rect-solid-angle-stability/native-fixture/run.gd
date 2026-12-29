extends SceneTree

const CASES_PATH := "res://cases.json"
const SHADER_PATH := "res://quad.comp"
const COPY_COUNT := 64
const TRIALS := 9
const GROUP_SIZE := 64
var rd: RenderingDevice
var shader_rid: RID
var pipeline_rid: RID
var input_rid: RID
var output_rid: RID
var uniforms_rid: RID

func _initialize() -> void:
	call_deferred("_run")

func _teardown() -> void:
	if rd != null:
		for resource_rid in [uniforms_rid, pipeline_rid, shader_rid, output_rid, input_rid]:
			if resource_rid.is_valid():
				rd.free_rid(resource_rid)
		rd.free()

func _fail(reason: String) -> void:
	push_error(reason)
	_teardown()
	quit(1)

func _dispatch(count: int, mode: int) -> int:
	var push_data := PackedInt32Array([count, mode, 0, 0]).to_byte_array()
	var start := Time.get_ticks_usec()
	var compute := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(compute, pipeline_rid)
	rd.compute_list_bind_uniform_set(compute, uniforms_rid, 0)
	rd.compute_list_set_push_constant(compute, push_data, push_data.size())
	rd.compute_list_dispatch(compute, int(ceil(float(count) / GROUP_SIZE)), 1, 1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	return Time.get_ticks_usec() - start

func _run() -> void:
	var raw: Variant = JSON.parse_string(FileAccess.get_file_as_string(CASES_PATH))
	if not (raw is Array) or raw.size() != 720:
		_fail("Expected 720 pinned cases")
		return
	var rows: Array = raw
	var single := PackedFloat32Array()
	for row in rows:
		for field in ["c", "u", "v"]:
			for scalar in row[field]:
				single.append(float(scalar))
			single.append(0.0)
	var inputs := PackedFloat32Array()
	for repeat_index in range(COPY_COUNT):
		inputs.append_array(single)
	var total: int = rows.size() * COPY_COUNT
	rd = RenderingServer.create_local_rendering_device()
	if rd == null:
		_fail("No local RenderingDevice; use a Vulkan-capable runtime, not dummy renderer.")
		return
	var source := RDShaderSource.new()
	source.source_compute = FileAccess.get_file_as_string(SHADER_PATH)
	var spirv := rd.shader_compile_spirv_from_source(source)
	if spirv == null:
		_fail("SPIR-V compiler returned null")
		return
	var compile_error := spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not compile_error.is_empty():
		_fail("Compute compilation: " + compile_error)
		return
	shader_rid = rd.shader_create_from_spirv(spirv)
	if not shader_rid.is_valid():
		_fail("Shader RID invalid")
		return
	pipeline_rid = rd.compute_pipeline_create(shader_rid)
	input_rid = rd.storage_buffer_create(inputs.size() * 4, inputs.to_byte_array())
	output_rid = rd.storage_buffer_create(total * 16)
	if not pipeline_rid.is_valid() or not input_rid.is_valid() or not output_rid.is_valid():
		_fail("Pipeline or buffer RID invalid")
		return
	var input_uniform := RDUniform.new()
	input_uniform.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	input_uniform.binding = 0
	input_uniform.add_id(input_rid)
	var output_uniform := RDUniform.new()
	output_uniform.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	output_uniform.binding = 1
	output_uniform.add_id(output_rid)
	var bindings: Array[RDUniform] = [input_uniform, output_uniform]
	uniforms_rid = rd.uniform_set_create(bindings, shader_rid, 0)
	if not uniforms_rid.is_valid():
		_fail("Uniform set invalid")
		return
	_dispatch(rows.size(), 0)
	var actual := rd.buffer_get_data(output_rid).to_float32_array()
	if actual.size() < rows.size() * 4:
		_fail("Output size invalid")
		return
	var families: Dictionary = {}
	var failures: Array[String] = []
	var case_report: Array = []
	for i in range(rows.size()):
		var row: Dictionary = rows[i]
		var family: String = row["family"]
		var expected := float(row["reference"])
		var baseline := float(actual[4*i])
		var ordinary := float(actual[4*i+1])
		var chosen := float(actual[4*i+2])
		var flag := float(actual[4*i+3])
		var accepted := flag == 1.0
		if not families.has(family):
			families[family] = {"n": 0, "accepted": 0, "refused": 0, "baseline_zeros": 0, "baseline_nonfinite": 0, "ordinary_nonfinite": 0, "baseline_max_abs": 0.0, "ordinary_max_abs": 0.0, "candidate_max_abs_accepted": 0.0, "candidate_max_rel_accepted": 0.0, "max_refused_diff": 0.0}
		var rec: Dictionary = families[family]
		rec["n"] += 1
		if is_finite(baseline):
			rec["baseline_max_abs"] = maxf(float(rec["baseline_max_abs"]), absf(baseline - expected))
			if baseline == 0.0:
				rec["baseline_zeros"] += 1
		else:
			rec["baseline_nonfinite"] += 1
		if is_finite(ordinary):
			rec["ordinary_max_abs"] = maxf(float(rec["ordinary_max_abs"]), absf(ordinary - expected))
		else:
			rec["ordinary_nonfinite"] += 1
		if flag != 0.0 and flag != 1.0:
			failures.append("Invalid candidate flag at %d" % i)
		if accepted:
			rec["accepted"] += 1
			if not is_finite(chosen):
				failures.append("Nonfinite accepted angle at %d" % i)
			else:
				var abs_err := absf(chosen - expected)
				var rel_err := abs_err / expected
				rec["candidate_max_abs_accepted"] = maxf(float(rec["candidate_max_abs_accepted"]), abs_err)
				rec["candidate_max_rel_accepted"] = maxf(float(rec["candidate_max_rel_accepted"]), rel_err)
				if rel_err > 0.0002:
					failures.append("Accepted relative error %.9g at %d" % [rel_err, i])
		else:
			rec["refused"] += 1
			if is_finite(baseline) and is_finite(chosen):
				rec["max_refused_diff"] = maxf(float(rec["max_refused_diff"]), absf(chosen - baseline))
				if chosen != baseline:
					failures.append("Refused result differs from baseline at %d" % i)
			elif is_finite(baseline) != is_finite(chosen):
				failures.append("Refused finite status differs from baseline at %d" % i)
		families[family] = rec
		case_report.append({"index": i, "family": family, "reference": expected, "baseline": baseline if is_finite(baseline) else null, "ordinary": ordinary if is_finite(ordinary) else null, "candidate": chosen if is_finite(chosen) else null, "accepted": accepted})
	for family in ["far", "tiny", "elongated"]:
		if int(families[family]["accepted"]) < 117:
			failures.append("Coverage below 117/120 for " + family)
	if int(families["moderate"]["accepted"]) < 108:
		failures.append("Coverage below 108/120 for moderate")
	# Validate separately compiled logical modes before timing.
	_dispatch(rows.size(), 1)
	var isolated_base := rd.buffer_get_data(output_rid).to_float32_array()
	_dispatch(rows.size(), 2)
	var isolated_chosen := rd.buffer_get_data(output_rid).to_float32_array()
	for i in range(rows.size()):
		var isolated_flag: float = isolated_chosen[4*i+1]
		if isolated_flag != actual[4*i+3]:
			failures.append("Isolated candidate guard differs at %d" % i)
		var single_base: float = isolated_base[4*i]
		var single_chosen: float = isolated_chosen[4*i]
		if is_finite(single_base) != is_finite(actual[4*i]) or (is_finite(single_base) and absf(single_base-actual[4*i]) > 0.000002):
			failures.append("Isolated baseline mismatch at %d" % i)
		if isolated_flag == 1.0:
			var expected: float = float(rows[i]["reference"])
			if not is_finite(single_chosen) or absf(single_chosen-expected)/expected > 0.0002:
				failures.append("Isolated accepted error at %d" % i)
		elif is_finite(single_base) != is_finite(single_chosen) or (is_finite(single_base) and absf(single_base-single_chosen) > 0.000002):
			failures.append("Isolated fallback mismatch at %d" % i)
	# Separate modes; same buffer and count, only one calculation per invocation.
	# Wall-clock submit+sync includes CPU/driver overhead, not pure shader time.
	var timings: Dictionary = {"baseline": [], "candidate": [], "control": []}
	for mode in [1, 2, 3]:
		_dispatch(total, mode)
	for trial in range(TRIALS):
		var order: Array = [1, 2, 3] if trial % 2 == 0 else [3, 2, 1]
		for mode in order:
			var label: String = ["unused", "baseline", "candidate", "control"][mode]
			timings[label].append(_dispatch(total, mode))
	# Re-run isolated validation to detect accidental timing-buffer corruption.
	_dispatch(rows.size(), 0)
	var repeat_actual := rd.buffer_get_data(output_rid).to_float32_array()
	for i in range(rows.size() * 4):
		var first_value: float = actual[i]
		var second_value: float = repeat_actual[i]
		if is_finite(first_value) != is_finite(second_value) or (is_finite(first_value) and first_value != second_value):
			failures.append("Repeat output changed at float %d" % i)
			break
	var report: Dictionary = {"status": "PASS" if failures.is_empty() else "FAIL", "families": families, "cases": case_report, "timing_submit_sync_us": timings, "timing_invocations": total, "device": rd.get_device_name(), "failures": failures}
	var report_path := "user://quad-solid-angle-report.json"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--report="):
			report_path = arg.substr(9)
	var report_file := FileAccess.open(report_path, FileAccess.WRITE)
	if report_file == null:
		_fail("Unable to save report: " + report_path)
		return
	report_file.store_string(JSON.stringify(report, "\t"))
	report_file.close()
	print("QUAD_SOLID_ANGLE_STATUS ", report["status"], " families=", JSON.stringify(families), " report=", report_path)
	_teardown()
	quit(0 if failures.is_empty() else 1)
