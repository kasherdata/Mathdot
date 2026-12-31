extends SceneTree
var state: int = 0x31f37dda
func rnd() -> int:
	state = (state ^ (state << 13)) & 0xffffffff
	state = (state ^ (state >> 17)) & 0xffffffff
	state = (state ^ (state << 5)) & 0xffffffff
	return state
func encode_decode(weights: PackedFloat32Array, n: int) -> PackedInt32Array:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO])
	var bones := PackedInt32Array()
	for i in range(n):
		bones.append(i)
	a[Mesh.ARRAY_BONES] = bones
	a[Mesh.ARRAY_WEIGHTS] = weights
	var mesh := ArrayMesh.new()
	var flags := Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if n == 8 else 0
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_POINTS, a, [], {}, flags)
	if mesh.get_surface_count() != 1:
		return PackedInt32Array()
	var decoded: PackedFloat32Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_WEIGHTS]
	var q := PackedInt32Array()
	for x in decoded:
		q.append(roundi(x * 65535.0))
	return q
func _initialize() -> void:
	var failures := 0
	var rows := 0
	var deficits := 0
	for denominator in [1024, 1009]:
		for n in [4, 8]:
			for k in range(200):
				var cuts: Array[int] = [0, denominator]
				for i in range(n - 1):
					cuts.append(rnd() % (denominator + 1))
				cuts.sort()
				var weights := PackedFloat32Array()
				var floor_codes := PackedInt32Array()
				var fraction: Array[int] = []
				var expected_native := PackedInt32Array()
				for i in range(n):
					var w: int = cuts[i + 1] - cuts[i]
					weights.append(float(w) / denominator)
					@warning_ignore("integer_division")
					floor_codes.append(w * 65535 / denominator)
					fraction.append(w * 65535 % denominator)
					var scaled := PackedFloat32Array([weights[i] * 65535.0])
					expected_native.append(floori(scaled[0]))
				var got := encode_decode(weights, n)
				if got != expected_native:
					failures += 1
				var ids: Array[int] = []
				for i in range(n):
					ids.append(i)
				ids.sort_custom(func(i: int, j: int) -> bool: return fraction[i] > fraction[j] or (fraction[i] == fraction[j] and i < j))
				var sum := 0
				for x in floor_codes:
					sum += x
				for i in range(65535 - sum):
					floor_codes[ids[i]] += 1
				var balanced := PackedFloat32Array()
				for q in floor_codes:
					balanced.append(float(q) / 65535)
				var decoded := encode_decode(balanced, n)
				if decoded != floor_codes:
					failures += 1
				var native_sum := 0
				for q in got:
					native_sum += q
				deficits += 65535 - native_sum
				rows += 1
	print("Skin weight packed rows=", rows, " failures=", failures, " native sum deficit=", deficits)
	quit(0 if failures == 0 else 1)

