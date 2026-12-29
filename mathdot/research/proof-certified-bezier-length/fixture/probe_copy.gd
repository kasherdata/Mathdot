extends SceneTree
const Maker = preload("res://curve_copy.gd")
var failures := 0
var checks := 0
var rows: Array[Dictionary] = []
func _initialize() -> void:
	call_deferred("_run")
func need(ok: bool,label: String) -> void:
	checks+=1
	if not ok:
		failures+=1
		push_error("CURVE_COPY "+label)
func snapshot(c: Curve3D) -> Dictionary:
	var pts: Array[Dictionary] = []
	for i in range(c.point_count):
		pts.append({"pos":c.get_point_position(i),"in":c.get_point_in(i),"out":c.get_point_out(i),"tilt":c.get_point_tilt(i)})
	return {"points":pts,"closed":c.closed,"up":c.up_vector_enabled,"interval":c.bake_interval}
func make(p: Array) -> Curve3D:
	var c:=Curve3D.new()
	c.bake_interval=0.2
	c.add_point(p[0],Vector3(0,-0.1,0),p[1]-p[0])
	c.add_point(p[3],p[2]-p[3],Vector3(0,0.1,0))
	c.set_point_tilt(0,0.2)
	c.set_point_tilt(1,-0.1)
	return c
func frame_ok(t: Transform3D) -> bool:
	return t.is_finite() and absf(t.basis.determinant()-1.0)<0.002
func inspect(source: Curve3D,label: String,oracle: float,tol: float) -> Dictionary:
	var before:=snapshot(source)
	var old_baked:=source.get_baked_length()
	var result: Dictionary=Maker.create_copy(source)
	need(snapshot(source)==before,label+" source immutable")
	need(result.ok,label+" admitted: "+str(result.get("reason","")))
	if not result.ok:
		rows.append({"label":label,"reason":result.reason})
		return result
	var copy: Curve3D=result.curve
	need(copy!=source and copy.closed==source.closed and copy.up_vector_enabled==source.up_vector_enabled and copy.bake_interval==source.bake_interval,label+" independent resource and topology")
	need(absf(copy.get_baked_length()-oracle)<=tol,label+" native true arc length")
	need(copy.get_baked_points().size()==result.baked_points and result.baked_points<=16384,label+" native bounded cache")
	var mapping: Array=result.parameter_map
	var previous_segment: int=-1
	var previous_t:=1.0
	var max_position_error:=0.0
	var min_direction_dot:=1.0
	for m in mapping:
		var a: int=m.source_segment
		var t0: float=m.t0
		var t1: float=m.t1
		var b: int=m.copy_segment
		if a!=previous_segment:
			need(a==previous_segment+1 and previous_t==1.0 and t0==0.0,label+" source segment order")
		else:
			need(t0==previous_t,label+" exact parameter partition")
		previous_segment=a
		previous_t=t1
		need(absf(copy.get_point_tilt(b)-lerpf(source.get_point_tilt(a),source.get_point_tilt((a+1)%source.point_count),t0))<1e-6,label+" knot tilt")
		if t0==0.0:
			need(copy.get_point_position(b)==source.get_point_position(a),label+" original authored knot")
		for u in [0.0,0.13,0.37,0.5,0.89,1.0]:
			var p:=source.sample(a,lerpf(t0,t1,u))
			var q:=copy.sample(b,u)
			var e:=p.distance_to(q)
			max_position_error=maxf(max_position_error,e)
			need(e<0.00015,label+" native shape sample")
		var a0:=source.sample(a,lerpf(t0,t1,0.49))
		var a1:=source.sample(a,lerpf(t0,t1,0.51))
		var b0:=copy.sample(b,0.49)
		var b1:=copy.sample(b,0.51)
		if (a1-a0).length()>0.000001 and (b1-b0).length()>0.000001:
			var align: float=(a1-a0).normalized().dot((b1-b0).normalized())
			min_direction_dot=minf(min_direction_dot,align)
			need(align>0.995,label+" independent native tangent direction")
	need(previous_segment==(source.point_count-1 if source.closed else source.point_count-2) and previous_t==1.0,label+" complete source partition")
	if not source.closed:
		need(copy.get_point_in(0)==source.get_point_in(0) and copy.get_point_out(copy.point_count-1)==source.get_point_out(source.point_count-1),label+" unused handles preserved")
		need(copy.get_point_position(copy.point_count-1)==source.get_point_position(source.point_count-1),label+" end knot")
	var path:=Path3D.new()
	path.curve=copy
	root.add_child(path)
	var follower:=PathFollow3D.new()
	follower.loop=false
	follower.rotation_mode=PathFollow3D.ROTATION_ORIENTED
	follower.cubic_interp=false
	path.add_child(follower)
	var length:=copy.get_baked_length()
	for j in range(65):
		var offset:=length*float(j)/64.0
		follower.progress=offset
		need(follower.position.distance_to(copy.sample_baked(offset,false))<0.00015 and frame_ok(follower.transform),label+" actual follower linear")
		follower.cubic_interp=true
		follower.progress=0.0 if offset>0.0 else length
		follower.progress=offset
		need(follower.position.distance_to(copy.sample_baked(offset,true))<0.00015 and frame_ok(follower.transform),label+" actual follower cubic")
		follower.cubic_interp=false
	if copy.closed:
		follower.loop=true
		follower.progress=length+0.1
		need(follower.position.distance_to(copy.sample_baked(0.1,false))<0.00015,label+" loop wrap")
	path.free()
	need(snapshot(source)==before and source.get_baked_length()==old_baked,label+" unchanged source after follower use")
	rows.append({"label":label,"original_baked_length":old_baked,"copy_length":length,"copy_points":copy.point_count,"control_deviation":result.max_control_deviation,"native_shape_error":max_position_error,"min_direction_dot":min_direction_dot})
	return result
func refuse(c: Curve3D,label: String,cap: int=16384) -> void:
	var before:=snapshot(c)
	var q: Dictionary=Maker.create_copy(c,0.001,cap)
	need(not q.ok and not q.has("curve") and snapshot(c)==before,label+" refuse without mutation")
	rows.append({"label":label,"reason":q.get("reason","unexpected_accept")})
func _run() -> void:
	var straight:=make([Vector3.ZERO,Vector3(1,0,0),Vector3(2,0,0),Vector3(3,0,0)])
	inspect(straight,"straight",3.0,0.00001)
	inspect(make([Vector3.ZERO,Vector3(1024,10,0)/1024.0,Vector3(2048,-10,0)/1024.0,Vector3(3,0,0)]),"near_straight",3.000028611638,0.0011)
	var close:=make([Vector3.ZERO,Vector3(7643,3781,781)/1024.0,Vector3(-7643,3781,-781)/1024.0,Vector3(16,0,0)/1024.0])
	var repaired:=inspect(close,"close_endpoint",10.980887140171479,0.0011)
	inspect(make([Vector3.ZERO,Vector3(8148,2412,620)/1024.0,Vector3(-8148,2412,-620)/1024.0,Vector3.ZERO]),"coincident_endpoint",10.306956534513517,0.0011)
	var closed:=Curve3D.new()
	var k:=0.5522847498
	closed.add_point(Vector3(1,0,0),Vector3(0,0,-k),Vector3(0,0,k))
	closed.add_point(Vector3(0,0,1),Vector3(k,0,0),Vector3(-k,0,0))
	closed.add_point(Vector3(-1,0,0),Vector3(0,0,k),Vector3(0,0,-k))
	closed.add_point(Vector3(0,0,-1),Vector3(-k,0,0),Vector3(k,0,0))
	closed.closed=true
	inspect(closed,"closed_circle",6.28406679,0.0042)
	refuse(close,"leaf_budget",16)
	var invalid:=make([Vector3.ZERO,Vector3(1,0,0),Vector3(2,0,0),Vector3(3,0,0)])
	invalid.set_point_in(0,Vector3(INF,0,0))
	refuse(invalid,"unused_nonfinite_handle")
	refuse(make([Vector3.ZERO,Vector3(INF,0,0),Vector3(2,0,0),Vector3(3,0,0)]),"nonfinite_handle")
	refuse(make([Vector3.ZERO,Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]),"constant_duplicate")
	refuse(make([Vector3.ZERO,Vector3(1,0,0),Vector3(1,0,0),Vector3.ZERO]),"stationary_cusp")
	var huge:=make([Vector3.ZERO,Vector3(333,0,0),Vector3(667,0,0),Vector3(1000,0,0)])
	huge.bake_interval=0.01
	refuse(huge,"depth_budget")
	var outside:=make([Vector3(5000,0,0),Vector3(5001,0,0),Vector3(5002,0,0),Vector3(5003,0,0)])
	refuse(outside,"outside_local_range")
	if repaired.ok:
		var copy: Curve3D=repaired.curve
		var copy_before:=snapshot(copy)
		var source_before:=snapshot(close)
		var path: String="user://mathdot_curve_copy_"+str(Time.get_ticks_usec())+".tres"
		need(not FileAccess.file_exists(path),"isolated serialization path")
		if not FileAccess.file_exists(path):
			var err:=ResourceSaver.save(copy,path)
			need(err==OK,"save ordinary resource")
			if err==OK:
				var restored:=ResourceLoader.load(path,"Curve3D",ResourceLoader.CACHE_MODE_IGNORE) as Curve3D
				need(restored!=null,"load ordinary resource")
				if restored!=null:
					need(snapshot(restored)==copy_before and restored.get_baked_points()==copy.get_baked_points() and restored.get_baked_length()==copy.get_baked_length(),"native copy serialization parity")
			if FileAccess.file_exists(path):
				need(DirAccess.remove_absolute(ProjectSettings.globalize_path(path))==OK,"remove only fixture output")
		# Explicit edit of returned copy cannot mutate source.
		copy.set_point_position(0,Vector3(1,2,3))
		need(snapshot(close)==source_before,"copy mutation cannot affect source")
	print("NATIVE_CURVE_COPY="+JSON.stringify({"ok":failures==0,"checks":checks,"failures":failures,"rows":rows}))
	quit(0 if failures==0 else 1)
