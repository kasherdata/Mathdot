extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var body := StaticBody3D.new()
	root.add_child(body)
	var shape := CapsuleShape3D.new()
	var col := CollisionShape3D.new()
	col.shape=shape
	body.add_child(col)
	var cases = [
		["cross", 1.0, 1e-6, 8e-6, 0.0],
		["near_contact", 1.0, 1e-6, 8e-6, 0.5e-6],
		["far_control", 1.0, 1e-6, 8e-6, 3e-6],
		["ordinary_contact", 1.0, 1e-6, 1e-3, 0.5e-6],
		["parallel_contact", 1.0, 1e-6, 0.0, 0.5e-6],
		["scaled_cross", 1000000.0, 1.0, 8e-6, 0.0],
		["scaled_near_contact", 1000000.0, 1.0, 8e-6, 0.5],
		["scaled_far_control", 1000000.0, 1.0, 8e-6, 3.0],
		["scaled_ordinary_contact", 1000000.0, 1.0, 1e-3, 0.5],
		["scaled_parallel_contact", 1000000.0, 1.0, 0.0, 0.5],
		["ordinary_character", 1.0, 0.3, 8e-6, 0.2]
	]
	for c in cases:
		var length: float=c[1]
		var radius:float=c[2]
		var angle:float=c[3]
		var sep:float=c[4]
		shape.radius=radius
		shape.height=length+2*radius
		var query_shape := CapsuleShape3D.new()
		query_shape.radius=radius
		query_shape.height=length+2*radius
		var tr:=Transform3D(Basis(Vector3(0,0,1),angle),Vector3(0,0,sep))
		var u:=Vector3(0,length/2,0)
		var v:=tr.basis*u
		var points:=Geometry3D.get_closest_points_between_segments(u,-u,tr.origin+v,tr.origin-v)
		await physics_frame
		await physics_frame
		var query:=PhysicsShapeQueryParameters3D.new()
		query.shape=query_shape
		query.transform=tr
		query.margin=0.0
		var space:=root.world_3d.direct_space_state
		var hits:=space.intersect_shape(query)
		var contacts:=space.collide_shape(query)
		var rest:=space.get_rest_info(query)
		print(JSON.stringify({"case":c[0],"radius":shape.radius,"height":shape.height,"axis_distance":points[0].distance_to(points[1]),"oracle_axis_distance":abs(sep),"oracle_overlap":abs(sep)<2*radius,"hits":hits.size(),"contacts":str(contacts),"rest":str(rest)}))
	quit()
