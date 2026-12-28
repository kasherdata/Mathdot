extends SceneTree

var failures: Array[String] = []
var results: Array = []
var regular := 0
var accepted := 0
var ordinary := 0
var ordinary_accepted := 0
var extreme := 0

func check(observation: bool, message: String) -> void:
	if not observation:
		failures.append(message)

func hex_double(value: float) -> String:
	var bytes := PackedByteArray()
	bytes.resize(8)
	bytes.encode_double(0, value)
	return bytes.hex_encode()

func _initialize() -> void:
	if not ClassDB.class_exists("MathdotTriangleDistance"):
		printerr("Missing MathdotTriangleDistance")
		quit(1)
		return
	var tool: Object = ClassDB.instantiate("MathdotTriangleDistance")
	var cases: Array = []
	for path in ["res://oracle_0.json", "res://oracle_1.json"]:
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
		if not parsed is Array:
			printerr("Missing exact oracle fixture: ", path)
			quit(1)
			return
		cases.append_array(parsed)
	for i in cases.size():
		var row: Dictionary = cases[i]
		var b: PackedByteArray = String(row.points).hex_decode()
		var p := PackedFloat64Array()
		for j in range(12):
			p.append(b.decode_double(j * 8))
		var got: Dictionary = tool.call("query", p, 1e-11, 1e-8)
		var mode := int(row.mode)
		var status := String(got.get("status", "MISSING"))
		var f := String(got.get("feature", "MISSING"))
		check(f == "UNCERTAIN" or f == String(row.feature), "False feature %d: %s vs %s" % [i, f, row.feature])
		check(status in ["OK", "REFUSED_TOLERANCE", "UNSUPPORTED_ARITHMETIC"], "Unexpected finite-input status %d: %s" % [i, status])
		if mode < 12:
			regular += 1
		else:
			extreme += 1
		if mode == 0:
			ordinary += 1
		var item := {"index": i, "status": status, "feature": f}
		if bool(got.get("ok", false)):
			check(status == "OK", "OK flag/status mismatch %d" % i)
			if mode < 12:
				accepted += 1
			if mode == 0:
				ordinary_accepted += 1
			var exp := int(got.scale_exp)
			var lo := float(got.normalized_squared_lower)
			var hi := float(got.normalized_squared_upper)
			var dl := float(got.normalized_distance_lower)
			var dh := float(got.normalized_distance_upper)
			check(is_finite(lo) and is_finite(hi) and is_finite(dl) and is_finite(dh) and lo >= 0.0 and hi >= lo and dl >= 0.0 and dh >= dl, "Bad interval %d" % i)
			# Exact expected binary64 bracket is valid in its recorded scale.
			# Any scale mismatch is audited exactly by verify_native.py.
			if exp == int(row.exp):
				var expected_lo := String(row.lo).hex_decode().decode_double(0)
				var expected_hi := String(row.hi).hex_decode().decode_double(0)
				check(lo <= expected_lo and hi >= expected_hi, "Native squared enclosure missed exact bracket %d" % i)
			item["exp"] = exp
			item["lo"] = hex_double(lo)
			item["hi"] = hex_double(hi)
			item["dl"] = hex_double(dl)
			item["dh"] = hex_double(dh)
		else:
			check(status != "OK", "Refusal flag/status mismatch %d" % i)
			check(not got.has("normalized_squared_lower") and not got.has("normalized_squared_upper") and not got.has("normalized_distance_lower") and not got.has("normalized_distance_upper"), "Refusal leaked scalar interval %d" % i)
		results.append(item)
	check(ordinary == ordinary_accepted, "Ordinary random-query acceptance failure")
	check(accepted >= int(ceil(0.90 * regular)), "Regular acceptance below 90 percent")
	check(extreme == 7, "Missing extreme cases")
	var zero := PackedFloat64Array([0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0])
	var bad := zero.duplicate()
	bad[0] = INF
	for r in [tool.call("query", PackedFloat64Array(), 1e-11, 1e-8), tool.call("query", bad, 1e-11, 1e-8), tool.call("query", zero, -1.0, 0.0), tool.call("query", zero, 0.0, 1.1), tool.call("query", zero, NAN, 0.0)]:
		check(not bool(r.ok) and String(r.status) == "INVALID_INPUT" and not r.has("normalized_distance_lower"), "Malformed input did not fail closed")
	var strict := PackedFloat64Array([0.25,0.25,0.25,0.0,0.0,0.0,1.0,0.0,0.0,0.0,1.0,0.0])
	var strict_result: Dictionary = tool.call("query", strict, 0.0, 0.0)
	check(not bool(strict_result.ok) and String(strict_result.status) == "REFUSED_TOLERANCE", "Zero-width request should refuse rounded nonzero result")
	var zero_result: Dictionary = tool.call("query", zero, 0.0, 0.0)
	check(bool(zero_result.ok) and String(zero_result.feature) == "DEGENERATE" and float(zero_result.normalized_distance_upper) == 0.0, "Coincident exact zero should be accepted")
	print("MATHDOT_TRIANGLE_NATIVE_JSON ", JSON.stringify(results))
	print("MATHDOT_TRIANGLE_SUMMARY ", JSON.stringify({"queries": cases.size(), "ordinary": ordinary, "ordinary_accepted": ordinary_accepted, "regular": regular, "accepted": accepted, "extreme": extreme, "failures": failures}))
	quit(0 if failures.is_empty() else 1)
