extends SceneTree
func _initialize()->void:call_deferred("_run")
func va(v:Vector3)->Array:return [v.x,v.y,v.z]
func matrix(t:Transform3D)->Array:return [va(t.basis.x),va(t.basis.y),va(t.basis.z),va(t.origin)]
func skel(a:float,b:float)->Skeleton3D:
	var s:=Skeleton3D.new();s.modifier_callback_mode_process=Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	for i in range(3):
		s.add_bone(["Root","Elbow","End"][i])
		if i>0:s.set_bone_parent(i,i-1)
		s.set_bone_rest(i,Transform3D(Basis.IDENTITY,Vector3(0 if i==0 else (a if i==1 else b),0,0)));s.reset_bone_pose(i)
	return s
func poses(s:Skeleton3D)->Array:
	s.force_update_all_bone_transforms();var out:Array=[]
	for i in range(3):out.append(matrix(s.get_bone_global_pose(i)))
	return out
func robust_from_x(v:Vector3,fallback:Vector3)->Quaternion:
	var u:=v.normalized();var c:=Vector3.RIGHT.cross(u);var n:=c.length();var d:=Vector3.RIGHT.dot(u)
	if n==0:return Quaternion.IDENTITY if d>=0 else Quaternion(fallback.normalized(),PI)
	return Quaternion(c/n,atan2(n,d))
func direct(s:Skeleton3D,mid:Vector3,end:Vector3,normal:Vector3)->Array:
	var q0:=robust_from_x(mid,normal);var q1:=robust_from_x(end-mid,normal)
	s.set_bone_pose_rotation(0,q0);s.set_bone_pose_rotation(1,(q0.inverse()*q1).normalized());return poses(s)
func run_case(a:float,b:float,axis_mode:int,side:int)->Dictionary:
	var frame:=Basis.IDENTITY
	if axis_mode==1:frame=Basis(Vector3(.3,.7,.5).normalized(),.73)
	if axis_mode==2:frame=Basis(Vector3.UP,PI*.5)
	if axis_mode==3:frame=Basis(Vector3(0,0,1),PI*.91)
	var s:=skel(a,b);var control:=skel(a,b);var host:=Node3D.new();host.add_child(s);host.add_child(control)
	var target:=Node3D.new();target.name="Target";s.add_child(target)
	var pole:=Node3D.new();pole.name="Pole";pole.position=frame.y*.21*side;s.add_child(pole)
	var ik:=TwoBoneIK3D.new();s.add_child(ik);root.add_child(host)
	ik.set_setting_count(1);ik.set_root_bone(0,0);ik.set_middle_bone(0,1);ik.set_end_bone(0,2);ik.set_target_node(0,NodePath("../Target"));ik.set_pole_node(0,NodePath("../Pole"));ik.set_pole_direction(0,SkeletonModifier3D.SECONDARY_DIRECTION_NONE);ik.mutable_bone_axes=false
	await process_frame
	var captures:Array=[];ik.modification_processed.connect(func():captures.append(poses(s)))
	var ds:Array=[.0028,.003,.00315,.00316,.00317,.0032,.004,.0032,.00317,.00316,.00315,.003,.0028]
	var samples:Array=[];var aa:float=s.get_bone_rest(1).origin.x;var bb:float=s.get_bone_rest(2).origin.x
	for d in ds:
		target.position=frame.x*float(d);var before:int=captures.size();s.advance(1.0/60.0);await process_frame;await process_frame
		var v:=target.position;var w:=pole.position;var dd:float=v.length();var dc:float=clampf(dd,absf(aa-bb),aa+bb);var u:=v/dd
		var nrm:=(w-u*w.dot(u)).normalized()
		var x:float=(dc*dc+(aa-bb)*(aa+bb))/(2.0*dc)
		var h:float=sqrt(maxf(0.0,((aa+bb-dc)*(aa+bb+dc))*((dc-aa+bb)*(dc+aa-bb))))/(2.0*dc)
		var mid:=u*x+nrm*h;var end:=u*dc;var c:=direct(control,mid,end,frame.z)
		samples.append({"target":va(v),"pole":va(w),"captures_delta":captures.size()-before,"native":captures[-1],"direct":c,"ref":[va(mid),va(end)]})
	root.remove_child(host);host.free();return {"a":aa,"b":bb,"axis_mode":axis_mode,"side":side,"samples":samples}
func _run()->void:
	var rows:Array=[]
	for L in [[.3,.3],[.12,.12],[.3,.299]]:
		for axis_mode in range(4):
			for side in [-1,1]:rows.append(await run_case(L[0],L[1],axis_mode,side))
	var f:=FileAccess.open("res://native-live.json",FileAccess.WRITE);f.store_string(JSON.stringify(rows));f.close();print("native live IK sequence cases=",rows.size());quit()
