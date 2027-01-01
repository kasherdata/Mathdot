extends SceneTree
func _initialize()->void:call_deferred("_run")
func matrix(t:Transform3D)->Array:
	var b:=t.basis
	return [[b.x.x,b.y.x,b.z.x,t.origin.x],[b.x.y,b.y.y,b.z.y,t.origin.y],[b.x.z,b.y.z,b.z.z,t.origin.z],[0,0,0,1]]
func add_bone(s:Skeleton3D,nam:String,parent:int,rest:Transform3D)->int:
	s.add_bone(nam)
	var i:int=s.get_bone_count()-1
	if parent>=0:s.set_bone_parent(i,parent)
	s.set_bone_rest(i,rest)
	s.reset_bone_pose(i)
	return i
func rest_for(i:int)->Transform3D:
	if i==0:return Transform3D(Basis.IDENTITY,Vector3(.11,.23,-.02))
	if i==1:return Transform3D(Basis(Vector3.FORWARD,.19),Vector3(.18,.03,.04))
	return Transform3D(Basis(Vector3.UP,.14),Vector3(.13,.07,.025))
func make_sk(with_leaf:bool,leaf_parent:int)->Skeleton3D:
	var s:=Skeleton3D.new()
	s.modifier_callback_mode_process=Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	add_bone(s,"Root",-1,rest_for(0));add_bone(s,"Arm",0,rest_for(1))
	if with_leaf:add_bone(s,"Finger",leaf_parent,rest_for(2))
	return s
func profile(with_leaf:bool,leaf_parent:int)->SkeletonProfile:
	var p:=SkeletonProfile.new()
	p.bone_size=3 if with_leaf else 2
	p.set_bone_name(0,&"Root");p.set_bone_name(1,&"Arm");p.set_bone_parent(1,&"Root")
	if with_leaf:p.set_bone_name(2,&"Finger");p.set_bone_parent(2,&"Arm" if leaf_parent==1 else &"Root")
	return p
func run_case(global:bool,source_leaf:bool,prof_leaf:bool,parent_index:int,target_leaf:bool,author_pose:bool)->Dictionary:
	var ss:=make_sk(source_leaf,parent_index);var ts:=make_sk(target_leaf,parent_index);var rm:=RetargetModifier3D.new()
	rm.profile=profile(prof_leaf,parent_index);rm.use_global_pose=global;rm.copy_bone_skin_scale=false
	var processed:Array=[0]
	rm.modification_processed.connect(func():processed[0]+=1)
	ss.add_child(rm);rm.add_child(ts);root.add_child(ss)
	await process_frame
	ss.force_update_all_bone_transforms();ts.force_update_all_bone_transforms()
	var samples:Array=[]
	for j in range(4):
		ss.set_bone_pose_position(0,rest_for(0).origin+Vector3(.03*j,-.015*j,.02*j))
		ss.set_bone_pose_rotation(0,Quaternion(Vector3.UP,.16*j))
		ss.set_bone_pose_rotation(1,Quaternion(Vector3.RIGHT,-.21*j)*rest_for(1).basis.get_rotation_quaternion())
		if source_leaf:ss.set_bone_pose_rotation(2,Quaternion(Vector3.FORWARD,.11*j)*rest_for(2).basis.get_rotation_quaternion())
		ss.force_update_all_bone_transforms()
		if target_leaf and author_pose:
			ts.set_bone_pose_position(2,rest_for(2).origin+Vector3(.012*j,-.005*j,.02))
			ts.set_bone_pose_rotation(2,Quaternion(Vector3.UP,.3*j)*rest_for(2).basis.get_rotation_quaternion())
		var authored_local:Array=matrix(ts.get_bone_pose(2)) if target_leaf else []
		var before:int=processed[0]
		ss.advance(1.0/60.0)
		await process_frame
		await process_frame
		ts.force_update_all_bone_transforms()
		var source_rows:Array=[];var target_rows:Array=[]
		for i in range(ss.get_bone_count()):source_rows.append(matrix(ss.get_bone_global_pose(i)))
		for i in range(ts.get_bone_count()):target_rows.append(matrix(ts.get_bone_global_pose(i)))
		samples.append({"source":source_rows,"target":target_rows,"target_leaf_local":matrix(ts.get_bone_pose(2)) if target_leaf else [],"leaf_rest":matrix(ts.get_bone_rest(2)) if target_leaf else [],"authored_local":authored_local,"processed_delta":processed[0]-before})
	root.remove_child(ss);ss.free()
	return {"global":global,"source_leaf":source_leaf,"profile_leaf":prof_leaf,"parent":parent_index,"target_leaf":target_leaf,"author_pose":author_pose,"samples":samples}
func _run()->void:
	var rows:Array=[]
	for parent_index in [0,1]:
		for source_leaf in [false,true]:
			for profile_leaf in [false,true]:
				for global in [false,true]:
					for target_leaf in [false,true]:
						for author_pose in ([false,true] if target_leaf else [false]):rows.append(await run_case(global,source_leaf,profile_leaf,parent_index,target_leaf,author_pose))
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify(rows));f.close()
	print("native retarget cases=",rows.size());quit()
