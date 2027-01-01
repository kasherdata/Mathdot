extends SceneTree
func _initialize()->void:call_deferred("_run")
func v(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func basis(a:Array)->Basis:return Basis(Vector3(a[0][0],a[1][0],a[2][0]),Vector3(a[0][1],a[1][1],a[2][1]),Vector3(a[0][2],a[1][2],a[2][2]))
func _run()->void:
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	var sk:=Skeleton3D.new();root.add_child(sk)
	for i in range(11):sk.add_bone("b%d"%i);sk.set_bone_rest(i,Transform3D.IDENTITY)
	var out:Array=[];var checks:int=0;var fail:int=0;var max_error:float=0
	for row in d.rows:
		var p:Vector3=v(row.p);var n:int=row.n+1;var poses:Array=[]
		for j in range(12):
			for i in range(n):
				sk.set_bone_pose_rotation(i,basis(row.rot[j][i]).get_rotation_quaternion());sk.set_bone_pose_position(i,v(row.trans[j][i]))
			sk.force_update_all_bone_transforms()
			var points:Array=[]
			for i in range(n):
				var a:Vector3=sk.get_bone_global_pose(i)*p
				var b:Vector3=basis(row.rot[j][i])*p+v(row.trans[j][i])
				var err:float=a.distance_to(b);max_error=maxf(max_error,err);if err>2e-6:fail+=1
				points.append([a.x,a.y,a.z]);checks+=1
			poses.append(points)
		out.append(poses)
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify(out));f.close()
	print("native transformed bone-point trajectories cases=",out.size()," points=",checks," failures=",fail," max point discrepancy=",max_error)
	quit(0 if fail==0 else 1)
