extends SceneTree
func _initialize()->void:call_deferred("_run")
func va(v:Vector3)->Array:return [v.x,v.y,v.z]
func matrix(t:Transform3D)->Array:
	return [va(t.basis.x),va(t.basis.y),va(t.basis.z),va(t.origin)]
func skel(a:float,b:float)->Skeleton3D:
	var s:=Skeleton3D.new();s.modifier_callback_mode_process=Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	for i in range(3):
		s.add_bone(["Root","Elbow","End"][i])
		if i>0:s.set_bone_parent(i,i-1)
		var tr:=Transform3D(Basis.IDENTITY,Vector3(0 if i==0 else (a if i==1 else b),0,0))
		s.set_bone_rest(i,tr);s.reset_bone_pose(i)
	return s
func poses(s:Skeleton3D)->Array:
	s.force_update_all_bone_transforms()
	var out:Array=[]
	for i in range(3):out.append(matrix(s.get_bone_global_pose(i)))
	return out
func direct(s:Skeleton3D,mid:Vector3,end:Vector3)->Array:
	var q0:=Quaternion(Vector3.RIGHT,mid.normalized())
	var q1:=Quaternion(Vector3.RIGHT,(end-mid).normalized())
	s.set_bone_pose_rotation(0,q0);s.set_bone_pose_rotation(1,(q0.inverse()*q1).normalized())
	return poses(s)
func run_case(a:float,b:float,d:float,pole_y:float)->Dictionary:
	var s:=skel(a,b);var control:=skel(a,b);var host:=Node3D.new();host.add_child(s);host.add_child(control)
	var target:=Node3D.new();target.name="Target";target.position=Vector3(d,0,0);s.add_child(target)
	var pole:=Node3D.new();pole.name="Pole";pole.position=Vector3(0.0,pole_y,0.0);s.add_child(pole)
	var ik:=TwoBoneIK3D.new();ik.name="IK";s.add_child(ik);root.add_child(host)
	ik.set_setting_count(1);ik.set_root_bone(0,0);ik.set_middle_bone(0,1);ik.set_end_bone(0,2)
	ik.set_target_node(0,NodePath("../Target"));ik.set_pole_node(0,NodePath("../Pole"));ik.set_pole_direction(0,SkeletonModifier3D.SECONDARY_DIRECTION_NONE)
	ik.mutable_bone_axes=false
	await process_frame
	var captures:Array=[]
	ik.modification_processed.connect(func(): captures.append(poses(s)))
	s.advance(1.0/60.0);await process_frame;await process_frame
	# Independent stable two-circle position using factored Heron height;
	# for exactly zero distance no direction or branch inferred.
	var ref:Array=[];var direct_result:Array=[]
	var aa:float=s.get_bone_rest(1).origin.x;var bb:float=s.get_bone_rest(2).origin.x;var dd:float=target.position.x
	if dd>0 and abs(pole_y)>0:
		var dc:float=clampf(dd,absf(aa-bb),aa+bb)
		if dc>0:
			var x:float=(dc*dc+(aa-bb)*(aa+bb))/(2.0*dc)
			var h:float=sqrt(maxf(0.0,((aa+bb-dc)*(aa+bb+dc))*((dc-aa+bb)*(dc+aa-bb))))/(2.0*dc)
			var mid:=Vector3(x,h*signf(pole_y),0);var end:=Vector3(dc,0,0)
			ref=[va(mid),va(end)];direct_result=direct(control,mid,end)
	var out={"a":aa,"b":bb,"d":dd,"pole_y":pole.position.y,"captures":captures,"reference":ref,"direct":direct_result,"after":poses(s)}
	root.remove_child(host);host.free();return out
func _run()->void:
	var rows:Array=[]
	for lengths in [[.3,.3],[.12,.12],[.03,.03],[.3,.299],[.3,.2]]:
		for d in [0.0,.000001,.00001,.00002,.0001,.0005,.001,.002,.003,.0032,.004,.01,.025,.05,.1,.2,.3,.5,.59,.6,.601,.8]:
			for py in [.21,-.21]:rows.append(await run_case(lengths[0],lengths[1],d,py))
	for d in [.001,.003,.004,.1,.5]:rows.append(await run_case(.3,.3,d,0.0))
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify(rows));f.close()
	print("native two-bone cases=",rows.size());quit()
