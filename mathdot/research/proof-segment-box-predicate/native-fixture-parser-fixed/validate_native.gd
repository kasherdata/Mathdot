extends SceneTree

const EPS: float = 2.220446049250313e-16
const MAX_EXAMPLES: int = 24

func _decode_word(word: int) -> float:
	var bytes := PackedByteArray()
	bytes.resize(4)
	bytes.encode_u32(0, word)
	return bytes.decode_float(0)

func _encode_word(value: float) -> int:
	var bytes := PackedByteArray()
	bytes.resize(4)
	bytes.encode_float(0, value)
	return bytes.decode_u32(0)

func _read_vector(row: Array, start: int) -> Vector3:
	return Vector3(_decode_word(int(row[start])), _decode_word(int(row[start + 1])), _decode_word(int(row[start + 2])))

func _words_match(v: Vector3, row: Array, start: int) -> bool:
	for i in range(3):
		if _encode_word(v[i]) != int(row[start + i]):
			return false
	return true

func _diff_exact(a: float, b: float) -> bool:
	var x: float = a - b
	var bv: float = a - x
	var av: float = x + bv
	return ((a - av) + (bv - b)) == 0.0

# Review witness only: scalar GDScript floats are binary64; do not use
# Vector3 arithmetic for the filtered differences/products.
# -1 refuses, 0 misses, 1 intersects.
func _filtered_bool(p_from: Vector3, p_to: Vector3, box: AABB, upper: Vector3) -> int:
	if not p_from.is_finite() or not p_to.is_finite() or not box.position.is_finite() or not box.size.is_finite() or not upper.is_finite():
		return -1
	if box.size.x < 0.0 or box.size.y < 0.0 or box.size.z < 0.0:
		return -1
	var lows: Array = []
	var highs: Array = []
	for i in range(3):
		var a: float = p_from[i]
		var b: float = p_to[i]
		var l: float = box.position[i]
		var h: float = upper[i]
		if a > b:
			var old_a: float = a
			var old_l: float = l
			a = -b
			b = -old_a
			l = -h
			h = -old_l
		if a > h or b < l:
			return 0
		if a == b:
			continue
		var den: float = b - a
		if a < l:
			lows.append([l - a, den, i, l, a, b])
		if b > h:
			highs.append([h - a, den, i, h, a, b])
	var uncertain: bool = false
	for left in lows:
		for right in highs:
			if int(left[2]) == int(right[2]):
				continue
			var x: float = float(left[0]) * float(right[1])
			var y: float = float(right[0]) * float(left[1])
			var gap: float = x - y
			var bound: float = 8.0 * EPS * (x + y)
			if gap > bound:
				return 0
			if gap >= -bound:
				if gap == 0.0 and left[0] == right[0] and left[1] == right[1] and _diff_exact(float(left[3]), float(left[4])) and _diff_exact(float(left[5]), float(left[4])) and _diff_exact(float(right[3]), float(right[4])) and _diff_exact(float(right[5]), float(right[4])):
					continue
				uncertain = true
	return -1 if uncertain else 1

func _initialize() -> void:
	var precision_probe := Vector3(1.0 + 0.000000059604644775390625, 0.0, 0.0)
	if precision_probe.x != 1.0:
		print("MATHDOT_SEGMENT_BOX_RESULT=" + JSON.stringify({"status": "UNSUPPORTED_DOUBLE_REAL_T", "version": Engine.get_version_info()}))
		quit(2)
		return
	var document: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	if typeof(document) != TYPE_DICTIONARY or int(document.get("schema", 0)) != 1:
		print("MATHDOT_SEGMENT_BOX_RESULT=" + JSON.stringify({"status": "FIXTURE_INVALID"}))
		quit(2)
		return
	var rows: Array = document["rows"]
	var expected: Dictionary = document["summary"]
	var report: Dictionary = {"status": "PENDING", "version": Engine.get_version_info(), "expected": expected, "queries": 0, "input_or_end_bit_mismatch": 0, "native_exact_mismatch": 0, "native_stage_prediction_mismatch": 0, "native_nonfinite_hit_points": 0, "filter_accept": 0, "filter_refuse": 0, "filter_exact_mismatch": 0, "filter_prediction_mismatch": 0, "fixture_invalid_rows": 0, "filter_examples": [], "native_examples": [], "native_exact_examples": [], "families": {}}
	for row_variant in rows:
		if typeof(row_variant) != TYPE_ARRAY or row_variant.size() != 20:
			report["fixture_invalid_rows"] += 1
			continue
		var row: Array = row_variant
		var family: String = str(row[0])
		var p := _read_vector(row, 2)
		var s := _read_vector(row, 5)
		var a := _read_vector(row, 8)
		var b := _read_vector(row, 11)
		var box := AABB(p, s)
		var upper: Vector3 = box.position + box.size
		report["queries"] += 1
		if not _words_match(p, row, 2) or not _words_match(s, row, 5) or not _words_match(a, row, 8) or not _words_match(b, row, 11) or not _words_match(upper, row, 14):
			report["input_or_end_bit_mismatch"] += 1
			continue
		var exact: int = int(row[17])
		var stage: int = int(row[18])
		var predicted: int = int(row[19])
		# Actual public binding invokes AABB::intersects_segment with an output
		# point. Its null/non-null result is the native predicate observation.
		var result: Variant = box.intersects_segment(a, b)
		var actual: int = 0 if result == null else 1
		if actual == 1 and typeof(result) == TYPE_VECTOR3 and not result.is_finite():
			report["native_nonfinite_hit_points"] += 1
		var candidate: int = _filtered_bool(a, b, box, upper)
		var by_family: Dictionary = report["families"].get(family, {"queries": 0, "native_exact_mismatch": 0, "stage_mismatch": 0, "accepted": 0, "refused": 0, "filter_wrong": 0})
		by_family["queries"] += 1
		if actual != exact:
			report["native_exact_mismatch"] += 1
			by_family["native_exact_mismatch"] += 1
			if report["native_exact_examples"].size() < MAX_EXAMPLES:
				report["native_exact_examples"].append({"family": family, "id": int(row[1]), "actual": actual, "exact": exact})
		if actual != stage:
			report["native_stage_prediction_mismatch"] += 1
			by_family["stage_mismatch"] += 1
			if report["native_examples"].size() < MAX_EXAMPLES:
				report["native_examples"].append({"family": family, "id": int(row[1]), "actual": actual, "expected_stage": stage, "exact": exact})
		if candidate == -1:
			report["filter_refuse"] += 1
			by_family["refused"] += 1
		else:
			report["filter_accept"] += 1
			by_family["accepted"] += 1
			if candidate != exact:
				report["filter_exact_mismatch"] += 1
				by_family["filter_wrong"] += 1
		if candidate != predicted:
			report["filter_prediction_mismatch"] += 1
			if report["filter_examples"].size() < MAX_EXAMPLES:
				report["filter_examples"].append({"family": family, "id": int(row[1]), "actual": candidate, "expected": predicted, "exact": exact})
		report["families"][family] = by_family
	var passed: bool = report["queries"] == int(expected["queries"]) and report["fixture_invalid_rows"] == 0 and report["input_or_end_bit_mismatch"] == 0 and report["native_stage_prediction_mismatch"] == 0 and report["filter_prediction_mismatch"] == 0 and report["filter_exact_mismatch"] == 0 and report["filter_accept"] == int(expected["filter_accept"]) and report["filter_refuse"] == int(expected["filter_refuse"]) and report["native_exact_mismatch"] == int(expected["legacy_exact_mismatch"])
	report["status"] = "PASS" if passed else "REVIEW"
	print("MATHDOT_SEGMENT_BOX_RESULT=" + JSON.stringify(report))
	quit(0 if passed else 1)
