extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var body := StaticBody3D.new()
	root.add_child(body)
	var shape:=SphereShape3D.new()
	shape.radius=.001
	var r:float=shape.radius
	var col:=CollisionShape3D.new()
	col.shape=shape
	body.add_child(col)
	await physics_frame
	await physics_frame
	var cases=[
		["inside",Vector3(-r/2,0,0),Vector3(2*r,0,0)],
		["boundary",Vector3(-r,0,0),Vector3(2*r,0,0)],
		["endpoint",Vector3(-2*r,0,0),Vector3(-r,0,0)],
		["before",Vector3(-2*r,0,0),Vector3(-1.1*r,0,0)],
		["tangent",Vector3(-2*r,r,0),Vector3(2*r,r,0)],
		["zero_length",Vector3(-2*r,0,0),Vector3(-2*r,0,0)]
	]
	var fails:=0
	for c in cases:
		var direct:=Geometry3D.segment_intersects_sphere(c[1],c[2],Vector3.ZERO,r)
		var q:=PhysicsRayQueryParameters3D.create(c[1],c[2])
		q.hit_from_inside=false
		var ray:=root.world_3d.direct_space_state.intersect_ray(q)
		print(JSON.stringify({"case":c[0],"direct":str(direct),"physics":str(ray)}))
		var expected_direct:bool=c[0] in ["inside","boundary"]
		var expected_ray:bool=c[0]=="boundary"
		if (not direct.is_empty())!=expected_direct or (not ray.is_empty())!=expected_ray:
			printerr("Legacy policy changed ",c[0]); fails+=1
		if expected_direct and not direct.is_empty() and (direct[0]!=Vector3.ZERO or direct[1]!=Vector3.ZERO):
			printerr("Legacy point/normal changed ",c[0]); fails+=1
		if expected_ray and not ray.is_empty() and (ray.position!=Vector3.ZERO or ray.normal!=Vector3.ZERO):
			printerr("Legacy ray changed ",c[0]); fails+=1
	print("POLICY_FAILURES=",fails)
	quit(1 if fails else 0)
