extends SceneTree
var rng=RandomNumberGenerator.new()
var failures=0
func unit_rand()->Vector3:
	var v=Vector3(rng.randf_range(-1,1),rng.randf_range(-1,1),rng.randf_range(-1,1))
	return v.normalized() if v.length()>.01 else Vector3.RIGHT
func sample(links:Array, target:Vector3, L:float, opt:bool, kind:String)->Dictionary:
	var w=Node3D.new()
	root.add_child(w)
	var s=Skeleton3D.new();s.name="Rig";s.modifier_callback_mode_process=Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	w.add_child(s)
	var offset=Vector3(.1,.05,-.08)*L if kind=="translated" else Vector3.ZERO
	for i in range(links.size()+1):
		s.add_bone("b%d"%i)
		if i>0:s.set_bone_parent(i,i-1)
		var p=links[i-1]*L if i>0 else offset
		s.set_bone_rest(i,Transform3D(Basis.IDENTITY,p))
		s.set_bone_pose_position(i,p);s.set_bone_pose_rotation(i,Quaternion.IDENTITY)
	var t=Node3D.new();t.name="Target";w.add_child(t);t.position=offset+target*L
	var ik=JacobianIK3D.new();s.add_child(ik)
	ik.setting_count=1;ik.deterministic=true;ik.max_iterations=30;ik.angular_delta_limit=.2;ik.min_distance=L*1.0e-8
	ik.set_root_bone(0,0);ik.set_end_bone(0,links.size());ik.set_extend_end_bone(0,false);ik.set_target_node(0,NodePath("../../Target"))
	ik.normalize_small_chains=opt
	if kind=="axis":
		ik.set_joint_rotation_axis(0,0,SkeletonModifier3D.ROTATION_AXIS_Z)
		# A noncollinear first link is required; caller uses planar X/Y first link.
		if ik.get_joint_rotation_axis(0,0)!=SkeletonModifier3D.ROTATION_AXIS_Z:failures+=1
	var cap=[]
	ik.modification_processed.connect(func():
		var pts=[]
		for i in range(links.size()+1):pts.append((s.get_bone_global_pose(i).origin-offset)/L)
		cap.append(pts))
	await process_frame
	s.advance(1.0/60)
	for j in range(4):
		await process_frame
		if cap.size()>0:break
	var row={}
	if cap.size()==0:failures+=1
	else:
		var pts: Array=cap.back()
		var err=pts.back().distance_to(target)
		row={"pose":pts,"residual":err,"link_drift":0.0}
		for i in links.size():
			row.link_drift=max(row.link_drift,abs(pts[i].distance_to(pts[i+1])-links[i].length()))
	w.queue_free()
	await process_frame
	return row
func pose_diff(a:Dictionary,b:Dictionary)->float:
	if a.is_empty() or b.is_empty():return INF
	var p=0.0
	for i in a.pose.size():p=max(p,a.pose[i].distance_to(b.pose[i]))
	return p
func run():
	rng.seed=9182026
	var scales=[.001,.004,.02,.08,.124,.126,.2,.5,.9,1.0,10.0]
	var stats={}
	for L in scales:stats[str(L)]={"n":0,"better":0,"equal":0,"worse":0,"max_unit_diff":0.0,"max_raw_opt_diff":0.0,"max_raw_res":0.0,"max_opt_res":0.0,"max_link_drift":0.0,"max_worsen":0.0}
	var examples=[]
	for k in range(80):
		var n=2+k%7
		var links=[]
		var lens=[]
		var sum=0.0
		for i in n:
			var l=rng.randf_range(.25,1.75)
			lens.append(l);sum+=l
		for i in n:
			var dir=Vector3.RIGHT if k%5==0 else unit_rand()
			var l=lens[i]/sum
			links.append(dir*l)
		var target=Vector3(.68,.24,.12) if k%5==0 else unit_rand()*([.1,.37,.72,1.05,1.3][k%5])
		var kind="translated" if k%5==0 else "plain"
		var unit=await sample(links,target,1.0,false,kind)
		for L in scales:
			var raw=await sample(links,target,L,false,kind)
			var opt=await sample(links,target,L,true,kind)
			if unit.is_empty() or raw.is_empty() or opt.is_empty():continue
			var q=stats[str(L)]
			q.n+=1
			var diff=opt.residual-raw.residual
			if diff>0.00001:
				q.worse+=1
				q.max_worsen=max(q.max_worsen,diff)
				examples.append({"shape":k,"length":L,"raw":raw.residual,"opt":opt.residual})
			elif diff<-.00001:q.better+=1
			else:q.equal+=1
			q.max_unit_diff=max(q.max_unit_diff,pose_diff(unit,opt))
			q.max_raw_opt_diff=max(q.max_raw_opt_diff,pose_diff(raw,opt))
			q.max_raw_res=max(q.max_raw_res,raw.residual)
			q.max_opt_res=max(q.max_opt_res,opt.residual)
			q.max_link_drift=max(q.max_link_drift,opt.link_drift)
	print("NATIVE_IK_FRESH_V3 ",JSON.stringify({"stats":stats,"worse_examples":examples,"failures":failures}))
	quit(0 if failures==0 else 1)
func _initialize():
	call_deferred("run")
