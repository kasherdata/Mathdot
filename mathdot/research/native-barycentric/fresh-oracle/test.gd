extends SceneTree

const TOL: float = 1e-6
var failures: int = 0
var total: int = 0
var checked: int = 0
var accepted: int = 0
var degenerate: int = 0

func expect(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		if failures <= 50:
			printerr(message)

# Exact fixture bits, little-endian IEEE binary64; do not parse decimal
# coordinates through JSON's potentially different number conversion.
func decode_array(s: String, count: int) -> PackedFloat64Array:
	var bytes: PackedByteArray = s.hex_decode()
	if bytes.size() != count * 8:
		return PackedFloat64Array()
	var values := PackedFloat64Array()
	var roundtrip := PackedByteArray()
	roundtrip.resize(bytes.size())
	for i in range(count):
		var x: float = bytes.decode_double(i * 8)
		values.push_back(x)
		roundtrip.encode_double(i * 8, x)
	if roundtrip != bytes:
		return PackedFloat64Array()
	return values

func check_one(query: Object, row: Dictionary) -> void:
	total += 1
	var label := "row %s %s %s" % [row["id"], row["family"], row["precision"]]
	var points := decode_array(row["points"], 12)
	expect(points.size() == 12, label + ": input raw binary64 decode")
	if points.size() != 12:
		return
	var result: Dictionary = query.call("query", points, true, TOL)
	var status: String = str(result.get("status", "missing"))
	var ok: bool = bool(result.get("ok", false))
	var valid: bool = bool(row["valid"])
	expect(status in ["OK", "REFUSED_TOLERANCE", "DEGENERATE_OR_UNCERTAIN", "UNSUPPORTED_ARITHMETIC"], label + ": unexpected status " + status)
	expect(ok == (status == "OK"), label + ": ok/status mismatch")
	if not valid:
		degenerate += 1
		expect(status == "DEGENERATE_OR_UNCERTAIN" or status == "UNSUPPORTED_ARITHMETIC", label + ": exact degeneracy improperly returned weights")
	var has_bounds: bool = status == "OK" or status == "REFUSED_TOLERANCE"
	if not has_bounds:
		for key in ["lower", "upper", "weights", "radius"]:
			expect(not result.has(key), label + ": invalid/uncertain result exposes " + key)
		return
	expect(valid, label + ": interval returned for exact degenerate triangle")
	if not valid:
		return
	checked += 1
	if ok:
		accepted += 1
	var ref_lo := decode_array(row["lo"], 3)
	var ref_hi := decode_array(row["hi"], 3)
	expect(ref_lo.size() == 3 and ref_hi.size() == 3, label + ": oracle decode")
	if ref_lo.size() != 3 or ref_hi.size() != 3:
		return
	for key in ["lower", "upper", "weights", "radius"]:
		expect(result.get(key) is PackedFloat64Array, label + ": missing packed binary64 field " + key)
		if not (result.get(key) is PackedFloat64Array):
			return
		expect(result[key].size() == 3, label + ": wrong field length " + key)
		if result[key].size() != 3:
			return
	var lo: PackedFloat64Array = result["lower"]
	var hi: PackedFloat64Array = result["upper"]
	var weights: PackedFloat64Array = result["weights"]
	var radius: PackedFloat64Array = result["radius"]
	var all_within: bool = true
	for k in range(3):
		expect(is_finite(lo[k]) and is_finite(hi[k]) and is_finite(weights[k]) and is_finite(radius[k]), label + ": nonfinite returned bound")
		expect(lo[k] <= ref_lo[k] and hi[k] >= ref_hi[k], label + ": exact adjacent-float oracle escaped component %d" % k)
		expect(lo[k] <= weights[k] and weights[k] <= hi[k], label + ": midpoint outside component %d" % k)
		expect(radius[k] >= 0.0 and radius[k] >= maxf(weights[k] - lo[k], hi[k] - weights[k]), label + ": insufficient reported radius component %d" % k)
		all_within = all_within and radius[k] <= TOL
	expect(all_within == ok, label + ": tolerance decision mismatches radius")

func _initialize() -> void:
	expect(decode_array("000000000000f03f", 1) == PackedFloat64Array([1.0]), "raw binary64 endianness sentinel")
	if not ClassDB.class_exists("MathdotTriangleBarycentric"):
		printerr("MathdotTriangleBarycentric ClassDB entry absent")
		quit(1)
		return
	var query: Object = ClassDB.instantiate("MathdotTriangleBarycentric")
	if query == null:
		printerr("MathdotTriangleBarycentric cannot instantiate")
		quit(1)
		return
	for shard in range(4):
		var filename := "res://fixtures-%d.json" % shard
		var rows: Variant = JSON.parse_string(FileAccess.get_file_as_string(filename))
		expect(rows is Array, filename + ": fixture parse")
		if rows is Array:
			expect(rows.size() == 100, filename + ": fixture row count")
			for row in rows:
				check_one(query, row)
	expect(total == 400, "expected 400 fixture queries")
	expect(degenerate == 80, "expected 80 exact degeneracies")
	expect(checked >= 210 and accepted >= 180, "nonvacuity floor failed")
	var witness := PackedFloat64Array([0,0,0,1000000000,0,0,1000000000,1,0,750000000,0.25,0])
	var good: Dictionary = query.call("query", witness, true, TOL)
	expect(bool(good.get("ok", false)), "native skinny source witness failed")
	var untrusted: Dictionary = query.call("query", witness, false, TOL)
	expect(str(untrusted.get("status", "")) == "INVALID_INPUT" and not bool(untrusted.get("ok", false)) and not untrusted.has("weights"), "local provenance refusal failed")
	var invalid: Dictionary = query.call("query", witness, true, -1.0)
	expect(str(invalid.get("status", "")) == "INVALID_INPUT" and not bool(invalid.get("ok", false)), "negative tolerance refusal failed")
	print("BARYCENTRIC_HEADLESS total=%d checked=%d accepted=%d degenerate=%d failures=%d" % [total, checked, accepted, degenerate, failures])
	quit(0 if failures == 0 else 1)
