extends SceneTree
func _initialize()->void:call_deferred("_run")
func v(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func basis(a:Array)->Basis:
	return Basis(Vector3(a[0][0],a[1][0],a[2][0]),Vector3(a[0][1],a[1][1],a[2][1]),Vector3(a[0][2],a[1][2],a[2][2]))
func _run()->void:
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	var sk:=Skeleton3D.new();root.add_child(sk)
	for i in range(8):sk.add_bone("b%d"%i);sk.set_bone_rest(i,Transform3D.IDENTITY)
	var checks:int=0;var fail:int=0
	var max_morph:float=0.0;var max_lbs:float=0.0;var max_remainder:float=0.0;var max_pose:float=0.0;var max_cap:float=0.0
	var rows8:int=0
	for row in d.rows:
		var use8:bool=(rows8%2)==1;rows8+=1
		var count:int=8 if use8 else 4
		var codes:Array[int]=[]
		for i in range(4):codes.append(int(row.q[i])/2 if use8 else int(row.q[i]))
		if use8:
			for i in range(4):codes.append(int(row.q[i])-codes[i])
		var p:Vector3=v(row.p);var dx:Vector3=v(row.delta)
		var a:Array=[];a.resize(Mesh.ARRAY_MAX);a[Mesh.ARRAY_VERTEX]=PackedVector3Array([p,p+Vector3(.001,0,0),p+Vector3(0,.001,0)])
		var bones:=PackedInt32Array();var weights:=PackedFloat32Array()
		for j in range(3):
			for i in range(count):
				bones.append(i);weights.append(float(codes[i])/65535.0)
		a[Mesh.ARRAY_BONES]=bones;a[Mesh.ARRAY_WEIGHTS]=weights
		var blend:Array=[];blend.resize(Mesh.ARRAY_MAX);blend[Mesh.ARRAY_VERTEX]=PackedVector3Array([dx,dx,dx])
		var mesh:=ArrayMesh.new();mesh.add_blend_shape("correct");mesh.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_RELATIVE;mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[blend],{},Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if use8 else 0)
		var inst:=MeshInstance3D.new();inst.mesh=mesh;root.add_child(inst)
		var arr:Array=mesh.surface_get_arrays(0)
		var ws:PackedFloat32Array=arr[Mesh.ARRAY_WEIGHTS]
		var sum:int=0
		for i in range(count):
			var code:int=roundi(ws[i]*65535.0);sum+=code
			if code!=codes[i]:fail+=1
		if sum!=65535:fail+=1
		var source:Vector3=arr[Mesh.ARRAY_VERTEX][0]
		var stored_delta:Vector3=mesh.surface_get_blend_shape_arrays(0)[0][Mesh.ARRAY_VERTEX][0]
		max_cap=maxf(max_cap,stored_delta.length())
		if stored_delta.length()>.045+1e-7:fail+=1
		for j in range(row.activation.size()):
			var w:float=float(row.activation[j]);inst.set_blend_shape_value(0,w)
			for i in range(count):
				var b:Basis=basis(row.transforms[j][i%4]);sk.set_bone_pose_rotation(i,b.get_rotation_quaternion())
			sk.force_update_all_bone_transforms()
			var baked:=inst.bake_mesh_from_current_blend_shape_mix()
			if baked==null:fail+=1;continue
			var newarr:Array=baked.surface_get_arrays(0)
			var q:Vector3=newarr[Mesh.ARRAY_VERTEX][0]
			var expected_q:Vector3=source+stored_delta*w
			var de:float=q.distance_to(expected_q);max_morph=maxf(max_morph,de)
			if de>2e-7:fail+=1
			var linear:=Vector3.ZERO;var cpu_remainder:Vector3=q
			for i in range(count):
				var tr:Transform3D=sk.get_bone_global_pose(i)
				var want:Basis=basis(row.transforms[j][i%4])
				var pe:float=maxf(tr.basis.x.distance_to(want.x),maxf(tr.basis.y.distance_to(want.y),tr.basis.z.distance_to(want.z)))
				max_pose=maxf(max_pose,pe)
				if pe>2e-6:fail+=1
				linear+=tr*q*ws[i]
				cpu_remainder+=(tr*q-q)*ws[i]
			var ref:Vector3=basis(row.A[j])*(p+dx*w)
			var le:float=linear.distance_to(ref);max_lbs=maxf(max_lbs,le)
			var re:float=cpu_remainder.distance_to(linear);max_remainder=maxf(max_remainder,re)
			if le>2e-6 or re>2e-7:fail+=1
			checks+=1
		inst.queue_free()
	await process_frame
	# Negative control: native raw weights that do not sum to one cannot use shader/CPU remainder parity.
	var aa:Array=[];aa.resize(Mesh.ARRAY_MAX);aa[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(1,0,0),Vector3(1,.01,0),Vector3(1,0,.01)]);aa[Mesh.ARRAY_BONES]=PackedInt32Array([0,1,0,0,0,1,0,0,0,1,0,0]);aa[Mesh.ARRAY_WEIGHTS]=PackedFloat32Array([.3,.4,0,0,.3,.4,0,0,.3,.4,0,0])
	var m0:=ArrayMesh.new();m0.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,aa)
	var w0:PackedFloat32Array=m0.surface_get_arrays(0)[Mesh.ARRAY_WEIGHTS];var sum0:float=w0[0]+w0[1]+w0[2]+w0[3]
	if absf(sum0-1.0)<.1:fail+=1
	print("negative mismatched sum=",sum0," unit-position CPU-vs-shader remainder magnitude=",absf(sum0-1.0))
	print("native morph/source transform checks=",checks," failures=",fail," max morph=",max_morph," max pose basis=",max_pose," max linear math=",max_lbs," max CPU remainder=",max_remainder," max actual morph norm=",max_cap)
	quit(0 if fail==0 else 1)
