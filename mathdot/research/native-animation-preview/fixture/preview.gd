extends SceneTree

class PreviewSession:
	extends RefCounted
	const PATH="res://mathdot_preview_fixture.tscn"
	const FIXTURE_HASH="7553652a2623b0da2e41b896aeed30b5c8f358cb7d05ef4dad68bde63581b7ff"
	const LIMIT=32
	var scene:Node3D
	var player:AnimationPlayer
	var skeleton:Skeleton3D
	var sequence:int=0
	var closed:=false

	func open(host:Window)->bool:
		if closed or scene!=null or FileAccess.get_sha256(PATH)!=FIXTURE_HASH:
			return false
		var packed:=load(PATH) as PackedScene
		if packed==null:
			return false
		scene=packed.instantiate() as Node3D
		host.add_child(scene)
		skeleton=scene.get_node("Skeleton") as Skeleton3D
		player=scene.get_node("Player") as AnimationPlayer
		if skeleton.get_bone_count()!=2 or skeleton.get_bone_parent(1)!=0 or player.get_animation_list()!=PackedStringArray(["Preview"]):
			scene.free()
			scene=null
			return false
		player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		player.play("Preview")
		player.advance(0.0)
		return true

	func snapshot()->Dictionary:
		if closed or scene==null:
			return {"ok":false}
		skeleton.force_update_all_bone_transforms()
		return {"ok":true,"session":get_instance_id(),"sequence":sequence,
			"time":player.current_animation_position,"root_local_position":skeleton.get_bone_pose_position(0),
			"root_local_rotation":skeleton.get_bone_pose_rotation(0),
			"tip_local_position":skeleton.get_bone_pose_position(1),
			"tip_global":skeleton.get_bone_global_pose(1).origin}

	func request(session:Variant,expected_seq:Variant,kind:Variant,value:Variant)->Dictionary:
		if closed or scene==null or typeof(session)!=TYPE_INT or session!=get_instance_id() or typeof(expected_seq)!=TYPE_INT or expected_seq!=sequence or sequence>=LIMIT:
			return {"ok":false,"reason":"session or sequence"}
		if typeof(kind)!=TYPE_STRING or (kind!="seek" and kind!="step") or typeof(value)!=TYPE_FLOAT or not is_finite(value):
			return {"ok":false,"reason":"schema"}
		if kind=="seek":
			if value<0.0 or value>1.0:
				return {"ok":false,"reason":"range"}
			player.seek(value,true)
		else:
			if value<=0.0 or value>0.25 or player.current_animation_position+value>1.0:
				return {"ok":false,"reason":"range"}
			player.advance(value)
		sequence+=1
		return snapshot()

	func close()->bool:
		if closed or scene==null:
			return false
		player.stop()
		scene.free()
		scene=null
		closed=true
		return true

var checks:=0
var failed:=0
var max_error:=0.0

func _initialize()->void:
	call_deferred("_test")

func check(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failed+=1
		push_error(label)

func pose_matches(x:Dictionary,t:float)->bool:
	if not x.get("ok",false):
		return false
	var angle:=PI*t/2
	var expected_tip:=Vector3(cos(angle),t+sin(angle),0)
	var expected_q:=Quaternion(Vector3.BACK,angle)
	var err:float=max(abs(x.time-t),x.root_local_position.distance_to(Vector3(0,t,0)),
		x.tip_local_position.distance_to(Vector3.RIGHT),x.tip_global.distance_to(expected_tip),1.0-abs(x.root_local_rotation.dot(expected_q)))
	max_error=max(max_error,err)
	return err<0.00002

func _test()->void:
	var file_hash=FileAccess.get_sha256(PreviewSession.PATH)
	var a:=PreviewSession.new()
	var b:=PreviewSession.new()
	check(a.open(root) and b.open(root),"two independent fixture sessions")
	var sa=a.snapshot()
	var sb=b.snapshot()
	check(pose_matches(sa,0.0) and pose_matches(sb,0.0),"initial actual pose")
	var ia:int=sa.session
	var ib:int=sb.session
	check(ia!=ib,"separate session identities")
	check(pose_matches(a.request(ia,0,"seek",0.25),0.25),"actual seek quarter")
	check(pose_matches(b.snapshot(),0.0),"other session untouched")
	check(not a.request(ib,1,"seek",0.5).ok,"wrong session refused")
	check(not a.request(ia,0,"seek",0.5).ok,"stale sequence refused")
	check(not a.request(ia,1,"seek",1).ok,"integer time refused")
	check(not a.request(ia,1,"seek",NAN).ok,"non-finite refused")
	check(not a.request(ia,1,"seek",1.01).ok,"upper range refused")
	check(not a.request(ia,1,"seek",-0.01).ok,"lower range refused")
	check(not a.request(ia,1,"step",0.5).ok,"step bounded")
	check(not a.request(ia,1,"unknown",0.2).ok,"unknown action refused")
	check(a.snapshot().sequence==1 and pose_matches(a.snapshot(),0.25),"invalid requests preserve pose/revision")
	await process_frame
	await process_frame
	check(pose_matches(a.snapshot(),0.25) and pose_matches(b.snapshot(),0.0),"no automatic frame advancement")
	check(pose_matches(a.request(ia,1,"step",0.25),0.5),"actual native advance")
	check(pose_matches(a.request(ia,2,"step",0.25),0.75),"second native advance")
	check(pose_matches(a.request(ia,3,"seek",1.0),1.0),"actual endpoint seek")
	check(not a.request(ia,4,"step",0.01).ok,"step cannot overflow duration")
	check(pose_matches(a.request(ia,4,"seek",0.125),0.125),"backward seek")
	check(pose_matches(b.request(ib,0,"seek",0.875),0.875),"second independent pose")
	check(pose_matches(a.snapshot(),0.125),"first pose retained")
	for i in range(5,32):
		check(a.request(ia,i,"seek",0.125).ok,"bounded sequence")
	check(not a.request(ia,32,"seek",0.125).ok,"request cap")
	check(a.close() and not a.snapshot().ok and not a.request(ia,32,"seek",0.0).ok,"closed session refused")
	check(pose_matches(b.snapshot(),0.875),"closing first retains second")
	check(b.close(),"second close")
	check(file_hash==FileAccess.get_sha256(PreviewSession.PATH),"immutable fixture bytes")
	print("NATIVE_ANIMATION_PREVIEW_CHECKS=",checks," FAILED=",failed," MAX_POSE_ERROR=",max_error)
	quit(0 if failed==0 else 1)
