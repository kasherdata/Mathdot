extends SceneTree
func angle(q: Quaternion) -> float:
	return rad_to_deg(2.0 * atan2(q.get_axis().length() * sin(q.get_angle() * 0.5), abs(q.w))) if q.get_angle() > 0.000001 else 0.0

func rot(eased: bool) -> Dictionary:
	var a = Animation.new()
	a.length = 1.0
	var t = a.add_track(Animation.TYPE_ROTATION_3D)
	a.track_set_path(t, NodePath("Skeleton3D:bone"))
	for i in 3:
		a.rotation_track_insert_key(t, 0.5 * i, Quaternion(Vector3.UP, deg_to_rad(30.0 * i)))
	if eased:
		a.track_set_key_transition(t, 0, 2.0)
	var before = a.rotation_track_interpolate(t, 0.5)
	var old_count = a.track_get_key_count(t)
	a.optimize(0.01, 0.01, 3)
	var after = a.rotation_track_interpolate(t, 0.5)
	return {"before_deg": rad_to_deg(before.get_angle()), "after_deg":rad_to_deg(after.get_angle()), "error_deg":rad_to_deg(before.angle_to(after)), "keys_before":old_count,"keys_after":a.track_get_key_count(t)}

func pos(eased: bool) -> Dictionary:
	var a = Animation.new()
	a.length = 1.0
	var t = a.add_track(Animation.TYPE_POSITION_3D)
	a.track_set_path(t, NodePath("Skeleton3D:bone"))
	for i in 3:
		a.position_track_insert_key(t, 0.5 * i, Vector3(float(i), 0, 0))
	if eased:
		a.track_set_key_transition(t, 0, 2.0)
	var before = a.position_track_interpolate(t, 0.5)
	a.optimize(0.01, 0.01, 3)
	var after = a.position_track_interpolate(t, 0.5)
	return {"before": before.x, "after": after.x, "error": before.distance_to(after),"keys_after":a.track_get_key_count(t)}

func seam(wrap: bool, endpoints: bool) -> Dictionary:
	var a = Animation.new()
	a.length = 1.0
	a.loop_mode = Animation.LOOP_LINEAR
	var t = a.add_track(Animation.TYPE_POSITION_3D)
	a.track_set_path(t, NodePath("Skeleton3D:bone"))
	a.track_set_interpolation_loop_wrap(t, wrap)
	if endpoints:
		a.position_track_insert_key(t,0.0,Vector3(0.5,0,0))
	a.position_track_insert_key(t,0.25,Vector3(0,0,0))
	a.position_track_insert_key(t,0.75,Vector3(1,0,0))
	if endpoints:
		a.position_track_insert_key(t,1.0,Vector3(0.5,0,0))
	var times = [0.0,0.125,0.375,0.5,0.625,0.875,0.999]
	var before = []
	for x in times:
		before.append(a.position_track_interpolate(t,x).x)
	a.compress(8192,120,4.0)
	var after = []
	var max_error = 0.0
	for i in times.size():
		after.append(a.position_track_interpolate(t,times[i]).x)
		max_error = max(max_error,abs(after[i]-before[i]))
	return {"times":times,"before":before,"after":after,"max_error":max_error,"compressed":a.track_is_compressed(t)}

func curvature() -> Dictionary:
	var a = Animation.new()
	a.length = 1.0
	var t = a.add_track(Animation.TYPE_ROTATION_3D)
	a.track_set_path(t,NodePath("Skeleton3D:bone"))
	var angles = [0.0,29.0,139.0,168.0]
	var keys = []
	for i in angles.size():
		var q = Quaternion(Vector3(0,0,1),deg_to_rad(angles[i]))
		if i == 1 or i == 2:
			var c = cos(0.0098/2.0)
			var s = sin(0.0098/2.0)
			q = Quaternion(q.x*c+s,q.y*c,q.z*c,q.w*c).normalized()
		a.rotation_track_insert_key(t,angles[i]/168.0,q)
		keys.append(q)
	var mid = (29.0+139.0)/336.0
	var oldmid = a.rotation_track_interpolate(t,mid)
	var orig = []
	for i in range(1001):
		orig.append(a.rotation_track_interpolate(t,i/1000.0))
	a.optimize(0.01,0.01,3)
	var max_error = 0.0
	var max_t = 0.0
	var removed_max = 0.0
	for x in [1,2]:
		removed_max = max(removed_max,keys[x].angle_to(a.rotation_track_interpolate(t,angles[x]/168.0)))
	for i in range(1001):
		var e = orig[i].angle_to(a.rotation_track_interpolate(t,i/1000.0))
		if e > max_error:
			max_error=e
			max_t=i/1000.0
	return {"keys_after":a.track_get_key_count(t),"max_removed_key_error_rad":removed_max,"mid_error_rad":oldmid.angle_to(a.rotation_track_interpolate(t,mid)),"dense_max_error_rad":max_error,"dense_max_t":max_t}

func _initialize():
	print("ANIMATION_WITNESS ",JSON.stringify({"curvature":curvature(),"rot_linear":rot(false),"rot_eased":rot(true),"pos_linear":pos(false),"pos_eased":pos(true),"seam_wrap":seam(true,false),"seam_clamp":seam(false,false),"seam_endpoints":seam(true,true)}))
	quit(0)
