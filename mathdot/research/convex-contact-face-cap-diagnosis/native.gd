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
func _initialize():
	call_deferred("_run")
func _run():
	var nvalues=[4,8,12,15,16,17,18,24,32,48,64,96,128]
	var shapes=[]
	var bodies=[]
	var catalogs=[]
	var queries=[]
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
		bodies.append(b)
		var top=face_polygon(s,1)
		var bot=face_polygon(s,-1)
		var ptop=face_polygon(p,1)
		var pbot=face_polygon(p,-1)
		if top.size()!=n or bot.size()!=n or ptop.size()!=n or pbot.size()!=n:
			failures+=1
		catalogs.append({"n":n,"top":top,"bottom":bot,"permuted_top":ptop,"permuted_bottom":pbot})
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
	print(JSON.stringify({"engine":Engine.get_version_info(),"physics_engine":ProjectSettings.get_setting("physics/3d/physics_engine"),"catalogs":catalogs,"queries":queries,"max_pair_xy":max_pair_xy,"max_pair_zerr":max_pair_zerr,"failures":failures}))
	quit(0 if failures==0 else 1)
