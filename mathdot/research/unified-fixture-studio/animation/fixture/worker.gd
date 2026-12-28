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


const REQ="res://.mailbox/request.json"
const RES="res://.mailbox/response.json"
var session:=PreviewSession.new()
var token:String
var transport:=0

func _initialize()->void:
	call_deferred("_run")

func exact(d:Variant,keys:Array)->bool:
	if typeof(d)!=TYPE_DICTIONARY or d.size()!=keys.size():
		return false
	for k in keys:
		if not d.has(k):
			return false
	return true

func observe()->Dictionary:
	var s=session.snapshot()
	if not s.ok:
		return {"ok":false}
	var p:Vector3=s.root_local_position
	var q:Quaternion=s.root_local_rotation
	var t:Vector3=s.tip_local_position
	var g:Vector3=s.tip_global
	return {"ok":true,"session":token,"revision":s.sequence,"time":s.time,
		"root_local_position":[p.x,p.y,p.z],"root_local_rotation":[q.x,q.y,q.z,q.w],
		"tip_local_position":[t.x,t.y,t.z],"tip_global":[g.x,g.y,g.z]}

func respond(seq:int,data:Dictionary)->bool:
	if FileAccess.file_exists(RES) or FileAccess.file_exists(RES+".tmp"):
		return false
	var out:=FileAccess.open(RES+".tmp",FileAccess.WRITE)
	if out==null:
		return false
	out.store_string(JSON.stringify({"seq":seq,"data":data}))
	out.close()
	return DirAccess.rename_absolute(RES+".tmp",RES)==OK

func _run()->void:
	if not session.open(root):
		quit(1)
		return
	token=Crypto.new().generate_random_bytes(16).hex_encode()
	if token.length()!=32 or not respond(0,observe()):
		quit(1)
		return
	var opened:=Time.get_ticks_msec()
	while transport<100 and Time.get_ticks_msec()-opened<300000:
		await create_timer(0.02).timeout
		if not FileAccess.file_exists(REQ):
			continue
		var f:=FileAccess.open(REQ,FileAccess.READ)
		if f==null or f.get_length()>4096:
			quit(2)
			return
		var req=JSON.parse_string(f.get_as_text())
		f.close()
		if DirAccess.remove_absolute(REQ)!=OK or not exact(req,["seq","op","args"]) or typeof(req.seq)!=TYPE_FLOAT or req.seq!=transport+1 or typeof(req.op)!=TYPE_STRING:
			quit(3)
			return
		transport+=1
		if req.op=="close" and exact(req.args,[]):
			var ok=session.close() and FileAccess.get_sha256(PreviewSession.PATH)==PreviewSession.FIXTURE_HASH
			if not respond(transport,{"ok":ok,"source_unchanged":ok}):
				quit(4)
				return
			quit(0 if ok else 5)
			return
		var data={"ok":false,"reason":"schema"}
		if req.op=="read" and exact(req.args,[]):
			data=observe()
		elif (req.op=="seek" or req.op=="step") and exact(req.args,["session","revision","seconds"]):
			var a:Dictionary=req.args
			if typeof(a.session)==TYPE_STRING and a.session==token and typeof(a.revision)==TYPE_FLOAT and is_finite(a.revision) and a.revision>=0.0 and a.revision<=32.0 and floor(a.revision)==a.revision and typeof(a.seconds)==TYPE_FLOAT:
				var checked=session.request(session.get_instance_id(),int(a.revision),req.op,a.seconds)
				data=observe() if checked.ok else checked
			else:
				data={"ok":false,"reason":"session or revision"}
		if not respond(transport,data):
			quit(6)
			return
	quit(7)
