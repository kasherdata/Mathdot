extends SceneTree
## Actual local RenderingDevice diagnostic. --schema-only NEVER creates a device.

const POS_TOL: float = 2e-6
const VEL_TOL: float = 2e-4
const REACTION_TOL: float = 5e-7
const EXPECTED_COUNT: int = 51
const EXPECTED_ACCEPT: int = 34
const EXPECTED_REFUSE: int = 17
const EXPECTED_SHADER_SHA: String = "1a282d831baef584187d0e178ef681fa65352a3b651374dfffae815219cf5d1a"
const EXPECTED_FIXTURE_SHA: String = "22b83fccc5bee9ba0ae632e55af96e87923e35860479759c108a1be82b7a4acb"

var fixture_path: String = ""
var shader_path: String = ""
var output_path: String = "user://stage2b-active-axis-actual-result.json"
var schema_only: bool = false
var report: Dictionary = {}
var errors: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func _error(message: String) -> void:
	errors.append(message)
	printerr("Stage2B: ", message)

func _finish(code: int) -> void:
	report["passed"] = code == 0 and errors.is_empty()
	report["errors"] = errors
	if not output_path.is_empty():
		var file := FileAccess.open(output_path, FileAccess.WRITE)
		if file == null:
			printerr("Stage2B: cannot write result ", output_path, " (", FileAccess.get_open_error(), ")")
			code = 1
		else:
			file.store_string(JSON.stringify(report, "\t", true, true) + "\n")
			file.close()
	print("Stage2B summary: ", JSON.stringify({
		"mode": report.get("mode", "unknown"),
		"passed": code == 0 and errors.is_empty(),
		"dispatches": report.get("dispatches", 0),
		"verified_accept": report.get("verified_accept", 0),
		"verified_refuse": report.get("verified_refuse", 0),
		"error_count": errors.size(),
		"output": output_path,
	}))
	quit(code)

func _args() -> bool:
	# The project is deliberately nested. Raw inputs live one directory up.
	# Some platforms retain a trailing slash; use simplify_path with ../.
	fixture_path = ProjectSettings.globalize_path("res://../fixtures.json").simplify_path()
	shader_path = ProjectSettings.globalize_path("res://../component_active_axis.comp.glsl").simplify_path()
	for arg in OS.get_cmdline_user_args():
		if arg == "--schema-only":
			schema_only = true
		elif arg.begins_with("--out="):
			output_path = arg.trim_prefix("--out=")
		elif arg.begins_with("--fixtures="):
			fixture_path = arg.trim_prefix("--fixtures=")
		elif arg.begins_with("--shader="):
			shader_path = arg.trim_prefix("--shader=")
		else:
			_error("unknown user argument: " + arg)
			return false
	if schema_only and output_path == "user://stage2b-active-axis-actual-result.json":
		output_path = "user://stage2b-active-axis-schema-result.json"
	var resolved_output: String = ProjectSettings.globalize_path(output_path).simplify_path()
	if resolved_output == ProjectSettings.globalize_path(fixture_path).simplify_path() or resolved_output == ProjectSettings.globalize_path(shader_path).simplify_path():
		_error("result must not overwrite a fixture or shader input")
		output_path = ""
		return false
	return true

func _decode_hex(value: Variant, count: int, field: String) -> PackedByteArray:
	if not value is String or value.length() != count * 2:
		_error("invalid hex length for " + field)
		return PackedByteArray()
	var text: String = value
	var bytes: PackedByteArray = text.hex_decode()
	if bytes.size() != count or bytes.hex_encode() != text.to_lower():
		_error("invalid hex digits for " + field)
		return PackedByteArray()
	return bytes

func _number(v: Variant) -> bool:
	return (v is float or v is int) and is_finite(float(v))

func _integer(v: Variant, lo: int, hi: int) -> bool:
	return _number(v) and float(v) == floor(float(v)) and float(v) >= lo and float(v) <= hi

func _array3(value: Variant) -> bool:
	if not value is Array or value.size() != 3:
		return false
	for element in value:
		if not _number(element):
			return false
	return true

func _schema() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	if not FileAccess.file_exists(fixture_path):
		_error("missing fixture manifest: " + fixture_path)
		return result
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(fixture_path)) != OK:
		_error("manifest JSON error at line %d: %s" % [json.get_error_line(), json.get_error_message()])
		return result
	if not json.data is Dictionary:
		_error("fixture manifest root is not an object")
		return result
	var top: Dictionary = json.data
	if top.get("compiler_fixture_not_executed", false) != true or top.get("variant", "") != "active-axis A-metric algorithmic diagnostic" or not top.get("fixtures", null) is Array:
		_error("wrong fixture manifest or not an undispatched reference")
		return result
	var planned: Array = top["fixtures"]
	if planned.size() != EXPECTED_COUNT or not _integer(top.get("accept_count"), EXPECTED_ACCEPT, EXPECTED_ACCEPT) or not _integer(top.get("refuse_count"), EXPECTED_REFUSE, EXPECTED_REFUSE):
		_error("unexpected planned fixture counts")
		return result
	var tolerances: Variant = top.get("future_absolute_tolerances")
	if not tolerances is Dictionary:
		_error("missing predeclared tolerances")
		return result
	for pair in [["position_m", POS_TOL], ["velocity_m_s", VEL_TOL], ["reaction_Ns", REACTION_TOL]]:
		var number: Variant = tolerances.get(pair[0])
		if not _number(number) or float(number) != float(pair[1]):
			_error("unexpected manifest tolerance: " + str(pair[0]))
			return result
	var labels: Dictionary = {}
	var generations: Dictionary = {}
	var accepted: int = 0
	var refused: int = 0
	for raw in planned:
		if not raw is Dictionary:
			_error("fixture not an object")
			return result
		var item: Dictionary = raw
		var label_value: Variant = item.get("label")
		var gen_value: Variant = item.get("generation")
		var code_value: Variant = item.get("expected_status")
		if not label_value is String or label_value.is_empty() or not _integer(gen_value, 1, EXPECTED_COUNT) or not _integer(code_value, 0, 9):
			_error("invalid fixture label/generation/status")
			return result
		var label: String = label_value
		var generation: int = int(gen_value)
		var expected: int = int(code_value)
		if labels.has(label) or generations.has(generation) or item.get("shader_dispatched", true) != false:
			_error("duplicate label/generation or pre-dispatched fixture: " + label)
			return result
		labels[label] = true
		generations[generation] = true
		var params := _decode_hex(item.get("params_hex"), 144, label + " params")
		var nodes := _decode_hex(item.get("inputs_hex"), 640, label + " nodes")
		var initial := _decode_hex(item.get("initial_output_hex"), 384, label + " output")
		var status := _decode_hex(item.get("initial_status_hex"), 16, label + " status")
		if params.size() != 144 or nodes.size() != 640 or initial.size() != 384 or status.size() != 16:
			return result
		if params.decode_u32(88) != generation or status.hex_encode() != "ffffffffffffffffffffffffffffffff":
			_error("generation/status sentinel mismatch: " + label)
			return result
		var expected_data: Array = []
		var active_count: int = -1
		var velocity_active_count: int = -1
		if expected == 0:
			accepted += 1
			if item.get("cpu_oracle_status") != "ok" or not item.get("cpu_expected") is Array:
				_error("no independent expected output: " + label)
				return result
			expected_data = item["cpu_expected"]
			if not _integer(item.get("cpu_active_count"), 0, 8) or not _integer(item.get("cpu_velocity_active_count"), 0, 8):
				_error("missing CPU active counts: " + label)
				return result
			active_count = int(item["cpu_active_count"])
			velocity_active_count = int(item["cpu_velocity_active_count"])
			if expected_data.size() != 8:
				_error("expected node count not 8: " + label)
				return result
			for node in expected_data:
				if not node is Dictionary or not _array3(node.get("x")) or not _array3(node.get("v")) or not _number(node.get("reaction_z")):
					_error("invalid CPU expected record: " + label)
					return result
		else:
			refused += 1
			if item.get("expect_output_byte_identical", false) != true:
				_error("negative lacks transactional sentinel requirement: " + label)
				return result
		result.append({"label": label, "generation": generation, "expected": expected,
			"params": params, "nodes": nodes, "initial": initial, "status": status,
			"cpu_expected": expected_data, "cpu_active_count": active_count, "cpu_velocity_active_count": velocity_active_count})
	if accepted != EXPECTED_ACCEPT or refused != EXPECTED_REFUSE:
		_error("individual status counts do not match manifest")
	report["schema_accept"] = accepted
	report["schema_refuse"] = refused
	return result

func _free_buffers(rd: RenderingDevice, buffers: Array[RID]) -> void:
	for rid in buffers:
		if rid.is_valid():
			rd.free_rid(rid)

# Active-axis constraints use exact represented lattice subtraction (double in
# GDScript, binary32 uploaded h/bounds). Oblique only admitted strictly inactive.
func _axis_of(n: Array[float]) -> int:
	for a in range(3):
		var good: bool = absf(n[a]) == 1.0
		for b in range(3):
			if b != a and n[b] != 0.0:
				good = false
		if good:
			return a
	return -1

func _lattice_axis(bound: float, h: float) -> bool:
	var index: float = bound/(h/32.0)
	return is_finite(index) and absf(index)<=131072.0 and index==round(index) and bound==index*(h/32.0)

# Double-precision independent check of the whole cube's travel support.
func _globally_inactive_axis(n: Array[float], axis: int, bound: float, h: float, travel: float) -> bool:
	var lower: float=0.0 if n[axis]>0.0 else -h
	var margin: float=lower-travel-bound
	var scale: float=absf(lower)+travel+absf(bound)
	return is_finite(margin) and is_finite(scale) and margin>32.0*1.1920928955078125e-7*scale

func _bounds(params: PackedByteArray, i: int) -> Dictionary:
	var h: float = params.decode_float(12)
	var rest: Array[float] = [float((i >> 2) & 1)*h,float((i >> 1) & 1)*h,float(i & 1)*h]
	var lo: Array[float] = [-INF,-INF,-INF]
	var hi: Array[float] = [INF,INF,INF]
	if (i & 1) == 0:
		for a in range(2):
			lo[a] = params.decode_float(32+a*4)-rest[a]
			hi[a] = params.decode_float(48+a*4)-rest[a]
		lo[2]=0.0
		hi[2]=0.0
	else:
		lo[2]=-rest[2]
	for j in range(params.decode_u32(72)):
		var w: int = 96+j*16
		var n: Array[float] = [params.decode_float(w),params.decode_float(w+4),params.decode_float(w+8)]
		var axis: int = _axis_of(n)
		if axis >= 0:
			var bound: float = params.decode_float(w+12)
			if not _lattice_axis(bound,h):
				continue # endpoint independently checks every skipped plane
			if n[axis]>0:
				lo[axis] = maxf(lo[axis],bound-rest[axis])
			else:
				hi[axis] = minf(hi[axis],-bound-rest[axis])
	return {"rest":rest,"lo":lo,"hi":hi}

func _physical_endpoint(params: PackedByteArray, x: Array[float], v: Array[float], i: int, bounds: Dictionary) -> bool:
	var h: float = params.decode_float(12)
	# h and actual axis coordinates in admitted fixture must lie on exact lattice.
	if h != 1.0/64.0 and h != 1.0/32.0 and h != 1.0/16.0:
		return false
	var lattice: float = h/32.0
	for a in range(2):
		for b in [params.decode_float(32+a*4),params.decode_float(48+a*4)]:
			var index: float = float(b)/lattice
			if absf(index)>131072.0 or index != round(index):
				return false
	var rest: Array[float] = bounds["rest"]
	var lo: Array[float] = bounds["lo"]
	var hi: Array[float] = bounds["hi"]
	var q: Array[float] = [rest[0]+x[0],rest[1]+x[1],rest[2]+x[2]]
	for a in range(3):
		if x[a]<lo[a] or x[a]>hi[a]:
			return false
		if (x[a]==lo[a] and v[a]<0.0) or (x[a]==hi[a] and v[a]>0.0):
			return false
	if (i & 1) == 0:
		if x[2]!=0.0 or v[2]!=0.0:
			return false
	else:
		for a in range(2):
			if not (q[a]>params.decode_float(32+a*4) and q[a]<params.decode_float(48+a*4)):
				return false
		if q[2]<0.0 or (q[2]==0.0 and v[2]<0.0):
			return false
	var travel: float=params.decode_float(44)
	if not x[0]*x[0]+x[1]*x[1]+x[2]*x[2] < travel*travel:
		return false
	for j in range(params.decode_u32(72)):
		var w: int=96+j*16
		var n: Array[float]=[params.decode_float(w),params.decode_float(w+4),params.decode_float(w+8)]
		var b: float=params.decode_float(w+12)
		var axis: int=_axis_of(n)
		if axis>=0:
			if not _lattice_axis(b,h):
				if not _globally_inactive_axis(n,axis,b,h,travel) or not n[axis]*q[axis]>b:
					return false
				continue
			# Compare actual displacement against exact lattice difference;
			# do not prove wall position through rounded binary32 rest+x.
			var edge: float=n[axis]*b-rest[axis]
			if (n[axis]>0 and (x[axis]<edge or (x[axis]==edge and v[axis]<0.0))) or (n[axis]<0 and (x[axis]>edge or (x[axis]==edge and v[axis]>0.0))):
				return false
		elif not n[0]*q[0]+n[1]*q[1]+n[2]*q[2]>b:
			return false
	return true

func _check_positive(item: Dictionary, output: PackedByteArray, row: Dictionary) -> bool:
	var params: PackedByteArray = item["params"]
	var nodes: PackedByteArray = item["nodes"]
	var expected: Array = item["cpu_expected"]
	var pmax: float = 0.0
	var vmax: float = 0.0
	var rmax: float = 0.0
	var old_pmax: float = 0.0
	var old_vmax: float = 0.0
	var exact_contact_coordinates: int = 0
	var global_nonlattice_axis_count: int = 0
	var h: float=params.decode_float(12)
	for j in range(params.decode_u32(72)):
		var w: int=96+j*16
		var n: Array[float]=[params.decode_float(w),params.decode_float(w+4),params.decode_float(w+8)]
		var axis: int=_axis_of(n)
		if axis>=0 and not _lattice_axis(params.decode_float(w+12),h):
			if not _globally_inactive_axis(n,axis,params.decode_float(w+12),h,params.decode_float(44)):
				_error("nonlattice axis not globally inactive: "+item["label"])
				return false
			global_nonlattice_axis_count+=1
	row["global_nonlattice_axis_count"]=global_nonlattice_axis_count
	for i in range(8):
		var o: int = i * 48
		var n: int = i * 80
		var x: Array[float] = []
		var v: Array[float] = []
		var bounds: Dictionary = _bounds(params, i)
		var lo: Array[float] = bounds["lo"]
		var hi: Array[float] = bounds["hi"]
		for k in range(12):
			if not is_finite(output.decode_float(o+k*4)):
				_error("nonfinite returned float: %s node %d" % [item["label"], i])
				return false
		for a in range(3):
			x.append(output.decode_float(o+a*4))
			v.append(output.decode_float(o+16+a*4))
			pmax = maxf(pmax, absf(x[a] - float(expected[i]["x"][a])))
			vmax = maxf(vmax, absf(v[a] - float(expected[i]["v"][a])))
		rmax = maxf(rmax, absf(output.decode_float(o+40)-float(expected[i]["reaction_z"])))
		if output.decode_float(o+12) != 0.0 or output.decode_float(o+28) != 0.0 or output.decode_float(o+44) != 0.0 or output.decode_float(o+32) != 0.0 or output.decode_float(o+36) != 0.0:
			_error("unexpected padding/tangent reaction: %s node %d" % [item["label"], i])
			return false
		if (i & 1) == 0:
			if x[2] != 0.0 or v[2] != 0.0:
				_error("hard normal not exact: %s node %d" % [item["label"], i])
				return false
		else:
			if output.decode_float(o+40) != 0.0:
				_error("upper reaction not zero: %s node %d" % [item["label"], i])
				return false
			# Independent ordinary native scalar equation from actual packed inputs.
			var dt: float = params.decode_float(0)
			var lag: float = params.decode_float(4)
			var drag: float = params.decode_float(8)
			var packed: float = nodes.decode_float(n+72)
			var hold: float = floor(packed)
			var reach: float = (packed-hold)*0.128
			if reach > 0.0:
				var norm2: float = 0.0
				for a in range(3):
					var old_x: float = nodes.decode_float(n+a*4)
					norm2 += old_x*old_x
				var stretched: float = norm2/(reach*reach)
				hold += 10000.0*minf(stretched*stretched,20.0)
			for a in range(3):
				var old_x: float = nodes.decode_float(n+a*4)
				var old_v: float = nodes.decode_float(n+16+a*4)
				var force: float = nodes.decode_float(n+32+a*4)
				var pull: float = nodes.decode_float(n+48+a*4)
				var inv_mass: float = nodes.decode_float(n+60)
				var ordinary: float = (old_v+(force*inv_mass+pull)*dt-old_x*(dt*hold))/(1.0+dt*(dt+lag)*hold+dt*drag)
				var target: float = old_x+dt*ordinary
				var optimum: float = clampf(target,lo[a],hi[a])
				var optimum_velocity: float = ordinary if optimum==target else (optimum-old_x)/dt
				if (optimum==lo[a] and optimum_velocity<0.0) or (optimum==hi[a] and optimum_velocity>0.0):
					optimum_velocity=0.0
				old_pmax = maxf(old_pmax, absf(x[a]-optimum))
				old_vmax = maxf(old_vmax, absf(v[a]-optimum_velocity))
		for a in range(3):
			if (i & 1)==0 and a==2:
				continue
			# The CPU oracle declares exact active lattice boundaries. Require
			# actual contact there, rather than hiding behind numeric tolerance.
			var cpu_x: float=float(expected[i]["x"][a])
			if cpu_x==lo[a] or cpu_x==hi[a]:
				if x[a]!=cpu_x:
					_error("CPU exact active boundary not reproduced: %s node %d axis %d" % [item["label"],i,a])
					return false
				exact_contact_coordinates += 1
		if not _physical_endpoint(params, x, v, i, bounds):
			_error("returned point outside represented active-axis constraints: %s node %d" % [item["label"], i])
			return false
	row["max_position_error_m"] = pmax
	row["max_velocity_error_m_s"] = vmax
	row["max_reaction_error_Ns"] = rmax
	row["max_upper_scalar_interval_position_error_m"] = old_pmax
	row["max_upper_scalar_interval_velocity_error_m_s"] = old_vmax
	row["exact_cpu_contact_coordinates"] = exact_contact_coordinates
	if pmax > POS_TOL or vmax > VEL_TOL or rmax > REACTION_TOL or old_pmax > POS_TOL or old_vmax > VEL_TOL:
		_error("numeric tolerance exceeded: %s (%g, %g, %g; upper %g, %g)" % [item["label"], pmax, vmax, rmax, old_pmax, old_vmax])
		return false
	return true

func _dispatch(rd: RenderingDevice, shader: RID, pipeline: RID, item: Dictionary) -> Dictionary:
	var row: Dictionary = {"label": item["label"], "generation": item["generation"], "expected_status": item["expected"], "passed": false, "dispatched": false, "cpu_active_count": item["cpu_active_count"], "cpu_velocity_active_count": item["cpu_velocity_active_count"]}
	var bytes: Array[PackedByteArray] = [item["params"], item["nodes"], item["initial"], item["status"]]
	var buffers: Array[RID] = []
	var uniforms: Array[RDUniform] = []
	for i in range(4):
		var rid: RID = rd.storage_buffer_create(bytes[i].size(), bytes[i])
		if not rid.is_valid():
			_error("storage buffer allocation failed: %s binding %d" % [item["label"], i])
			_free_buffers(rd, buffers)
			return row
		buffers.append(rid)
		var uniform := RDUniform.new()
		uniform.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		uniform.binding = i
		uniform.add_id(rid)
		uniforms.append(uniform)
	var uset: RID = rd.uniform_set_create(uniforms, shader, 0)
	if not uset.is_valid() or not rd.uniform_set_is_valid(uset):
		_error("uniform set creation failed: " + item["label"])
		_free_buffers(rd, buffers)
		return row
	var list_id: int = rd.compute_list_begin()
	if list_id <= 0:
		_error("compute list creation failed: " + item["label"])
		rd.free_rid(uset)
		_free_buffers(rd, buffers)
		return row
	rd.compute_list_bind_compute_pipeline(list_id, pipeline)
	rd.compute_list_bind_uniform_set(list_id, uset, 0)
	rd.compute_list_dispatch(list_id, 1, 1, 1)
	rd.compute_list_add_barrier(list_id)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	row["dispatched"] = true
	# Diagnostic synchronous readback only; NEVER use this as per-step runtime.
	var actual_status: PackedByteArray = rd.buffer_get_data(buffers[3])
	var actual_output: PackedByteArray = rd.buffer_get_data(buffers[2])
	rd.free_rid(uset)
	_free_buffers(rd, buffers)
	row["actual_status_hex"] = actual_status.hex_encode()
	row["actual_output_hex"] = actual_output.hex_encode()
	if actual_status.size() != 16 or actual_output.size() != 384:
		_error("readback length mismatch: " + item["label"])
		return row
	var code: int = actual_status.decode_u32(0)
	var node: int = actual_status.decode_u32(4)
	var stage: int = actual_status.decode_u32(8)
	var gen: int = actual_status.decode_u32(12)
	row["actual_status"] = [code, node, stage, gen]
	if code != item["expected"] or gen != item["generation"]:
		_error("unexpected status/generation: %s expected %d/%d, got %d/%d" % [item["label"], item["expected"], item["generation"], code, gen])
		return row
	if code == 0:
		if node != 0xffffffff or stage != 4:
			_error("success status has invalid stage/node: " + item["label"])
			return row
		row["passed"] = _check_positive(item, actual_output, row)
	else:
		var allowed: Dictionary = {1: [0], 2: [0, 1], 3: [0, 1], 4: [1], 5: [1], 6: [3], 7: [2], 8: [2], 9: [2]}
		if (node != 0xffffffff and node >= 8) or not stage in allowed[code]:
			_error("refusal status has invalid node/stage: " + item["label"])
			return row
		var initial: PackedByteArray = item["initial"]
		if actual_output.hex_encode() != initial.hex_encode():
			_error("refusal changed initial output bytes: " + item["label"])
			return row
		row["output_byte_identical"] = true
		row["passed"] = true
	return row

func _run() -> void:
	report = {"mode": "initializing", "dispatches": 0, "verified_accept": 0, "verified_refuse": 0, "engine": Engine.get_version_info()}
	if not _args():
		_finish(1)
		return
	report["mode"] = "schema_only" if schema_only else "actual_vulkan"
	var fixtures: Array[Dictionary] = _schema()
	if not errors.is_empty() or fixtures.size() != EXPECTED_COUNT:
		_finish(1)
		return
	if not FileAccess.file_exists(shader_path):
		_error("missing GLSL source: " + shader_path)
		_finish(1)
		return
	report["fixture_sha256"] = FileAccess.get_sha256(fixture_path)
	report["shader_sha256"] = FileAccess.get_sha256(shader_path)
	if schema_only:
		report["schema_only_not_dispatched"] = true
		_finish(0)
		return

	if report["fixture_sha256"] != EXPECTED_FIXTURE_SHA or report["shader_sha256"] != EXPECTED_SHADER_SHA:
		_error("actual dispatch requires the pinned shader and fixture contents")
		_finish(1)
		return
	report["driver"] = RenderingServer.get_current_rendering_driver_name()
	report["renderer"] = RenderingServer.get_current_rendering_method()
	report["display"] = DisplayServer.get_name()
	if report["driver"] != "vulkan" or str(report["display"]).to_lower() == "headless":
		_error("actual Vulkan mode requires the Vulkan renderer and a supported display/device (not --headless)")
		_finish(2)
		return
	var rd: RenderingDevice = RenderingServer.create_local_rendering_device()
	if rd == null:
		_error("local RenderingDevice unavailable")
		_finish(2)
		return
	report["device_name"] = rd.get_device_name()
	report["device_vendor"] = rd.get_device_vendor_name()
	var source := RDShaderSource.new()
	source.language = RenderingDevice.SHADER_LANGUAGE_GLSL
	source.source_compute = FileAccess.get_file_as_string(shader_path)
	var spirv: RDShaderSPIRV = rd.shader_compile_spirv_from_source(source, false)
	if spirv == null or not spirv.compile_error_compute.is_empty() or spirv.bytecode_compute.is_empty():
		_error("actual Godot shader compile failed: " + ("null result" if spirv == null else spirv.compile_error_compute))
		rd.free()
		_finish(1)
		return
	var hc := HashingContext.new()
	hc.start(HashingContext.HASH_SHA256)
	hc.update(spirv.bytecode_compute)
	report["godot_spirv_sha256"] = hc.finish().hex_encode()
	report["godot_spirv_bytes"] = spirv.bytecode_compute.size()
	var shader: RID = rd.shader_create_from_spirv(spirv, "Stage2B active-axis standalone")
	if not shader.is_valid():
		_error("actual Godot shader creation failed")
		rd.free()
		_finish(1)
		return
	var pipeline: RID = rd.compute_pipeline_create(shader)
	if not pipeline.is_valid() or not rd.compute_pipeline_is_valid(pipeline):
		_error("actual Godot compute pipeline creation failed")
		rd.free_rid(shader)
		rd.free()
		_finish(1)
		return
	var rows: Array[Dictionary] = []
	for item in fixtures:
		var row := _dispatch(rd, shader, pipeline, item)
		rows.append(row)
		if row["dispatched"]:
			report["dispatches"] += 1
		if row["passed"]:
			if item["expected"] == 0:
				report["verified_accept"] += 1
			else:
				report["verified_refuse"] += 1
	report["cases"] = rows
	var contact_accept: int = 0
	for row in rows:
		if row["passed"] and row["expected_status"] == 0 and row["cpu_active_count"] > 0:
			contact_accept += 1
	report["verified_cpu_active_cases"] = contact_accept
	rd.free_rid(pipeline)
	rd.free_rid(shader)
	rd.free()
	if report["dispatches"] != EXPECTED_COUNT or report["verified_accept"] != EXPECTED_ACCEPT or report["verified_refuse"] != EXPECTED_REFUSE or report["verified_cpu_active_cases"] != 5:
		_error("actual dispatch/accept/refusal counts incomplete")
	_finish(0 if errors.is_empty() else 1)
