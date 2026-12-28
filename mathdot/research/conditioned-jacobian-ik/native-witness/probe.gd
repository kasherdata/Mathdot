extends SceneTree
var data:Array=[]
func _initialize():
	call_deferred("run")
func trial(length:float,y:float)->Dictionary:
	var world=Node3D.new();world.name="Fixture"
	root.add_child(world)
	var sk=Skeleton3D.new();sk.name="Chain"
	world.add_child(sk)
	sk.modifier_callback_mode_process=Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	for i in range(5):
		sk.add_bone("b%d"%i)
		if i>0:sk.set_bone_parent(i,i-1)
		var pos=Vector3(length/4,0,0) if i>0 else Vector3.ZERO
		sk.set_bone_rest(i,Transform3D(Basis.IDENTITY,pos))
		sk.set_bone_pose_position(i,pos)
		sk.set_bone_pose_rotation(i,Quaternion.IDENTITY)
	var target=Node3D.new();target.name="Target";world.add_child(target)
	target.position=Vector3(.7,y,0)*length
	var initial=sk.get_bone_global_pose(4).origin
	var ik=JacobianIK3D.new();ik.name="IK"
	sk.add_child(ik)
	ik.setting_count=1
	ik.deterministic=true
	ik.max_iterations=30
	ik.angular_delta_limit=.2
	ik.min_distance=length*1e-8
	ik.set_root_bone(0,0)
	ik.set_end_bone(0,4)
	ik.set_extend_end_bone(0,false)
	ik.set_target_node(0,NodePath("../../Target"))
	var capture:Array=[]
	ik.modification_processed.connect(func():capture.append(sk.get_bone_global_pose(4).origin))
	await process_frame
	sk.advance(1.0/60.0)
	for i in 4:
		await process_frame
		if capture.size()>0:break
	var row={"length":length,"target_y":y,"signals":capture.size(),"initial_norm":initial/length}
	if capture.size()>0:
		var tip:Vector3=capture[-1]
		row["tip_norm"]=[tip.x/length,tip.y/length,tip.z/length]
		row["residual_norm"]=tip.distance_to(target.position)/length
	row["initial_norm"]=[initial.x/length,initial.y/length,initial.z/length]
	world.queue_free()
	await process_frame
	return row
func run():
	for length in [.001,.01,.1,1.0,10.0,100.0]:
		for y in [.2,0.0]:
			data.append(await trial(length,y))
	print("NATIVE_IK_SCALE ",JSON.stringify(data))
	quit(0 if data.all(func(row):return row.signals>0) else 1)
