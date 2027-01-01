extends SceneTree
const REVISIONS={
	"baseline":"5ed2a877ff874a928918bc13ab64843ef1ef20d8b43efe3eed1b894bbd10d1e8",
	"equivalent":"dda647baa5fb23d1e66e987dcab686737d5ca66f9b54cc44502adbeefcadbfcb",
	"shifted":"65d82c705f16d756a946b4e749dde16e7d2478af6b94ce36c7fb5d7ac89cd501",
	"duration":"4a3a343a16b62ae6a95aa959122e9b930b01c22beadc824aa55b88da037b2083"
}
const ACTIONS=[
	["initial",0.0],["seek",0.25],["step",0.25],["step",0.25],
	["seek",1.0],["seek",0.125],["step",0.125]
]
const TIMES=[0.0,0.25,0.5,0.75,1.0,0.125,0.25]
const POSITION_TOL=0.00002
const TIME_TOL=0.000001
const ROTATION_TOL=0.000001
var checks:=0
var failures:=0

func _initialize()->void:
	call_deferred("_test")

func fixture_path(kind:String)->String:
	if not REVISIONS.has(kind):
		return ""
	return "res://regression_"+kind+".tscn"

func capture(player:AnimationPlayer,skeleton:Skeleton3D)->Dictionary:
	skeleton.force_update_all_bone_transforms()
	return {
		"time":player.current_animation_position,
		"root_position":skeleton.get_bone_pose_position(0),
		"root_rotation":skeleton.get_bone_pose_rotation(0),
		"tip_local":skeleton.get_bone_pose_position(1),
		"tip_global":skeleton.get_bone_global_pose(1).origin
	}

func record(kind:String)->Dictionary:
	var path:=fixture_path(kind)
	if path.is_empty() or FileAccess.get_sha256(path)!=REVISIONS[kind]:
		return {"ok":false,"reason":"fixture revision"}
	var packed:=load(path) as PackedScene
	var scene:=packed.instantiate() as Node3D
	root.add_child(scene)
	var player:=scene.get_node("Player") as AnimationPlayer
	var skeleton:=scene.get_node("Skeleton") as Skeleton3D
	if skeleton.get_bone_count()!=2 or skeleton.get_bone_parent(1)!=0 or player.get_animation_list()!=PackedStringArray(["Preview"]):
		scene.free()
		return {"ok":false,"reason":"fixture shape"}
	player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var duration:=player.get_animation("Preview").length
	player.play("Preview")
	player.advance(0.0)
	var trace=[]
	for action in ACTIONS:
		if action[0]=="seek":
			player.seek(action[1],true)
		elif action[0]=="step":
			player.advance(action[1])
		trace.append(capture(player,skeleton))
	player.stop()
	scene.free()
	return {"ok":true,"kind":kind,"revision":REVISIONS[kind],"duration":duration,
		"actions":ACTIONS.duplicate(true),"pose_trace":trace,"source_unchanged":FileAccess.get_sha256(path)==REVISIONS[kind]}

func coherent(t:Dictionary)->bool:
	if not t.get("ok",false) or not REVISIONS.has(t.get("kind","")) or t.get("revision","")!=REVISIONS[t.kind] or not t.get("source_unchanged",false) or t.get("actions",[])!=ACTIONS or t.get("pose_trace",[]).size()!=ACTIONS.size():
		return false
	for s in t.pose_trace:
		if typeof(s)!=TYPE_DICTIONARY or typeof(s.get("time"))!=TYPE_FLOAT or not is_finite(s.time):
			return false
		for key in ["root_position","tip_local","tip_global"]:
			if typeof(s.get(key))!=TYPE_VECTOR3 or not s[key].is_finite():
				return false
		if typeof(s.get("root_rotation"))!=TYPE_QUATERNION or not s.root_rotation.is_finite() or abs(s.root_rotation.length()-1.0)>ROTATION_TOL:
			return false
	return true

func compare(a:Dictionary,b:Dictionary,expected_base:String,expected_candidate:String)->Dictionary:
	if a.get("revision","")!=expected_base or b.get("revision","")!=expected_candidate:
		return {"ok":false,"reason":"stale revision"}
	if not coherent(a) or not coherent(b):
		return {"ok":false,"reason":"trace mismatch"}
	if abs(a.duration-b.duration)>TIME_TOL:
		return {"ok":true,"regression":true,"reason":"duration","duration_error":abs(a.duration-b.duration)}
	var pos_max:=0.0
	var time_max:=0.0
	var rotation_max:=0.0
	var worst_sample:=0
	for i in range(ACTIONS.size()):
		var x:Dictionary=a.pose_trace[i]
		var y:Dictionary=b.pose_trace[i]
		var err:float=max(x.root_position.distance_to(y.root_position),x.tip_local.distance_to(y.tip_local),x.tip_global.distance_to(y.tip_global))
		if err>pos_max:
			pos_max=err
			worst_sample=i
		time_max=max(time_max,abs(x.time-y.time))
		rotation_max=max(rotation_max,abs(1.0-abs(x.root_rotation.dot(y.root_rotation))))
	var regression:=pos_max>POSITION_TOL or time_max>TIME_TOL or rotation_max>ROTATION_TOL
	return {"ok":true,"regression":regression,"reason":"pose or time" if regression else "within tolerance",
		"max_position_error":pos_max,"max_time_error":time_max,"max_rotation_residual":rotation_max,"worst_sample":worst_sample}

func oracle(t:Dictionary,scale:float)->float:
	var err:=0.0
	for i in range(TIMES.size()):
		var time:float=TIMES[i]
		var s:Dictionary=t.pose_trace[i]
		var angle:=PI*time/2
		var q:=Quaternion(Vector3.BACK,angle)
		err=max(err,abs(s.time-time),s.root_position.distance_to(Vector3(0,scale*time,0)),
			s.tip_local.distance_to(Vector3.RIGHT),s.tip_global.distance_to(Vector3(cos(angle),scale*time+sin(angle),0)),
			abs(1.0-abs(s.root_rotation.dot(q))))
	return err

func check(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failures+=1
		push_error(label)

func encode_trace(t:Dictionary)->Dictionary:
	var rows=[]
	for x in t.pose_trace:
		var p:Vector3=x.root_position
		var q:Quaternion=x.root_rotation
		var l:Vector3=x.tip_local
		var g:Vector3=x.tip_global
		rows.append({"time":x.time,"root_position":[p.x,p.y,p.z],"root_rotation":[q.x,q.y,q.z,q.w],"tip_local":[l.x,l.y,l.z],"tip_global":[g.x,g.y,g.z]})
	return {"kind":t.kind,"revision":t.revision,"duration":t.duration,"actions":t.actions,"pose_trace":rows,"source_unchanged":t.source_unchanged}

func _test()->void:
	var baseline:=record("baseline")
	var repeated:=record("baseline")
	var equivalent:=record("equivalent")
	var shifted:=record("shifted")
	var duration:=record("duration")
	check(coherent(baseline) and coherent(repeated) and coherent(equivalent) and coherent(shifted) and coherent(duration),"known native traces")
	if failures:
		quit(1)
		return
	check(not record("other").ok,"unknown variant refused")
	check(baseline.pose_trace==repeated.pose_trace,"native replay exact")
	check(baseline.revision!=equivalent.revision and equivalent.revision!=shifted.revision,"different source revisions")
	var errors={"baseline":oracle(baseline,1.0),"equivalent":oracle(equivalent,1.0),"shifted":oracle(shifted,1.1),"duration":oracle(duration,1.0)}
	for kind in errors:
		check(errors[kind]<POSITION_TOL,"native pose oracle "+kind)
	var same:=compare(baseline,repeated,baseline.revision,repeated.revision)
	var equiv:=compare(baseline,equivalent,baseline.revision,equivalent.revision)
	var bad:=compare(baseline,shifted,baseline.revision,shifted.revision)
	var time_bad:=compare(baseline,duration,baseline.revision,duration.revision)
	check(same.ok and not same.regression and same.max_position_error==0.0 and same.max_time_error==0.0,"exact replay accepted")
	check(equiv.ok and not equiv.regression,"equivalent rekey accepted")
	check(bad.ok and bad.regression and abs(bad.max_position_error-0.1)<POSITION_TOL and bad.worst_sample==4 and bad.max_time_error==0.0,"drift regression detected")
	check(time_bad.ok and time_bad.regression and time_bad.reason=="duration" and abs(time_bad.duration_error-0.25)<TIME_TOL,"duration regression detected")
	check(compare(baseline,shifted,baseline.revision,equivalent.revision).reason=="stale revision","stale expected revision refused")
	var wrong:=equivalent.duplicate(true)
	wrong.actions[1][1]=0.33
	check(compare(baseline,wrong,baseline.revision,equivalent.revision).reason=="trace mismatch","mismatched sequence refused")
	for kind in REVISIONS:
		check(FileAccess.get_sha256(fixture_path(kind))==REVISIONS[kind],"source bytes unchanged "+kind)
	print("REGRESSION_EVIDENCE="+JSON.stringify({"baseline":encode_trace(baseline),"equivalent":encode_trace(equivalent),"shifted":encode_trace(shifted),"duration":encode_trace(duration),"comparisons":{"same":same,"equivalent":equiv,"shifted":bad,"duration":time_bad},"oracle_errors":errors}))
	print("NATIVE_ANIMATION_REGRESSION_CHECKS=",checks," FAILED=",failures)
	quit(0 if failures==0 else 1)
