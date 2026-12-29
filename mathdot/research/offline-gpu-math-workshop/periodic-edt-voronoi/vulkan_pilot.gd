extends SceneTree

# Self-contained Godot 4.8 offline Vulkan compute probe for 32-bit periodic EDT.
# Loads edt_pass1_32bit.comp and edt_pass2_32bit.comp on a local RenderingDevice,
# compares GPU readback buffers bit-for-bit against the 64-bit CPU reference,
# reports SKIPPED_NO_VULKAN_DEVICE cleanly on headless CPU-only runners, and
# refuses to claim physical GPU timings on software Vulkan rasterizers.

const EMPTY: int = -1
const NEG_INF64: int = -4611686018427387904
const MAX_PIXELS: int = 4194304
const VULKAN_1_1_MIN_MAX_SSBO_RANGE: int = 134217728

var rd: RenderingDevice = null
var owned_rids: Array[RID] = []


func _initialize() -> void:
	call_deferred("run")


func cleanup() -> void:
	if rd != null:
		for i in range(owned_rids.size() - 1, -1, -1):
			if owned_rids[i].is_valid():
				rd.free_rid(owned_rids[i])
		rd.free()
		rd = null
	owned_rids.clear()


func fail(msg: String) -> void:
	cleanup()
	printerr("PERIODIC_EDT_VULKAN_FAIL: ", msg)
	quit(1)


func elapsed_ms(start_usec: int) -> float:
	return float(Time.get_ticks_usec() - start_usec) / 1000.0


func ceil_div64(num: int, denom: int) -> int:
	@warning_ignore("integer_division")
	var q: int = num / denom
	var rem: int = num - q * denom
	return q + (1 if rem > 0 else 0)


func cpu_reference_features(
	mask: PackedInt32Array,
	w: int,
	h: int,
	wrap_x: bool,
	wrap_y: bool,
	wx: int,
	wy: int
) -> PackedInt32Array:
	# Returns packed 4 * W * H int32 tuple array: [site_id, dx, dy, dist_sq, ...].
	# Uses GDScript 64-bit signed int arithmetic throughout.
	var total: int = w * h
	var p1_cost: Array[int] = []
	var p1_site: Array[int] = []
	var p1_dx: Array[int] = []
	p1_cost.resize(total)
	p1_site.resize(total)
	p1_dx.resize(total)

	var copies_x: int = 3 if wrap_x else 1
	var qbase_x: int = w if wrap_x else 0
	var any_site: bool = false

	for y in range(h):
		var row_off: int = y * w
		var st_pos: Array[int] = []
		var st_start: Array[int] = []
		var st_id: Array[int] = []
		for copy_i in range(copies_x):
			for sx in range(w):
				if mask[row_off + sx] == 0:
					continue
				var q: int = copy_i * w + sx
				var sid: int = row_off + sx
				var start: int = NEG_INF64
				while not st_pos.is_empty():
					var last: int = st_pos.size() - 1
					var prev_p: int = st_pos[last]
					var prev_id: int = st_id[last]
					var num: int = wx * (q * q - prev_p * prev_p)
					var denom: int = 2 * wx * (q - prev_p)
					@warning_ignore("integer_division")
					var qd: int = num / denom
					var rem: int = num - qd * denom
					start = qd + (1 if rem > 0 else 0) + (1 if (rem == 0 and sid > prev_id) else 0)
					if start > st_start[last]:
						break
					st_pos.pop_back()
					st_start.pop_back()
					st_id.pop_back()
				if st_pos.is_empty():
					start = NEG_INF64
				st_pos.append(q)
				st_start.append(start)
				st_id.append(sid)

		if st_pos.is_empty():
			for x in range(w):
				p1_cost[row_off + x] = EMPTY
				p1_site[row_off + x] = EMPTY
				p1_dx[row_off + x] = 0
			continue

		any_site = true
		var active: int = 0
		var cnt: int = st_pos.size()
		for x in range(w):
			var qx: int = qbase_x + x
			while active + 1 < cnt and st_start[active + 1] <= qx:
				active += 1
			var dx: int = qx - st_pos[active]
			p1_cost[row_off + x] = wx * dx * dx
			p1_site[row_off + x] = st_id[active]
			p1_dx[row_off + x] = dx

	var out := PackedInt32Array()
	out.resize(total * 4)
	if not any_site:
		for i in range(total):
			out[4 * i + 0] = EMPTY
			out[4 * i + 1] = 0
			out[4 * i + 2] = 0
			out[4 * i + 3] = EMPTY
		return out

	var copies_y: int = 3 if wrap_y else 1
	var qbase_y: int = h if wrap_y else 0
	for x in range(w):
		var st_pos: Array[int] = []
		var st_cost: Array[int] = []
		var st_start: Array[int] = []
		var st_id: Array[int] = []
		for copy_i in range(copies_y):
			for sy in range(h):
				var idx_in: int = sy * w + x
				var c_in: int = p1_cost[idx_in]
				if c_in == EMPTY:
					continue
				var sid: int = p1_site[idx_in]
				var q: int = copy_i * h + sy
				var start: int = NEG_INF64
				while not st_pos.is_empty():
					var last: int = st_pos.size() - 1
					var prev_p: int = st_pos[last]
					var prev_c: int = st_cost[last]
					var prev_id: int = st_id[last]
					var num: int = (c_in - prev_c) + wy * (q * q - prev_p * prev_p)
					var denom: int = 2 * wy * (q - prev_p)
					@warning_ignore("integer_division")
					var qd: int = num / denom
					var rem: int = num - qd * denom
					start = qd + (1 if rem > 0 else 0) + (1 if (rem == 0 and sid > prev_id) else 0)
					if start > st_start[last]:
						break
					st_pos.pop_back()
					st_cost.pop_back()
					st_start.pop_back()
					st_id.pop_back()
				if st_pos.is_empty():
					start = NEG_INF64
				st_pos.append(q)
				st_cost.append(c_in)
				st_start.append(start)
				st_id.append(sid)

		var active: int = 0
		var cnt: int = st_pos.size()
		for y in range(h):
			var qy: int = qbase_y + y
			while active + 1 < cnt and st_start[active + 1] <= qy:
				active += 1
			var win_sid: int = st_id[active]
			@warning_ignore("integer_division")
			var win_sy: int = win_sid / w
			var win_dx: int = p1_dx[win_sy * w + x]
			var dy: int = qy - st_pos[active]
			var d2: int = st_cost[active] + wy * dy * dy
			var out_base: int = 4 * (y * w + x)
			out[out_base + 0] = win_sid
			out[out_base + 1] = win_dx
			out[out_base + 2] = dy
			out[out_base + 3] = d2

	return out


func build_test_cases() -> Array[Dictionary]:
	var cases: Array[Dictionary] = []

	# 1. Empty mask sentinel check.
	var empty_mask := PackedInt32Array()
	empty_mask.resize(8 * 6)
	empty_mask.fill(0)
	cases.append({
		"name": "empty_8x6_periodic",
		"w": 8, "h": 6, "wrap_x": true, "wrap_y": true, "wx": 1, "wy": 1,
		"mask": empty_mask
	})

	# 2. Periodic 8x1 seam-inversion tie ({1, 7} equidistant from x=0 and x=4).
	var seam_mask := PackedInt32Array([0, 1, 0, 0, 0, 0, 0, 1])
	cases.append({
		"name": "seam_tie_8x1",
		"w": 8, "h": 1, "wrap_x": true, "wrap_y": false, "wx": 1, "wy": 1,
		"mask": seam_mask
	})

	# 3. Even-period 8x8 antipodal self-tie at weights (2, 3).
	var anti_mask := PackedInt32Array()
	anti_mask.resize(64)
	anti_mask.fill(0)
	anti_mask[0] = 1
	cases.append({
		"name": "antipodal_8x8_w2_3",
		"w": 8, "h": 8, "wrap_x": true, "wrap_y": true, "wx": 2, "wy": 3,
		"mask": anti_mask
	})

	# 4. 16-site r^2 = 65 co-circular seam tie on 20x20 torus.
	var circ_mask := PackedInt32Array()
	circ_mask.resize(20 * 20)
	circ_mask.fill(0)
	var offsets := [
		Vector2i(1, 8), Vector2i(-1, 8), Vector2i(1, -8), Vector2i(-1, -8),
		Vector2i(8, 1), Vector2i(-8, 1), Vector2i(8, -1), Vector2i(-8, -1),
		Vector2i(4, 7), Vector2i(-4, 7), Vector2i(4, -7), Vector2i(-4, -7),
		Vector2i(7, 4), Vector2i(-7, 4), Vector2i(7, -4), Vector2i(-7, -4)
	]
	for d in offsets:
		var sx: int = posmod(2 + d.x, 20)
		var sy: int = posmod(3 + d.y, 20)
		circ_mask[sy * 20 + sx] = 1
	cases.append({
		"name": "cocircular_20x20_r2_65",
		"w": 20, "h": 20, "wrap_x": true, "wrap_y": true, "wx": 1, "wy": 1,
		"mask": circ_mask
	})

	# 5. 64x64 periodic diagonal slit barrier + recessed donor seed.
	var slit_mask := PackedInt32Array()
	slit_mask.resize(64 * 64)
	slit_mask.fill(0)
	for t in range(64):
		var dist_slit: int = mini(posmod(t - 29, 64), posmod(29 - t, 64))
		if dist_slit > 1:
			var bx: int = posmod(11 + t, 64)
			var by: int = posmod(7 + t, 64)
			slit_mask[by * 64 + bx] = 1
	slit_mask[posmod(7 + 29 - 2, 64) * 64 + posmod(11 + 29 + 2, 64)] = 1
	cases.append({
		"name": "slit_barrier_64x64",
		"w": 64, "h": 64, "wrap_x": true, "wrap_y": true, "wx": 1, "wy": 1,
		"mask": slit_mask
	})

	# 6. 128x128 seeded periodic mask at maximum 32-bit isotropic weight 3.
	var rng := RandomNumberGenerator.new()
	rng.seed = 0x20261229
	var cluster_mask := PackedInt32Array()
	cluster_mask.resize(128 * 128)
	cluster_mask.fill(0)
	for _i in range(96):
		var px: int = rng.randi_range(0, 127)
		var py: int = rng.randi_range(0, 127)
		cluster_mask[py * 128 + px] = 1
	cases.append({
		"name": "periodic_128x128_w3",
		"w": 128, "h": 128, "wrap_x": true, "wrap_y": true, "wx": 3, "wy": 3,
		"mask": cluster_mask
	})

	return cases


# The largest rasters, only on request because the reference takes a minute or more:
# -- --large=<512x8192|8192x512>,<one|sparse|dense>
func build_large_cases() -> Array[Dictionary]:
	var cases: Array[Dictionary] = []
	for arg in OS.get_cmdline_user_args():
		if not arg.begins_with("--large="):
			continue
		var parts: PackedStringArray = arg.trim_prefix("--large=").split(",")
		var w: int = int(parts[0].get_slice("x", 0))
		var h: int = int(parts[0].get_slice("x", 1))
		var rng := RandomNumberGenerator.new()
		rng.seed = 8192 + w
		var mask := PackedInt32Array()
		mask.resize(w * h)
		mask.fill(0)
		match parts[1]:
			"one":
				mask[rng.randi_range(0, w * h - 1)] = 1
			"sparse":
				# Fewer sites than rows, so many rows are empty.
				for _i in range(700):
					mask[rng.randi_range(0, w * h - 1)] = 1
			"dense":
				for i in range(w * h):
					mask[i] = 1 if rng.randi_range(0, 9) < 3 else 0
		cases.append({
			"name": arg.trim_prefix("--large="),
			"w": w, "h": h, "wrap_x": true, "wrap_y": true, "wx": 3, "wy": 3,
			"mask": mask
		})
	return cases


func compile_compute_shader(path: String) -> RID:
	var glsl_text: String = FileAccess.get_file_as_string(path)
	if glsl_text.is_empty():
		fail("missing or empty shader source: " + path)
		return RID()
	var src := RDShaderSource.new()
	src.source_compute = glsl_text
	var spirv: RDShaderSPIRV = rd.shader_compile_spirv_from_source(src, false)
	if spirv == null:
		fail("shader_compile_spirv_from_source returned null for " + path)
		return RID()
	var err: String = spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty() or spirv.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
		fail("SPIR-V compile failed for " + path + ": " + err)
		return RID()
	var shader_rid: RID = rd.shader_create_from_spirv(spirv)
	if not shader_rid.is_valid():
		fail("shader_create_from_spirv invalid RID for " + path)
		return RID()
	owned_rids.append(shader_rid)
	return shader_rid


func run() -> void:
	var t_begin: int = Time.get_ticks_usec()
	var p1_text: String = FileAccess.get_file_as_string("res://edt_pass1_32bit.comp")
	var p2_text: String = FileAccess.get_file_as_string("res://edt_pass2_32bit.comp")
	if p1_text.is_empty() or p2_text.is_empty():
		fail("compute shader files missing from project directory")
		return

	var cases: Array[Dictionary] = build_test_cases()
	cases.append_array(build_large_cases())
	var max_periodic_stack_bytes: int = 3 * MAX_PIXELS * 8
	var max_planar_stack_bytes: int = MAX_PIXELS * 8
	var max_pass1_bytes: int = MAX_PIXELS * 8
	var max_final_out_bytes: int = MAX_PIXELS * 16
	if (
		max_periodic_stack_bytes > VULKAN_1_1_MIN_MAX_SSBO_RANGE
		or max_planar_stack_bytes > VULKAN_1_1_MIN_MAX_SSBO_RANGE
		or max_pass1_bytes > VULKAN_1_1_MIN_MAX_SSBO_RANGE
		or max_final_out_bytes > VULKAN_1_1_MIN_MAX_SSBO_RANGE
	):
		fail("SSBO budget exceeds Core Vulkan 1.1 128 MiB maxStorageBufferRange")
		return

	var seam_ref: PackedInt32Array = cpu_reference_features(
		cases[1]["mask"], 8, 1, true, false, 1, 1
	)
	if seam_ref[0] != 1 or seam_ref[1] != -1 or seam_ref[4 * 4] != 1 or seam_ref[4 * 4 + 1] != 3:
		fail("CPU reference self-check failed on 8x1 seam tie")
		return

	var display_name: String = DisplayServer.get_name()
	var driver_name: String = RenderingServer.get_current_rendering_driver_name()
	if display_name.to_lower() == "headless" or driver_name != "vulkan":
		print("PERIODIC_EDT_VULKAN_STATUS=SKIPPED_NO_VULKAN_DEVICE ", JSON.stringify({
			"status": "SKIPPED_NO_VULKAN_DEVICE",
			"display_server": display_name,
			"rendering_driver": driver_name,
			"cpu_self_check": "PASS",
			"max_periodic_stack_bytes": max_periodic_stack_bytes,
			"max_planar_stack_bytes": max_planar_stack_bytes,
			"max_pass1_bytes": max_pass1_bytes,
			"max_final_out_bytes": max_final_out_bytes,
			"vulkan11_min_max_ssbo_bytes": VULKAN_1_1_MIN_MAX_SSBO_RANGE,
			"physical_gpu_verified": false,
			"gpu_timing_claimed": false
		}))
		quit(0)
		return

	rd = RenderingServer.create_local_rendering_device()
	if rd == null:
		print("PERIODIC_EDT_VULKAN_STATUS=SKIPPED_NO_VULKAN_DEVICE ", JSON.stringify({
			"status": "SKIPPED_NO_VULKAN_DEVICE",
			"reason": "create_local_rendering_device_returned_null",
			"cpu_self_check": "PASS",
			"physical_gpu_verified": false,
			"gpu_timing_claimed": false
		}))
		quit(0)
		return

	var device_name: String = rd.get_device_name()
	var vendor_name: String = rd.get_device_vendor_name()
	var dn_lower: String = device_name.to_lower()
	var is_software_device: bool = (
		device_name.is_empty()
		or "llvmpipe" in dn_lower
		or "lavapipe" in dn_lower
		or "swiftshader" in dn_lower
		or "basic render" in dn_lower
		or "software" in dn_lower
	)

	var shader1: RID = compile_compute_shader("res://edt_pass1_32bit.comp")
	if not shader1.is_valid():
		return
	var shader2: RID = compile_compute_shader("res://edt_pass2_32bit.comp")
	if not shader2.is_valid():
		return

	var pipe1: RID = rd.compute_pipeline_create(shader1)
	var pipe2: RID = rd.compute_pipeline_create(shader2)
	if not pipe1.is_valid() or not pipe2.is_valid():
		fail("compute_pipeline_create failed")
		return
	owned_rids.append(pipe1)
	owned_rids.append(pipe2)

	var setup_wall_ms: float = elapsed_ms(t_begin)
	var case_reports: Array[Dictionary] = []

	for c in cases:
		var w: int = c["w"]
		var h: int = c["h"]
		var wrap_x: bool = c["wrap_x"]
		var wrap_y: bool = c["wrap_y"]
		var wx: int = c["wx"]
		var wy: int = c["wy"]
		var mask: PackedInt32Array = c["mask"]
		var total: int = w * h

		var ref: PackedInt32Array = cpu_reference_features(mask, w, h, wrap_x, wrap_y, wx, wy)

		var params_arr := PackedInt32Array([
			w, h, 1 if wrap_x else 0, 1 if wrap_y else 0, wx, wy, 0, 0
		])
		var params_bytes: PackedByteArray = params_arr.to_byte_array()
		var mask_bytes: PackedByteArray = mask.to_byte_array()
		var max_copies: int = maxi(3 if wrap_x else 1, 3 if wrap_y else 1)
		var scratch_bytes: int = max_copies * total * 8
		var pass1_bytes: int = total * 8
		var out_bytes: int = total * 16
		if (
			scratch_bytes > VULKAN_1_1_MIN_MAX_SSBO_RANGE
			or pass1_bytes > VULKAN_1_1_MIN_MAX_SSBO_RANGE
			or out_bytes > VULKAN_1_1_MIN_MAX_SSBO_RANGE
		):
			fail("case SSBO exceeds Core Vulkan 1.1 128 MiB limit: " + String(c["name"]))
			return

		var b_params: RID = rd.storage_buffer_create(params_bytes.size(), params_bytes)
		var b_mask: RID = rd.storage_buffer_create(mask_bytes.size(), mask_bytes)
		var b_scratch: RID = rd.storage_buffer_create(scratch_bytes)
		var b_pass1: RID = rd.storage_buffer_create(pass1_bytes)
		var b_out: RID = rd.storage_buffer_create(out_bytes)
		if not (b_params.is_valid() and b_mask.is_valid() and b_scratch.is_valid() and b_pass1.is_valid() and b_out.is_valid()):
			fail("storage_buffer_create failed for case " + String(c["name"]))
			return
		var temp_rids: Array[RID] = [b_params, b_mask, b_scratch, b_pass1, b_out]

		var u1_0 := RDUniform.new()
		u1_0.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u1_0.binding = 0
		u1_0.add_id(b_params)
		var u1_1 := RDUniform.new()
		u1_1.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u1_1.binding = 1
		u1_1.add_id(b_mask)
		var u1_2 := RDUniform.new()
		u1_2.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u1_2.binding = 2
		u1_2.add_id(b_scratch)
		var u1_3 := RDUniform.new()
		u1_3.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u1_3.binding = 3
		u1_3.add_id(b_pass1)
		var us1: RID = rd.uniform_set_create([u1_0, u1_1, u1_2, u1_3], shader1, 0)

		var u2_0 := RDUniform.new()
		u2_0.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u2_0.binding = 0
		u2_0.add_id(b_params)
		var u2_1 := RDUniform.new()
		u2_1.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u2_1.binding = 1
		u2_1.add_id(b_pass1)
		var u2_2 := RDUniform.new()
		u2_2.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u2_2.binding = 2
		u2_2.add_id(b_scratch)
		var u2_3 := RDUniform.new()
		u2_3.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u2_3.binding = 3
		u2_3.add_id(b_out)
		var us2: RID = rd.uniform_set_create([u2_0, u2_1, u2_2, u2_3], shader2, 0)

		if not (us1.is_valid() and us2.is_valid()):
			for r in temp_rids:
				if r.is_valid():
					rd.free_rid(r)
			fail("uniform_set_create failed for case " + String(c["name"]))
			return

		@warning_ignore("integer_division")
		var groups_pass1: int = (h + 63) / 64
		@warning_ignore("integer_division")
		var groups_pass2: int = (w + 63) / 64
		var repeats: int = 4 if ((w == 128 or total == 4194304) and not is_software_device) else 1
		var dispatch_ms_last: float = 0.0
		var readback_ms_last: float = 0.0

		for _rep in range(repeats):
			var t_disp: int = Time.get_ticks_usec()
			var clist: int = rd.compute_list_begin()
			rd.compute_list_bind_compute_pipeline(clist, pipe1)
			rd.compute_list_bind_uniform_set(clist, us1, 0)
			rd.compute_list_dispatch(clist, groups_pass1, 1, 1)
			rd.compute_list_add_barrier(clist)
			rd.compute_list_bind_compute_pipeline(clist, pipe2)
			rd.compute_list_bind_uniform_set(clist, us2, 0)
			rd.compute_list_dispatch(clist, groups_pass2, 1, 1)
			rd.compute_list_end()
			rd.submit()
			rd.sync()
			dispatch_ms_last = elapsed_ms(t_disp)

			var t_rb: int = Time.get_ticks_usec()
			var raw: PackedByteArray = rd.buffer_get_data(b_out)
			readback_ms_last = elapsed_ms(t_rb)
			if raw.size() != total * 16:
				fail("unexpected readback byte size for " + String(c["name"]))
				return
			var got: PackedInt32Array = raw.to_int32_array()
			for i in range(total * 4):
				if got[i] != ref[i]:
					@warning_ignore("integer_division")
					var px: int = i / 4
					fail("%s mismatch at pixel %d field %d: expected %d, got %d" % [
						String(c["name"]), px, i % 4, ref[i], got[i]
					])
					return

		rd.free_rid(us2)
		rd.free_rid(us1)
		for r in temp_rids:
			rd.free_rid(r)

		var rec := {
			"case": c["name"],
			"width": w,
			"height": h,
			"mismatches": 0
		}
		if not is_software_device:
			rec["dispatch_plus_sync_wall_ms"] = dispatch_ms_last
			rec["readback_wall_ms"] = readback_ms_last
		case_reports.append(rec)

	print("PERIODIC_EDT_VULKAN_RESULT=", JSON.stringify({
		"status": "PASS",
		"device": device_name,
		"vendor": vendor_name,
		"physical_gpu_verified": not is_software_device,
		"gpu_timing_claim": "WALL_TIME_ON_PHYSICAL_DEVICE" if not is_software_device else "REFUSED_SOFTWARE_RASTERIZER",
		"setup_wall_ms": setup_wall_ms if not is_software_device else null,
		"cases": case_reports
	}))
	cleanup()
	quit(0)
