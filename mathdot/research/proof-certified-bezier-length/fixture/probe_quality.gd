extends SceneTree
const OPT := "mathdot_quality_bake_enabled"
const ERROR := "mathdot_quality_error_per_segment"
const STATUS := "get_mathdot_quality_bake_status"
var failures := 0
var checks := 0
var rows: Array[Dictionary] = []
func _initialize() -> void:
	call_deferred("_run")
func need(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error("QUALITY_BAKE " + label)
func make_curve(p: Array) -> Curve3D:
	var c := Curve3D.new()
	c.bake_interval = 0.2
	c.add_point(p[0], Vector3.ZERO, p[1]-p[0])
	c.add_point(p[3], p[2]-p[3], Vector3.ZERO)
	c.set_point_tilt(0, 0.1)
	c.set_point_tilt(1, -0.15)
	return c
func ref_polyline(points: PackedVector3Array, offset: float) -> Vector3:
	var remaining := offset
	for i in range(points.size()-1):
		var d := points[i].distance_to(points[i+1])
		if remaining <= d:
			return points[i].lerp(points[i+1], clampf(remaining/d, 0.0, 1.0))
		remaining -= d
	return points[-1]
func frame_ok(t: Transform3D) -> bool:
	return t.is_finite() and absf(t.basis.determinant()-1.0)<0.001 and absf(t.basis.x.length()-1.0)<0.001 and absf(t.basis.y.length()-1.0)<0.001 and absf(t.basis.z.length()-1.0)<0.001 and absf(t.basis.x.dot(t.basis.y))<0.001 and absf(t.basis.y.dot(t.basis.z))<0.001
func inspect_path(c: Curve3D, label: String, oracle: float, oracle_tol: float) -> void:
	var legacy := c.get_baked_points()
	var legacy_length := c.get_baked_length()
	need(c.call(STATUS) == 0 and c.get(OPT) == false, label+" default off")
	c.set(OPT, true)
	var status: int = c.call(STATUS)
	need(status == 1, label+" ready")
	if status != 1:
		rows.append({"label":label,"status":status,"legacy_length":legacy_length})
		return
	var points := c.get_baked_points()
	var length := c.get_baked_length()
	need(points.size()>=2 and points.size()<=16384, label+" point cap")
	if points.size()<2:
		return
	var sum := 0.0
	var max_chord := 0.0
	for i in range(points.size()-1):
		var d := points[i].distance_to(points[i+1])
		need(d>0.0 and d<=c.bake_interval*1.00002, label+" adjacent chord "+str(i))
		sum += d
		max_chord = maxf(max_chord,d)
	need(absf(sum-length)<0.0001, label+" same cumulative chord semantics")
	need(absf(length-oracle)<=oracle_tol, label+" independent arc length")
	need(c.sample_baked(0.0).distance_to(points[0])<0.00001 and c.sample_baked(length).distance_to(points[-1])<0.00001, label+" endpoints")
	var path := Path3D.new()
	path.curve = c
	root.add_child(path)
	var follow := PathFollow3D.new()
	follow.loop = false
	follow.rotation_mode = PathFollow3D.ROTATION_ORIENTED
	follow.cubic_interp = false
	follow.tilt_enabled = true
	path.add_child(follow)
	var max_reference_error := 0.0
	var min_forward_dot := 1.0
	for i in range(101):
		var offset := length*float(i)/100.0
		var actual := c.sample_baked(offset,false)
		var expected := ref_polyline(points,offset)
		var e := actual.distance_to(expected)
		max_reference_error = maxf(max_reference_error,e)
		need(e<0.00015, label+" independent offset "+str(i))
		var posture := c.sample_baked_with_rotation(offset,false,true)
		need(frame_ok(posture),label+" posture "+str(i))
		if i>0 and i<100:
			var delta := c.sample_baked(offset+0.0005,false)-c.sample_baked(offset-0.0005,false)
			if delta.length()>0.0001:
				var align := (-posture.basis.z).dot(delta.normalized())
				min_forward_dot = minf(min_forward_dot,align)
				need(align>0.5,label+" forward direction "+str(i))
		follow.progress = offset
		need(follow.position.distance_to(actual)<0.00015 and frame_ok(follow.transform),label+" follower "+str(i))
		var cubic_pos := c.sample_baked(offset,true)
		need(cubic_pos.is_finite(),label+" cubic finite "+str(i))
		follow.cubic_interp = true
		follow.progress = 0.0 if offset > 0.0 else length
		follow.progress = offset
		need(follow.position.distance_to(cubic_pos)<0.00015,label+" cubic follower "+str(i))
		follow.cubic_interp = false
	if c.closed:
		follow.loop = true
		follow.progress = length+0.1
		need(follow.position.distance_to(c.sample_baked(0.1,false))<0.00015,label+" loop wrap")
	path.free()
	rows.append({"label":label,"status":status,"legacy_length":legacy_length,"legacy_points":legacy.size(),"quality_length":length,"quality_points":points.size(),"oracle":oracle,"max_chord":max_chord,"max_reference_error":max_reference_error,"min_forward_dot":min_forward_dot})
	c.set(OPT,false)
	need(c.call(STATUS)==0 and c.get_baked_points()==legacy and c.get_baked_length()==legacy_length,label+" exact toggle default parity")
func refuse(c: Curve3D, wanted: int, label: String) -> void:
	c.set(OPT,true)
	var status: int = c.call(STATUS)
	need(status==wanted and c.get_baked_length()==0.0 and c.get_baked_points().is_empty(),label+" explicit empty refusal")
	rows.append({"label":label,"status":status})
func _run() -> void:
	var probe := Curve3D.new()
	if not probe.has_method(STATUS):
		push_error("Quality review engine required")
		quit(2)
		return
	need(probe.get(OPT)==false and absf(float(probe.get(ERROR))-0.001)<1e-8,"property defaults")
	inspect_path(make_curve([Vector3.ZERO,Vector3(1,0,0),Vector3(2,0,0),Vector3(3,0,0)]),"straight",3.0,0.00001)
	inspect_path(make_curve([Vector3.ZERO,Vector3(1024,10,0)/1024.0,Vector3(2048,-10,0)/1024.0,Vector3(3,0,0)]),"near_straight",3.000028611638,0.0011)
	inspect_path(make_curve([Vector3.ZERO,Vector3(7643,3781,781)/1024.0,Vector3(-7643,3781,-781)/1024.0,Vector3(16,0,0)/1024.0]),"close_endpoint",10.980887140171479,0.0011)
	inspect_path(make_curve([Vector3.ZERO,Vector3(8148,2412,620)/1024.0,Vector3(-8148,2412,-620)/1024.0,Vector3.ZERO]),"coincident_endpoint",10.306956534513517,0.0011)
	var closed := Curve3D.new()
	var k := 0.5522847498
	closed.add_point(Vector3(1,0,0),Vector3(0,0,-k),Vector3(0,0,k))
	closed.add_point(Vector3(0,0,1),Vector3(k,0,0),Vector3(-k,0,0))
	closed.add_point(Vector3(-1,0,0),Vector3(0,0,k),Vector3(0,0,-k))
	closed.add_point(Vector3(0,0,-1),Vector3(-k,0,0),Vector3(k,0,0))
	closed.closed = true
	inspect_path(closed,"closed_circle",6.28406679,0.0042)
	var invalid := make_curve([Vector3.ZERO,Vector3(INF,0,0),Vector3(2,0,0),Vector3(3,0,0)])
	refuse(invalid,3,"inf_handle")
	refuse(make_curve([Vector3.ZERO,Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]),5,"constant_duplicate")
	refuse(make_curve([Vector3.ZERO,Vector3(1,0,0),Vector3(1,0,0),Vector3.ZERO]),5,"stationary_cusp")
	var huge := make_curve([Vector3.ZERO,Vector3(333,0,0),Vector3(667,0,0),Vector3(1000,0,0)])
	huge.bake_interval = 0.01
	refuse(huge,4,"depth_budget")
	var trivial := Curve3D.new()
	trivial.set(OPT,true)
	need(trivial.call(STATUS)==2 and trivial.get_baked_points().is_empty(),"empty trivial")
	trivial.add_point(Vector3(1,2,3))
	need(trivial.call(STATUS)==2 and trivial.get_baked_points().size()==1,"one point trivial")
	# Dirty cache rebuild and precision status recovery.
	var changed := make_curve([Vector3.ZERO,Vector3(1,0,0),Vector3(2,0,0),Vector3(3,0,0)])
	changed.set(OPT,true)
	need(changed.call(STATUS)==1,"dirty initial")
	changed.set_point_out(0,Vector3(INF,0,0))
	need(changed.call(STATUS)==3 and changed.get_baked_points().is_empty(),"dirty refusal")
	changed.set_point_out(0,Vector3(1,0,0))
	need(changed.call(STATUS)==1 and absf(changed.get_baked_length()-3.0)<0.00001,"dirty recovery")
	print("NATIVE_QUALITY_CURVE3D="+JSON.stringify({"ok":failures==0,"checks":checks,"failures":failures,"rows":rows}))
	quit(0 if failures==0 else 1)
