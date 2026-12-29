extends SceneTree
# Actual Curve3D public API, fixed synthetic source witness only.
var failures := 0
var rows: Array[Dictionary] = []
func _initialize() -> void:
	call_deferred("_run")
func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error("CURVE3D_WITNESS " + label)
func case_run(label: String, p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, expected: float, oracle: float) -> void:
	var curve := Curve3D.new()
	curve.bake_interval = 0.2
	curve.up_vector_enabled = false
	curve.add_point(p0, Vector3.ZERO, p1-p0)
	curve.add_point(p3, p2-p3, Vector3.ZERO)
	var native := curve.get_baked_length()
	var points := curve.get_baked_points()
	var midpoint := curve.sample(0, 0.5)
	check(is_finite(native) and midpoint.is_finite(), label + " finite")
	check(absf(native-expected) < 0.00001, label + " source-bake prediction")
	if label == "straight":
		check(absf(native-oracle) < 0.00001 and points.size() > 2, label + " positive control")
	else:
		check(points.size() == 2 and absf(native-oracle)>1.0, label + " collapsed path")
		check(midpoint.distance_to(p0) > 0.1, label + " actual curved segment")
	rows.append({"case": label, "baked_length": native, "baked_point_count": points.size(), "independent_oracle_length": oracle, "sample_midpoint": [midpoint.x, midpoint.y, midpoint.z]})
func _run() -> void:
	case_run("straight", Vector3.ZERO, Vector3(1,0,0), Vector3(2,0,0), Vector3(3,0,0), 3.0, 3.0)
	case_run("close_endpoint", Vector3.ZERO, Vector3(7643,3781,781)/1024.0, Vector3(-7643,3781,-781)/1024.0, Vector3(16,0,0)/1024.0, 0.015625, 10.980887140171479)
	case_run("coincident_endpoint", Vector3.ZERO, Vector3(8148,2412,620)/1024.0, Vector3(-8148,2412,-620)/1024.0, Vector3.ZERO, 0.0, 10.306956534513517)
	print("NATIVE_CURVE3D_LENGTH_WITNESS=" + JSON.stringify({"source_prediction_ok":failures==0,"failures":failures,"rows":rows}))
	quit(0 if failures==0 else 1)
