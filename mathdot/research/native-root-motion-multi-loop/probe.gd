extends SceneTree
func _initialize()->void:call_deferred("_run")
func v(vv:Vector3)->Array:return [vv.x,vv.y,vv.z]
func q(qq:Quaternion)->Array:return [qq.x,qq.y,qq.z,qq.w]
func make_anim(len0:float,loop0:int,turn:bool)->Animation:
	var a:=Animation.new();a.length=len0;a.loop_mode=loop0;var p:=a.add_track(Animation.TYPE_POSITION_3D);a.track_set_path(p,NodePath("Sk:Root"));a.position_track_insert_key(p,0.,Vector3.ZERO);a.position_track_insert_key(p,len0,Vector3(.4*len0,0,0));a.track_set_interpolation_loop_wrap(p,false)
	var r:=a.add_track(Animation.TYPE_ROTATION_3D);a.track_set_path(r,NodePath("Sk:Root"));a.rotation_track_insert_key(r,0.,Quaternion.IDENTITY);a.rotation_track_insert_key(r,len0,Quaternion(Vector3.UP,.8*len0 if turn else 0.));a.track_set_interpolation_loop_wrap(r,false)
	return a
func run_case(len0:float,loop0:int,turn:bool,local:bool,speed:float,phase:float,cycles:float,partition:bool)->Dictionary:
	var host:=Node3D.new();var sk:=Skeleton3D.new();sk.name="Sk";sk.add_bone("Root");sk.set_bone_rest(0,Transform3D.IDENTITY);host.add_child(sk);var ap:=AnimationPlayer.new();host.add_child(ap);root.add_child(host)
	var a:=make_anim(len0,loop0,turn);var lib:=AnimationLibrary.new();lib.add_animation(&"Move",a);ap.add_animation_library(&"",lib);ap.root_motion_track=NodePath("Sk:Root");ap.root_motion_local=local;ap.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var events:Array=[];ap.animation_started.connect(func(nm):events.append(["start",String(nm)]));ap.animation_finished.connect(func(nm):events.append(["finish",String(nm)]))
	ap.play(&"Move",-1.,speed,speed<0.);ap.seek(phase*len0,true);ap.advance(0.);var initial:float=ap.current_animation_position;var initial_events:Array=events.duplicate();events.clear()
	var steps:Array=[]
	if partition:
		var n:int=roundi(cycles*8.)
		for i in range(n):steps.append(len0/8.)
	else:steps.append(cycles*len0)
	var sum:=Vector3.ZERO;var rot:=Quaternion.IDENTITY;var trace:Array=[];var last:=initial
	for d in steps:
		ap.advance(d);var dp:Vector3=ap.get_root_motion_position();var dr:Quaternion=ap.get_root_motion_rotation();sum+=dp;rot=(rot*dr).normalized()
		trace.append({"dt":d,"before":last,"after":ap.current_animation_position,"delta_p":v(dp),"delta_q":q(dr),"accum_p":v(ap.get_root_motion_position_accumulator()),"is_playing":ap.is_playing(),"visible":v(sk.get_bone_pose_position(0))});last=ap.current_animation_position
	var result={"length":len0,"loop":loop0,"turn":turn,"local":local,"speed":speed,"phase":phase,"cycles":cycles,"partition":partition,"initial":initial,"final":ap.current_animation_position,"total_p":v(sum),"total_q":q(rot),"trace":trace,"events":events.duplicate(),"initial_events":initial_events,"is_playing":ap.is_playing()};root.remove_child(host);host.free();return result
func _run()->void:
	var rows:Array=[]
	for len0 in [.125,1.]:
		for loop0 in [Animation.LOOP_NONE,Animation.LOOP_LINEAR,Animation.LOOP_PINGPONG]:
			for speed in [-1.,1.]:
				for phase in [.125,.75]:
					for cycles in [.25,.75,1.,1.25,2.,2.75,3.125,5.5]:
						for partition in [false,true]:rows.append(run_case(len0,int(loop0),true,false,speed,phase,cycles,partition))
	# Identity rotation local path should agree with global position-only extraction.
	for len0 in [.125,1.]:
		for speed in [-1.,1.]:
			for cycles in [.25,1.25,2.75,5.5]:
				for partition in [false,true]:rows.append(run_case(len0,Animation.LOOP_LINEAR,false,true,speed,.125,cycles,partition))
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify(rows));f.close();print("native root motion cases=",rows.size());quit()
