extends SceneTree
func stable_tangent(n: Vector3) -> Vector3:
	var a = Vector3.RIGHT
	if abs(n.y) <= abs(n.x) and abs(n.y) <= abs(n.z):
		a = Vector3.UP
	elif abs(n.z) <= abs(n.x) and abs(n.z) <= abs(n.y):
		a = Vector3.BACK
	return a.cross(n).normalized()

func direction_error(a: Vector3, b: Vector3) -> float:
	if not a.is_finite() or not b.is_finite() or a.length() == 0.0 or b.length() == 0.0:
		return -1.0
	var A = a.normalized()
	var B = b.normalized()
	return rad_to_deg(atan2(A.cross(B).length(), A.dot(B)))

func pack_case(n: Vector3, t: Vector3, hand: float, comp: bool, supply: bool):
	var A = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3.UP])
	A[Mesh.ARRAY_NORMAL] = PackedVector3Array([n,n,n])
	if supply:
		A[Mesh.ARRAY_TANGENT] = PackedFloat32Array([t.x,t.y,t.z,hand,t.x,t.y,t.z,hand,t.x,t.y,t.z,hand])
	var mesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,A,[],{},Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if comp else 0)
	if mesh.get_surface_count() != 1:
		return {"surface_count":mesh.get_surface_count()}
	var B = mesh.surface_get_arrays(0)
	var nr: Vector3 = B[Mesh.ARRAY_NORMAL][0]
	var tr = B[Mesh.ARRAY_TANGENT]
	var T = Vector3(tr[0],tr[1],tr[2])
	var surface = RenderingServer.mesh_get_surface(mesh.get_rid(),0)
	return {"surface_count":1,"normal_error":direction_error(n,nr),"tangent_error":direction_error(t,T) if supply else -1.0,"orthogonality":abs(nr.normalized().dot(T.normalized())),"hand":tr[3],"vertex_hex":surface["vertex_data"].hex_encode(),"normal":[nr.x,nr.y,nr.z],"tangent":[T.x,T.y,T.z]}

func row(b: Basis,i: int) -> Vector3:
	return Vector3(b.x[i],b.y[i],b.z[i])

func _initialize() -> void:
	var guard_rows=[]
	var N = {"diag":Vector3(1,1,-1),"anti":Vector3(-1,-1,1),"x":Vector3.RIGHT,"y":Vector3.UP,"z":Vector3.BACK,"general":Vector3(.3,.7,.9),"other_diag":Vector3(1,1,1)}
	for d in [1e-8,1e-7,1e-6,1e-5,1e-4,1e-3,1e-2]:
		N["near_"+str(d)] = Vector3(1+d,1,-1)
		N["nearanti_"+str(d)] = Vector3(-1,-1-d,1)
	for label in N:
		var n: Vector3=N[label].normalized()
		var old = Vector3(n.z,-n.x,n.y).cross(n.normalized())
		var use_fallback = old.length_squared() < 1e-6 or not old.is_finite()
		var t = stable_tangent(n) if use_fallback else old.normalized()
		for comp in [false,true]:
			var implicit = pack_case(n,Vector3.ZERO,1.0,comp,false)
			var guarded = pack_case(n,t,1.0,comp,true)
			guard_rows.append({"label":label,"compressed":comp,"fallback":use_fallback,"cross_len":old.length(),"implicit":implicit,"guarded":guarded,"same_packed":implicit["vertex_hex"]==guarded["vertex_hex"]})
	var explicit_rows=[]
	var rand=RandomNumberGenerator.new()
	rand.seed=816547
	var axes=[Vector3.RIGHT,Vector3.UP,Vector3.BACK,Vector3(1,1,1).normalized(),Vector3(1,1,-1).normalized(),Vector3(.3,.4,.5).normalized()]
	for i in range(48):
		axes.append(Vector3(rand.randf_range(-1,1),rand.randf_range(-1,1),rand.randf_range(-1,1)).normalized())
	for i in range(axes.size()):
		var a: Vector3=axes[i]
		for offset in [0.0,1e-7,1e-6,1e-5,1e-4,1e-3,.01,.1,PI/4.0]:
			for half_turn in [false,true]:
				var ang: float=PI-offset if half_turn else offset
				var b=Basis(a,ang)
				var n=row(b,2).normalized()
				var t=row(b,0).normalized()
				for hand in [-1.0,1.0]:
					var r=pack_case(n,t,hand,true,true)
					explicit_rows.append({"axis":[a.x,a.y,a.z],"angle":ang,"half_turn":half_turn,"offset":offset,"hand":hand,"normal_in":[n.x,n.y,n.z],"tangent_in":[t.x,t.y,t.z],"result":r})
	print("FRAME_JSON="+JSON.stringify({"version":Engine.get_version_info(),"guard_rows":guard_rows,"explicit_rows":explicit_rows}))
	quit()
