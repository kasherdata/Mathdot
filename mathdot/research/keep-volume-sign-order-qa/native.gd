extends SceneTree
func _initialize()->void:call_deferred("_run")
func v(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func bmat(a:Array)->Basis:return Basis(Vector3(a[0][0],a[1][0],a[2][0]),Vector3(a[0][1],a[1][1],a[2][1]),Vector3(a[0][2],a[1][2],a[2][2]))
func rowmat(b:Basis)->Array:return [[b.x.x,b.y.x,b.z.x],[b.x.y,b.y.y,b.z.y],[b.x.z,b.y.z,b.z.z]]
func _run()->void:
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	var sk:=Skeleton3D.new();root.add_child(sk)
	for i in range(8):sk.add_bone("b%d"%i);sk.set_bone_rest(i,Transform3D.IDENTITY)
	var out:Array=[];var fail:int=0
	for row in d.rows:
		var n:int=row.q.size()
		var a:Array=[];a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX]=PackedVector3Array([v(row.p),v(row.p)+Vector3(.001,0,0),v(row.p)+Vector3(0,.001,0)])
		var bo:=PackedInt32Array();var we:=PackedFloat32Array()
		for j in range(3):
			for i in range(n):bo.append(i);we.append(float(row.q[i])/65535.0)
		a[Mesh.ARRAY_BONES]=bo;a[Mesh.ARRAY_WEIGHTS]=we
		var m:=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{},Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if n==8 else 0)
		var ar:Array=m.surface_get_arrays(0);var ws:PackedFloat32Array=ar[Mesh.ARRAY_WEIGHTS]
		var w:Array=[];var sum:int=0
		for i in range(n):
			var c:int=roundi(ws[i]*65535.0);sum+=c;w.append(ws[i])
			if c!=int(row.q[i]):fail+=1
		if sum!=65535:fail+=1
		var rr:Array=[];var tt:Array=[];var qq:Array=[]
		for i in range(n):
			sk.set_bone_pose_rotation(i,bmat(row.rot[i]).get_rotation_quaternion())
			sk.set_bone_pose_position(i,v(row.trans[i]))
		sk.force_update_all_bone_transforms()
		for i in range(n):
			var tr:Transform3D=sk.get_bone_global_pose(i)
			rr.append(rowmat(tr.basis));tt.append([tr.origin.x,tr.origin.y,tr.origin.z])
			var q:Quaternion=tr.basis.get_rotation_quaternion();qq.append([q.x,q.y,q.z,q.w])
		out.append({"w":w,"r":rr,"t":tt,"native_quaternion":qq})
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify(out));f.close()
	print("native CPU pose+pack cases=",out.size()," failures=",fail)
	quit(0 if fail==0 else 1)
