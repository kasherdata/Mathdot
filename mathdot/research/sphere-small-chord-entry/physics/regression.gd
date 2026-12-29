extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var body := StaticBody3D.new()
	root.add_child(body)
	var shape := SphereShape3D.new()
	var col := CollisionShape3D.new()
	col.shape=shape
	body.add_child(col)
	var cases = [
		["small_center",0.001,0.0,false],
		["small_partial",0.001,0.0,true],
		["small_offcenter",0.001,0.5,false],
		["small_off_partial",0.001,0.5,true],
		["normal_center",1.0,0.0,false],
		["normal_offcenter",1.0,0.5,false],
		["normal_graze",1.0,0.999999,false],
		["normal_graze_partial",1.0,0.999999,true],
		["small_far",0.001,1.2,false],
		["normal_far",1.0,1.2,false],
		["normal_tangent",1.0,1.0,false],
		["medium_center",0.01,0.0,false],
	]
	var fails:=0
	for c in cases:
		shape.radius=c[1]
		var radius:float=shape.radius
		var h:float=radius*c[2]
		var from:=Vector3(-2*radius,h,0)
		var chord:=sqrt(maxf(0.0,radius*radius-from.y*from.y))
		var to:=Vector3(-.5*chord if c[3] else 2*radius,from.y,0)
		var expect:=from.y<radius and chord>0
		var x:float=-chord
		var direct:=Geometry3D.segment_intersects_sphere(from,to,Vector3.ZERO,radius)
		await physics_frame
		await physics_frame
		var q:=PhysicsRayQueryParameters3D.create(from,to)
		q.hit_from_inside=false
		var hit:=root.world_3d.direct_space_state.intersect_ray(q)
		print(JSON.stringify({"case":c[0],"radius":radius,"b":from.y,"expected_hit":expect,"expected_x":x,"direct":str(direct),"physics":str(hit)}))
		if (not direct.is_empty())!=expect or (not hit.is_empty())!=expect:
			printerr("Hit-state mismatch ",c[0]); fails+=1
		elif expect:
			var pos_expected:=Vector3(x,from.y,0)
			var normal_expected:=pos_expected/radius
			if direct[0].distance_to(pos_expected)>radius*1e-4 or direct[1].distance_to(normal_expected)>1e-4:
				printerr("Direct point/normal mismatch ",c[0]); fails+=1
			if (hit.position as Vector3).distance_to(pos_expected)>radius*1e-4 or (hit.normal as Vector3).distance_to(normal_expected)>1e-4:
				printerr("Native ray point/normal mismatch ",c[0]); fails+=1
	print("REGRESSION_FAILURES=",fails)
	quit(1 if fails else 0)
