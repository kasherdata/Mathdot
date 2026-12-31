extends SceneTree
func qerr(a: Quaternion,b: Quaternion) -> float:
	var d = a.inverse()*b
	return 2.0*atan2(Vector3(d.x,d.y,d.z).length(),abs(d.w))
func get_metrics() -> Dictionary:
	return {"tracks":0,"keys_before":0,"keys_after":0,"key_checks":0,"interior_checks":0,"tracks_over_key_tolerance":0,"tracks_over_interior_tolerance":0,"tracks_only_interior_violation":0,"max_key_rad":0.0,"max_interior_rad":0.0,"sum_key_sq":0.0,"sum_interior_sq":0.0}
func _initialize():
	var rows = JSON.parse_string(FileAccess.get_file_as_string("res://private_tracks.json"))
	var bins = []
	for i in 5: bins.append(get_metrics())
	var skipped = 0
	var total = get_metrics()
	for row in rows:
		var ts = row.times
		var qs = row.quaternions
		if ts[-1] < .001:
			skipped += 1
			continue
		var a = Animation.new()
		a.length=ts[-1]
		var t=a.add_track(Animation.TYPE_ROTATION_3D)
		a.track_set_path(t,NodePath("Skeleton3D:bone"))
		for i in ts.size():
			var q=qs[i]
			a.rotation_track_insert_key(t,ts[i],Quaternion(q[0],q[1],q[2],q[3]).normalized())
		if a.track_get_key_count(t)!=ts.size():
			skipped+=1
			continue
		var b=a.duplicate()
		b.optimize(.01,.01,3)
		var key_max=0.0
		var int_max=0.0
		var key_sq=0.0
		var int_sq=0.0
		for i in ts.size():
			var e=qerr(a.rotation_track_interpolate(t,ts[i]),b.rotation_track_interpolate(t,ts[i]))
			key_max=max(key_max,e)
			key_sq+=e*e
			if i+1<ts.size():
				for frac in [0.125,.25,.375,.5,.625,.75,.875]:
					var sec=lerp(float(ts[i]),float(ts[i+1]),float(frac))
					e=qerr(a.rotation_track_interpolate(t,sec),b.rotation_track_interpolate(t,sec))
					int_max=max(int_max,e)
					int_sq+=e*e
		for m in [bins[int(row.bin)],total]:
			m.tracks+=1
			m.keys_before+=ts.size()
			m.keys_after+=b.track_get_key_count(t)
			m.key_checks+=ts.size()
			m.interior_checks+=7*(ts.size()-1)
			m.tracks_over_key_tolerance+=int(key_max>0.010001)
			m.tracks_over_interior_tolerance+=int(int_max>0.010001)
			m.tracks_only_interior_violation+=int(key_max<=0.010001 and int_max>0.010001)
			m.max_key_rad=max(m.max_key_rad,key_max)
			m.max_interior_rad=max(m.max_interior_rad,int_max)
			m.sum_key_sq+=key_sq
			m.sum_interior_sq+=int_sq
	var result={"bins":bins,"total":total,"skipped":skipped,"tolerance_rad":0.01,"comparison_slack_rad":0.000001,"interior_samples_per_segment":7}
	for m in bins+[total]:
		m.key_rms_rad=sqrt(m.sum_key_sq/max(1,m.key_checks))
		m.interior_rms_rad=sqrt(m.sum_interior_sq/max(1,m.interior_checks))
		m.erase("sum_key_sq")
		m.erase("sum_interior_sq")
	print("NATIVE_ROTATION_CORPUS ",JSON.stringify(result))
	var f=FileAccess.open("res://native_anonymous_results.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(result,"  "))
	f.close()
	quit()
