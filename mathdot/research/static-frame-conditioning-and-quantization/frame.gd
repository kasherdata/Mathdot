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

func run_case(label: String, n: Vector3, compressed: bool, explicit: bool) -> Dictionary:
	n = n.normalized()
	var A = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3.UP])
	A[Mesh.ARRAY_NORMAL] = PackedVector3Array([n,n,n])
	if explicit:
		var tan = stable_tangent(n)
		A[Mesh.ARRAY_TANGENT] = PackedFloat32Array([tan.x,tan.y,tan.z,1.0,tan.x,tan.y,tan.z,1.0,tan.x,tan.y,tan.z,1.0])
	var mesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,A,[],{},Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if compressed else 0)
	if mesh.get_surface_count() != 1:
		return {"label":label,"compressed":compressed,"explicit":explicit,"surface_count":mesh.get_surface_count()}
	var B = mesh.surface_get_arrays(0)
	var nr: Vector3 = B[Mesh.ARRAY_NORMAL][0]
	var tr = B[Mesh.ARRAY_TANGENT]
	var t = Vector3(tr[0],tr[1],tr[2])
	var old = Vector3(n.z,-n.x,n.y).cross(n.normalized())
	return {"label":label,"compressed":compressed,"explicit":explicit,"surface_count":mesh.get_surface_count(),"format":str(mesh.surface_get_format(0)),"length_old_cross":old.length(),"normal_error":direction_error(n,nr),"normal":str(nr),"tangent":str(t),"tangent_finite":t.is_finite(),"normal_finite":nr.is_finite(),"tangent_length":t.length(),"orthogonality":abs(nr.normalized().dot(t.normalized())) if t.length() > 0.0 and t.is_finite() else -1.0,"hand":tr[3]}

func _initialize() -> void:
	var rows = []
	var N = {"diag":Vector3(1,1,-1),"anti":Vector3(-1,-1,1),"x":Vector3.RIGHT,"y":Vector3.UP,"z":Vector3.BACK,"general":Vector3(.3,.7,.9),"other_diag":Vector3(1,1,1)}
	for d in [0.00000001,0.0000001,0.000001,0.00001,0.0001,0.001,0.01]:
		N["near_"+str(d)] = Vector3(1+d,1,-1)
		N["nearanti_"+str(d)] = Vector3(-1,-1-d,1)
	for label in N:
		for compressed in [false,true]:
			for explicit in [false,true]:
				rows.push_back(run_case(label,N[label],compressed,explicit))
	print("FRAME_JSON="+JSON.stringify({"version":Engine.get_version_info(),"rows":rows}))
	quit()
