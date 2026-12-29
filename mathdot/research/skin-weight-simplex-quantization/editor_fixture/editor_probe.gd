extends SceneTree
var checks := 0
var fails: Array[String] = []
var state: int = 0x31f37dda

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		fails.append(label)

func rnd() -> int:
	state = (state ^ (state << 13)) & 0xffffffff
	state = (state ^ (state >> 17)) & 0xffffffff
	state = (state ^ (state << 5)) & 0xffffffff
	return state

func native_codes(weights: PackedFloat32Array, n: int) -> PackedInt32Array:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var vertices := PackedVector3Array()
	var bones := PackedInt32Array()
	@warning_ignore("integer_division")
	for row in range(weights.size() / n):
		vertices.append(Vector3(float(row), 0, 0))
		for i in range(n):
			bones.append(i)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_POINTS, arrays, [], {}, Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if n == 8 else 0)
	if mesh.get_surface_count() != 1:
		return PackedInt32Array()
	var decoded: PackedFloat32Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_WEIGHTS]
	var codes := PackedInt32Array()
	for w in decoded:
		codes.append(roundi(w * 65535.0))
	return codes

func expected_row(source: PackedFloat32Array) -> PackedInt32Array:
	var sum := 0.0
	for w in source:
		sum += w
	var codes := PackedInt32Array()
	var residue: Array[float] = []
	var ids: Array[int] = []
	var used := 0
	for i in range(source.size()):
		var x: float = source[i] / sum * 65535.0
		var q: int = floori(x)
		codes.append(q)
		residue.append(x - q)
		used += q
		if source[i] > 0:
			ids.append(i)
	ids.sort_custom(func(a: int, b: int) -> bool: return residue[a] > residue[b] or (residue[a] == residue[b] and a < b))
	for i in range(65535 - used):
		codes[ids[i]] += 1
	return codes

func _initialize() -> void:
	check(OS.has_feature("editor"), "editor feature")
	check(ClassDB.class_exists("MathdotSkinWeightBalance"), "class present")
	var deficits := 0
	for denominator in [1024, 1009]:
		for n in [4, 8]:
			var weights := PackedFloat32Array()
			for row in range(200):
				var cuts: Array[int] = [0, denominator]
				for i in range(n - 1):
					cuts.append(rnd() % (denominator + 1))
				cuts.sort()
				for i in range(n):
					weights.append(float(cuts[i+1] - cuts[i]) / denominator)
			var original := weights.duplicate()
			var baseline := native_codes(weights, n)
			var prepared: Dictionary = MathdotSkinWeightBalance.prepare(weights, n)
			check(prepared.ok, "prepared batch")
			if not prepared.ok:
				continue
			check(prepared.rows == 200 and prepared.influence_count == n and prepared.codes.size() == weights.size() and prepared.weights.size() == weights.size(), "batch dimensions")
			check(weights == original, "source unchanged")
			var packed := native_codes(prepared.weights, n)
			check(packed == prepared.codes, "actual native packed output equals selected codes")
			check(baseline.size() == weights.size(), "actual native baseline size")
			if packed.size() != weights.size() or baseline.size() != weights.size():
				continue
			for row in range(200):
				var start: int = row * n
				var expected := expected_row(weights.slice(start, start + n))
				check(packed.slice(start, start + n) == expected, "independent balanced rounding row")
				var sum := 0
				var old_sum := 0
				for i in range(n):
					var v: int = packed[start+i]
					sum += v
					old_sum += baseline[start+i]
					check(v >= 0 and v <= 65535 and (weights[start+i] != 0 or v == 0), "code range and zero preservation")
					var scaled := PackedFloat32Array([weights[start+i] * 65535.0])
					check(baseline[start+i] == floori(scaled[0]), "ordinary native truncation unchanged")
				check(sum == 65535, "packed sum exact")
				deficits += 65535 - old_sum
	print("Native default sum deficit=", deficits)
	check(deficits > 0, "nontrivial ordinary baseline")
	for n in [4,8]:
		var unit := PackedFloat32Array()
		unit.resize(n)
		unit[0] = 1.0
		var out: Dictionary = MathdotSkinWeightBalance.prepare(unit, n)
		check(out.ok and out.weights == unit and native_codes(out.weights, n) == out.codes, "single influence no-op")
		var bad := unit.duplicate()
		bad.append_array(unit)
		bad[n] = 0.9
		var rejected: Dictionary = MathdotSkinWeightBalance.prepare(bad, n)
		check(not rejected.ok and rejected.invalid_row == 1 and rejected.weights.is_empty() and rejected.codes.is_empty(), "atomic invalid row refusal")
	for invalid in [PackedFloat32Array(), PackedFloat32Array([1.0]), PackedFloat32Array([0.0,0.0,0.0,0.0]), PackedFloat32Array([0.4,0.4,0.0,0.0]), PackedFloat32Array([NAN,0.0,0.0,0.0]), PackedFloat32Array([INF,0.0,0.0,0.0]), PackedFloat32Array([-0.1,1.0,0.1,0.0]), PackedFloat32Array([1.2,0.0,0.0,0.0])]:
		var rejected: Dictionary = MathdotSkinWeightBalance.prepare(invalid, 4)
		check(not rejected.ok and rejected.weights.is_empty() and rejected.codes.is_empty(), "invalid source")
	check(not MathdotSkinWeightBalance.prepare(PackedFloat32Array([1,0,0,0]), 3).ok, "invalid influence count")
	var over := PackedFloat32Array()
	over.resize(MathdotSkinWeightBalance.MAX_WEIGHTS + 4)
	check(not MathdotSkinWeightBalance.prepare(over, 4).ok, "over cap")
	print("Skin weight balance wrapper checks=", checks, " failures=", fails.size())
	for label in fails:
		push_error(label)
	quit(0 if fails.is_empty() else 1)
