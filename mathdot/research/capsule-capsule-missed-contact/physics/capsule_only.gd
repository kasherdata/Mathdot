extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var fails:=0
	var body:=StaticBody3D.new()
	root.add_child(body)
	var shape:=CapsuleShape3D.new()
	var col:=CollisionShape3D.new()
	col.shape=shape
	body.add_child(col)
	var cases=[
		["cross",1.0,1e-6,8e-6,0.0,0.0],
		["near_contact",1.0,1e-6,8e-6,0.5e-6,0.0],
		["far_control",1.0,1e-6,8e-6,3e-6,0.0],
		["ordinary_contact",1.0,1e-6,1e-3,0.5e-6,0.0],
		["parallel_contact",1.0,1e-6,0.0,0.5e-6,0.0],
		["scaled_cross",1000000.0,1.0,8e-6,0.0,0.0],
		["scaled_near_contact",1000000.0,1.0,8e-6,0.5,0.0],
		["scaled_far_control",1000000.0,1.0,8e-6,3.0,0.0],
		["scaled_ordinary_contact",1000000.0,1.0,1e-3,0.5,0.0],
		["scaled_ordinary_cross",1000000.0,1.0,1e-3,0.0,0.0],
		["scaled_parallel_contact",1000000.0,1.0,0.0,0.5,0.0],
		["ordinary_character",1.0,0.3,8e-6,0.2,0.0],
		["scaled_margin_hit",1000000.0,1.0,8e-6,2.5,0.75],
		["scaled_margin_miss",1000000.0,1.0,8e-6,2.5,0.2],
		["ordinary_miss",1000000.0,1.0,1e-3,3.0,0.0]
	]
	for c in cases:
		var length:float=c[1]
		var radius:float=c[2]
		var angle:float=c[3]
		var sep:float=c[4]
		var margin:float=c[5]
		shape.radius=radius
		shape.height=length+2*radius
		var query_shape:=CapsuleShape3D.new()
		query_shape.radius=radius
		query_shape.height=length+2*radius
		var tr:=Transform3D(Basis(Vector3(0,0,1),angle),Vector3(0,0,sep))
		var u:=Vector3(0,length/2,0)
		var v:=tr.basis*u
		var points:=Geometry3D.get_closest_points_between_segments(u,-u,tr.origin+v,tr.origin-v)
		var public_distance:float=points[0].distance_to(points[1])
		var public_expected:float=Vector3(v.x,0,sep).length() if angle>0 and angle<1e-5 else absf(sep)
		await physics_frame
		await physics_frame
		var query:=PhysicsShapeQueryParameters3D.new()
		query.shape=query_shape
		query.transform=tr
		query.margin=margin
		var space:=root.world_3d.direct_space_state
		var hits:=space.intersect_shape(query)
		var contacts:=space.collide_shape(query)
		var rest:=space.get_rest_info(query)
		var expected:bool=absf(sep)<2*radius+margin
		var state_ok:bool=(hits.size()>0)==expected and (contacts.size()>0)==expected
		if not state_ok:
			printerr("Contact mismatch ",c[0]);fails+=1
		if absf(public_distance-public_expected)>maxf(1e-9,radius*1e-3):
			printerr("Public legacy unexpectedly changed ",c[0]);fails+=1
		if c[0] in ["scaled_near_contact","scaled_ordinary_contact","scaled_parallel_contact"] and hits.size()>0:
			if rest.is_empty():
				printerr("Missing contact normal ",c[0]);fails+=1
			else:
				var n:Vector3=rest.normal
				if not n.is_finite() or n.dot(Vector3(0,0,1))<.99:
					printerr("Normal mismatch ",c[0]);fails+=1
		if c[0] in ["scaled_cross","scaled_ordinary_cross"] and hits.size()>0:
			if rest.is_empty():
				printerr("Missing coincident normal ",c[0]);fails+=1
			else:
				var n:Vector3=rest.normal
				if not n.is_finite() or n.dot(Vector3(0,1,0))<.99:
					printerr("Coincident normal mismatch ",c[0]);fails+=1
		print(JSON.stringify({"case":c[0],"public_axis":public_distance,"public_expected_legacy":public_expected,"expected_hit":expected,"hits":hits.size(),"contacts":str(contacts),"rest":str(rest)}))
	# Independent reviewer exact capsule-cylinder regression witness.
	var cylinder:=CylinderShape3D.new()
	cylinder.radius=10000.0
	cylinder.height=20000.0
	col.shape=cylinder
	var cap:=CapsuleShape3D.new()
	cap.radius=.001
	cap.height=20000.002
	var e:=.0000009765625
	var transform:=Transform3D(Basis(Vector3(-1,-e,0),Vector3(e,-1,0),Vector3(0,0,1)),Vector3(8999.990234375,10000,0))
	await physics_frame
	await physics_frame
	var query:=PhysicsShapeQueryParameters3D.new()
	query.shape=cap
	query.transform=transform
	query.margin=0
	var hits:=root.world_3d.direct_space_state.intersect_shape(query)
	var contacts:=root.world_3d.direct_space_state.collide_shape(query)
	print(JSON.stringify({"case":"cylinder_counterexample","hits":hits.size(),"contacts":str(contacts)}))
	if hits.is_empty() or contacts.is_empty():
		printerr("Capsule-cylinder legacy contact changed");fails+=1
	print("REGRESSION_FAILURES=",fails)
	quit(1 if fails else 0)

