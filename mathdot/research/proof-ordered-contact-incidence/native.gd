extends SceneTree
func shape_for(n:int,prism:bool)->ConvexPolygonShape3D:
	var pts=PackedVector3Array()
	for i in range(n):
		var a=TAU*float(i)/n
		pts.append(Vector3(cos(a),sin(a),-0.5 if prism else 0.0))
	if prism:
		for i in range(n): pts.append(Vector3(pts[i].x,pts[i].y,0.5))
	else:
		pts.append(Vector3(0,0,-1))
		pts.append(Vector3(0,0,1))
	var s=ConvexPolygonShape3D.new()
	s.points=pts
	return s
func _initialize():
	call_deferred("_run")
func _run():
	var results=[]
	var bodies=[]
	var shapes=[]
	var nvalues=[4,8,16,32,64]
	for prism in [true,false]:
		for n in nvalues:
			var shape=shape_for(n,prism)
			var b=StaticBody3D.new()
			bodies.append(b)
			shapes.append(shape)
			var cs=CollisionShape3D.new()
			cs.shape=shape
			b.add_child(cs)
			root.add_child(b)
			b.position=Vector3(10.0*(bodies.size()-1),0,0)
	await physics_frame
	await physics_frame
	var hits=0
	var misses=0
	var failures=0
	var unexpected_no_contact=[]
	for i in range(bodies.size()):
		for kind in range(3):
			var s:Shape3D
			if kind==0: s=shapes[i]
			elif kind==1:
				var box=BoxShape3D.new()
				box.size=Vector3(0.8,0.7,0.9)
				s=box
			else: s=shape_for(7,false)
			for j in range(24):
				var a=TAU*float(j)/24.0
				var d=Vector3(cos(a),sin(a),0.1*sin(3*a)).normalized()
				for far in [false,true]:
					var q=PhysicsShapeQueryParameters3D.new()
					q.shape=s
					var rot=Basis(Vector3(0.2,1,0.3).normalized(),0.23*j)
					q.transform=Transform3D(rot,bodies[i].position+d*(3.0 if far else 0.35))
					var c=root.world_3d.direct_space_state.collide_shape(q,16)
					if far:
						misses+=1
						if c.size()!=0: failures+=1
					else:
						hits+=1
						if c.size()==0: unexpected_no_contact.append([i,kind,j])
						if c.size()%2!=0: failures+=1
					var overlap=root.world_3d.direct_space_state.intersect_shape(q,16).size()>0
					if overlap==far: failures+=1
					var values=[]
					for v in c:
						if not v.is_finite(): failures+=1
						values.append([v.x,v.y,v.z])
					results.append({"hull":i,"kind":kind,"direction":j,"far":far,"overlap":overlap,"contacts":values})
	print(JSON.stringify({"engine":Engine.get_version_info(),"physics_engine":ProjectSettings.get_setting("physics/3d/physics_engine"),"hit_tests":hits,"miss_tests":misses,"failures":failures,"unexpected_no_contact":unexpected_no_contact,"records":results}))
	quit(0 if failures==0 else 1)
