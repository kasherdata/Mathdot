extends SceneTree
var half_height=0.05
func create_shape(n:int,phase:int)->ConvexPolygonShape3D:
	var p=PackedVector3Array()
	for z in [-half_height,half_height]:
		for k in range(n):
			var i=(k+phase)%n
			var a=TAU*i/n
			p.append(Vector3(cos(a),sin(a),z))
	var s=ConvexPolygonShape3D.new()
	s.points=p
	return s
func face_polygon(s:ConvexPolygonShape3D,sgn:int)->Array:
	var cs=CollisionShape3D.new()
	cs.shape=s
	cs.debug_fill=true
	var mesh=s.get_debug_mesh()
	var a=mesh.surface_get_arrays(1)
	var verts:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var idx:PackedInt32Array=a[Mesh.ARRAY_INDEX]
	var physics_verts:PackedVector3Array=PhysicsServer3D.shape_get_data(s.get_rid())
	if physics_verts!=verts:
		push_error("debug fan vertex array differs from actual physics hull ordered vertex array")
		quit(2)
		return []
	var poly=[]
	var first=-1
	var last=-1
	for k in range(0,idx.size(),3):
		var x=idx[k]
		var y=idx[k+1]
		var z=idx[k+2]
		if absf(verts[x].z-sgn*half_height)>0.0001 or absf(verts[y].z-sgn*half_height)>0.0001 or absf(verts[z].z-sgn*half_height)>0.0001: continue
		if first<0:
			first=x
			poly.append([verts[x].x,verts[x].y])
			poly.append([verts[y].x,verts[y].y])
		elif x!=first or y!=last:
			push_error("not a single ordered fan")
			quit(2)
			return []
		poly.append([verts[z].x,verts[z].y])
		last=z
	cs.free()
	return poly
# Source-compatible debug triangulated fans plus actual native world arithmetic.
# No claim of direct instrumented get_supports or callback status.
func v3(v:Vector3)->Array:
	return [v.x,v.y,v.z]
func basis_rows(b:Basis)->Array:
	return [v3(b.x),v3(b.y),v3(b.z)]
func full_mesh(s:ConvexPolygonShape3D,n:int)->Dictionary:
	var cs=CollisionShape3D.new()
	cs.shape=s
	cs.debug_fill=true
	var mesh=s.get_debug_mesh()
	var arr=mesh.surface_get_arrays(1)
	var verts:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
	var idx:PackedInt32Array=arr[Mesh.ARRAY_INDEX]
	if PhysicsServer3D.shape_get_data(s.get_rid())!=verts:
		push_error("actual physics hull order mismatch")
		quit(2)
		return {}
	var faces=[]
	var current=[]
	var plane=Plane()
	for k in range(0,idx.size(),3):
		var x=idx[k]
		var y=idx[k+1]
		var z=idx[k+2]
		if x<0 or y<0 or z<0 or x>=verts.size() or y>=verts.size() or z>=verts.size():
			push_error("invalid debug fan index")
			quit(2)
			return {}
		if not current.is_empty() and x==current[0] and y==current[-1] and absf(plane.distance_to(verts[z]))<0.00001:
			current.append(z)
		else:
			if not current.is_empty(): faces.append(current)
			current=[x,y,z]
			plane=Plane(verts[x],verts[y],verts[z])
	if not current.is_empty(): faces.append(current)
	cs.free()
	var num_indices=0
	for face in faces:
		num_indices+=face.size()
	if verts.size()!=2*n or faces.size()!=n+2 or num_indices!=6*n:
		push_error("unexpected full hull fan reconstruction: "+str([n,verts.size(),faces.size(),num_indices]))
		quit(2)
		return {}
	return {"verts":verts,"faces":faces,"V":verts.size(),"F":faces.size(),"I":num_indices}
func selected_face(md:Dictionary,normal:Vector3)->Dictionary:
	var verts:PackedVector3Array=md.verts
	var first_max=-1
	var best=0.0
	var work=0
	var upper:int=md.V+md.F+md.I
	if md.V>4096 or md.F>8192 or md.I>65536 or upper>65536:
		push_error("whole-mesh reselection budget")
		quit(2)
		return {}
	for i in range(verts.size()):
		work+=1
		var x=normal.dot(verts[i])
		if i==0 or x>best:
			first_max=i
			best=x
	for i in range(md.faces.size()):
		work+=1
		var face:Array=md.faces[i]
		var p=Plane(verts[face[0]],verts[face[1]],verts[face[2]])
		if p.normal.dot(normal)>0.9998:
			for idx in face:
				work+=1
				if idx==first_max:
					if work>upper:
						push_error("reselection count exceeds bound")
						quit(2)
						return {}
					return {"face":face,"face_id":i,"first_max":first_max,"local_plane":v3(p.normal),"reselect_work":work}
	push_error("selected face not reconstructed")
	quit(2)
	return {}
func face_world(md:Dictionary,sel:Dictionary,xf:Transform3D)->Dictionary:
	var verts:PackedVector3Array=md.verts
	var face:Array=sel.face
	var prefix=[]
	var world=[]
	var native_world=[]
	for j in range(mini(16,face.size())):
		prefix.append(v3(xf*verts[face[j]]))
	for idx in face:
		var v=xf*verts[idx]
		native_world.append(v)
		world.append(v3(v))
	var p=Plane(native_world[0],native_world[1],native_world[2])
	return {"world":world,"prefix":prefix,"plane":[p.normal.x,p.normal.y,p.normal.z,p.d],"face_id":sel.face_id,"first_max":sel.first_max,"local_plane":sel.local_plane,"reselect_work":sel.reselect_work,"count":face.size(),"V":md.V,"F":md.F,"I":md.I,"basis":basis_rows(xf.basis),"origin":v3(xf.origin)}
func _initialize():
	call_deferred("_run")
func _run():
	var nvalues=[4,8,12,15,16,17,18,24,32,48,64,96,128]
	var shapes=[]
	var bodies=[]
	var catalogs=[]
	var queries=[]
	var meshes=[]
	var world_receipts=[]
	var failures=0
	var max_pair_xy=0.0
	var max_pair_zerr=0.0
	for n in nvalues:
		var s=create_shape(n,0)
		var p=create_shape(n,n/3)
		var b=StaticBody3D.new()
		var cs=CollisionShape3D.new()
		cs.shape=s
		b.add_child(cs)
		root.add_child(b)
		b.position=Vector3(5*(bodies.size()),0,0)
		shapes.append([s,p])
		meshes.append([full_mesh(s,n),full_mesh(p,n)])
		bodies.append(b)
		var top=face_polygon(s,1)
		var bot=face_polygon(s,-1)
		var ptop=face_polygon(p,1)
		var pbot=face_polygon(p,-1)
		if top.size()!=n or bot.size()!=n or ptop.size()!=n or pbot.size()!=n:
			failures+=1
		catalogs.append({"n":n,"top":top,"bottom":bot,"permuted_top":ptop,"permuted_bottom":pbot})
		# Check exact local ordered support polygon against independently reconstructed top/bottom fan.
		for perm in [0,1]:
			for side in [-1,1]:
				var md=meshes[-1][perm]
				var sel=selected_face(md,Vector3(0,0,side))
				var xy=[]
				for ix in sel.face:
					var v=md.verts[ix]
					xy.append([v.x,v.y])
				var expected=(top if side>0 else bot) if perm==0 else (ptop if side>0 else pbot)
				if xy!=expected:
					push_error("selected full face ordered prefix differs from prior exact diagnostic fan")
					quit(2)
					return

	await physics_frame
	await physics_frame
	for i in range(nvalues.size()):
		for perm in [0,1]:
			for j in range(36):
				var theta=TAU*j/36.0
				var rot=Basis(Vector3(0,0,1),theta)
				for mag in [0.0,0.2]:
					var ang=theta*3+0.19
					var dx=mag*cos(ang)
					var dy=mag*sin(ang)
					for side in [-1,1]:
						for far in [false,true]:
							var q=PhysicsShapeQueryParameters3D.new()
							q.shape=shapes[i][perm]
							q.transform=Transform3D(rot,bodies[i].position+Vector3(dx,dy,side*(0.15 if far else 0.05)))
							var overlap=root.world_3d.direct_space_state.intersect_shape(q,4).size()>0
							var c=root.world_3d.direct_space_state.collide_shape(q,32)
							if overlap==far or (far and c.size()!=0) or c.size()%2!=0: failures+=1
							for v in c:
								if not v.is_finite(): failures+=1
							if not far:
								for k in range(0,c.size(),2):
									var delta=c[k]-c[k+1]
									max_pair_xy=max(max_pair_xy,Vector2(delta.x,delta.y).length())
									max_pair_zerr=max(max_pair_zerr,absf(absf(delta.z)-0.05))
							var rel=q.transform.origin-bodies[i].position
							queries.append({"n":nvalues[i],"perm":perm,"j":j,"mag":mag,"side":side,"far":far,"overlap":overlap,"contact_count":c.size(),"matrix":[rot.x.x,rot.y.x,rot.x.y,rot.y.y],"delta":[rel.x,rel.y]})
							if not far and overlap and c.is_empty():
								# Source direct collide_shape order A=query, B=static collider (same convex types).
								var ax=Vector3(0,0,side)
								var ma=meshes[i][perm]
								var mb=meshes[i][0]
								var sa=selected_face(ma,-ax)
								var sb=selected_face(mb,ax)
								var wa=face_world(ma,sa,q.transform)
								var wb=face_world(mb,sb,bodies[i].transform)
								world_receipts.append({"query_index":queries.size()-1,"axis":v3(ax),"A":wa,"B":wb,"margin":q.margin,"shape_A":"convex","shape_B":"convex"})
	print(JSON.stringify({"baseline":{"engine":Engine.get_version_info(),"physics_engine":ProjectSettings.get_setting("physics/3d/physics_engine"),"catalogs":catalogs,"queries":queries,"max_pair_xy":max_pair_xy,"max_pair_zerr":max_pair_zerr,"failures":failures},"world_receipts":world_receipts}))
	quit(0 if failures==0 else 1)

