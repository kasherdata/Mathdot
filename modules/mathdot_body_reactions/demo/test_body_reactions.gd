extends SceneTree
const Fixture = preload("res://fixture.gd")
var checks := 0
var failures := 0
var reference := false
var previous := {}
var output := {}
var visible_changes := 0
var max_offset := 0.0
var max_foot_drift := 0.0

func _initialize() -> void:
	reference = "--reference" in OS.get_cmdline_user_args()
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL: ", label)

func angle(a: Quaternion, b: Quaternion) -> float:
	return 2.0 * acos(clampf(absf(a.normalized().dot(b.normalized())), 0.0, 1.0))

func snapshot(r: Dictionary) -> Dictionary:
	var sk: Skeleton3D = r.sk
	var q: Array[Quaternion] = []
	var xforms: Array[Transform3D] = []
	var pos: Array[Vector3] = []
	var scale_values: Array[Vector3] = []
	for i in sk.get_bone_count():
		q.append(sk.get_bone_pose_rotation(i))
		pos.append(sk.get_bone_pose_position(i))
		scale_values.append(sk.get_bone_pose_scale(i))
		xforms.append(sk.get_bone_global_pose(i))
	return {"q":q,"x":xforms,"pos":pos,"s":scale_values}

func capture_before(r: Dictionary) -> void:
	previous = snapshot(r)

func capture_after(r: Dictionary) -> void:
	output = snapshot(r)

func inspect_pose(r: Dictionary, label: String) -> void:
	check(not previous.is_empty() and not output.is_empty(), label + " actual modifier callbacks")
	if previous.is_empty() or output.is_empty(): return
	for name_value in Fixture.PROTECTED:
		var i: int = r.id[name_value]
		var before: Transform3D = previous.x[i]
		var after: Transform3D = output.x[i]
		var drift := before.origin.distance_to(after.origin)
		max_foot_drift = maxf(max_foot_drift, drift)
		check(before.is_equal_approx(after), label + " protected global transform " + name_value)
	for b in r.sk.get_bone_count():
		check(previous.pos[b] == output.pos[b] and previous.s[b] == output.s[b], label + " local position/scale unchanged")
	for i in Fixture.REACT.size():
		var b: int = r.id[Fixture.REACT[i]]
		var offset := angle(previous.q[b], output.q[b])
		max_offset = maxf(max_offset, rad_to_deg(offset))
		if offset > 0.01: visible_changes += 1
		check(offset <= deg_to_rad(Fixture.OFFSET[i]) + 0.002, label + " additive cone")
		var rest: Quaternion = r.sk.get_bone_rest(b).basis.get_rotation_quaternion()
		var base_angle := angle(previous.q[b], rest)
		var final_angle := angle(output.q[b], rest)
		check(final_angle <= maxf(base_angle,deg_to_rad(Fixture.TOTAL[i])) + 0.002, label + " total cone")

func settle(r: Dictionary, dt: float) -> void:
	r.sk.advance(dt)
	await process_frame
	await process_frame

func run() -> void:
	var r := Fixture.add_rig(root, reference, true, Vector3(1.25,0.9,1.1))
	if r.is_empty():
		printerr("Native module missing. --reference is stock-only.")
		quit(2)
		return
	r.plant.modification_processed.connect(capture_before.bind(r))
	r.mod.modification_processed.connect(capture_after.bind(r))
	check(r.mesh.mesh.get_surface_count() == 3 and r.mesh.skin.get_bind_count() == r.sk.get_bone_count(), "actual three-surface skinned mesh and binds")
	check(r.mod.call("is_configured"), "configured")
	for surface in r.mesh.mesh.get_surface_count():
		check(r.mesh.mesh.get("_surfaces")[surface].has("lods"),"actual mesh LOD preserved")
	check(r.mod.call("add_hit",Vector3(100,100,100),Vector3.BACK,1.0,0.8),"out-of-range input queued")
	await settle(r,1.0/60)
	check(r.mod.call("get_last_consumed_hits")==1 and r.mod.call("get_last_effective_hits")==0,"remote hit explicitly measured zero influence")
	check(not r.mod.call("add_hit",Vector3.ZERO,Vector3.ZERO,1.0), "zero direction refusal")
	check(not r.mod.call("set_motion",Vector3.ZERO,Vector3.ZERO,100.0), "invalid yaw refusal")
	check(not r.mod.call("configure",PackedStringArray(["pelvis"]),PackedStringArray(Fixture.PROTECTED),PackedFloat32Array([15]),PackedFloat32Array([35]),PackedFloat32Array([1]),PackedFloat32Array([1])), "protected pelvis refusal")
	check(r.mod.call("is_configured"),"failed config atomic")
	var dirs := [Vector3.RIGHT,Vector3.LEFT,Vector3.FORWARD,Vector3.BACK]
	for mode in 3:
		r.mod.call("clear_reactions")
		var stage_changes := visible_changes
		for f in 60:
			Fixture.pose(r, f/60.0, mode)
			r.mod.call("set_motion",Vector3(0,0,-3),Vector3(2,0,0) if f < 30 else Vector3.ZERO, 1.0 if f < 30 else 0.0)
			if f % 15 == 0:
				var d: Vector3 = dirs[f/15]
				var pivot: Vector3 = r.sk.global_transform * r.sk.get_bone_global_pose(r.id.chest).origin
				check(r.mod.call("add_hit",pivot-d*0.28,d,0.9,0.8), "four-side hit queued")
			previous = {}
			output = {}
			await settle(r,1.0/60.0)
			inspect_pose(r,"mode %d frame %d" % [mode,f])
		check(visible_changes > stage_changes,"each mode has actual reactions")
	# Ten hits in one second overlay the attack and lean simultaneously.
	r.mod.call("clear_reactions")
	for f in 60:
		Fixture.pose(r,f/60.0,2)
		if f % 6 == 0:
			var p: Vector3 = r.sk.global_transform * r.sk.get_bone_global_pose(r.id.chest).origin
			check(r.mod.call("add_hit",p+Vector3(0.15,0.2,0),Vector3.LEFT,1.0,0.8),"stacked hit")
		r.mod.call("set_motion",Vector3(0,0,-5),Vector3(6,0,0),2.0)
		await settle(r,1.0/60.0)
		inspect_pose(r,"ten-hit burst")
	# No correction of an authored pose outside the optional total cone.
	Fixture.pose(r,0,0)
	r.sk.set_bone_pose_rotation(r.id.chest,Quaternion(Vector3.UP,deg_to_rad(75)))
	await settle(r,1.0/60)
	check(angle(previous.q[r.id.chest],output.q[r.id.chest]) < 0.001,"out-of-cone base pose unmodified")
	# Clear, then confirm actual return to baseline before any new event.
	r.mod.call("clear_reactions")
	Fixture.pose(r,0,0)
	await settle(r,1.0/60)
	for name_value in Fixture.REACT:
		check(angle(previous.q[r.id[name_value]],output.q[r.id[name_value]]) < 0.002,"clear returns to incoming pose")
	for i in 16: check(r.mod.call("add_hit",Vector3(0,1.4,0),Vector3.BACK,0.2,0.8),"queue accepts bounded slot")
	check(not r.mod.call("add_hit",Vector3(0,1.4,0),Vector3.BACK,0.2,0.8) and r.mod.call("get_pending_hits")==16,"queue overflow explicit")
	await settle(r,1.0/60)
	check(r.mod.call("get_pending_hits")==12 and r.mod.call("get_last_consumed_hits")==4,"burst work spread over updates")
	for i in 3: await settle(r,1.0/60)
	check(r.mod.call("get_pending_hits")==0,"backlog drains without silent discard")
	r.mod.call("clear_reactions")
	# Topology changes without version bump must invalidate even after success.
	r.sk.set_bone_parent(r.id.foot_l,r.id.chest)
	await settle(r,1.0/60)
	check(not r.mod.call("is_configured"),"changed protected ancestry invalidates")
	r.rig.queue_free()
	await process_frame
	# Fifty simultaneous skeletons with one shared skin/mesh, independent reactions.
	var crowd: Array[Dictionary] = []
	var common := Fixture.add_rig(root,reference,true)
	var mesh: Mesh = common.mesh.mesh
	var skin: Skin = common.mesh.skin
	for i in 50:
		var actor := Fixture.add_rig(root,reference,false)
		actor.rig.position = Vector3((i % 10)*2.0,0,(i/10)*2.0)
		var instance := MeshInstance3D.new()
		actor.rig.add_child(instance)
		instance.mesh = mesh
		instance.skin = skin
		instance.skeleton = instance.get_path_to(actor.sk)
		crowd.append(actor)
	var start := Time.get_ticks_usec()
	var submission_usec := 0
	for f in 15:
		var begin := Time.get_ticks_usec()
		for actor in crowd:
			Fixture.pose(actor,f/60.0,1)
			actor.mod.call("set_motion",Vector3(0,0,-4),Vector3(4,0,0),0.7)
			if f % 6 == 0:
				check(actor.mod.call("add_hit",actor.rig.global_position+Vector3(0,1.4,0.2),Vector3.FORWARD,1.0,0.8),"crowd hit admitted")
			actor.sk.advance(1.0/60)
		submission_usec += Time.get_ticks_usec()-begin
		await process_frame
		await process_frame
	for actor in crowd:
		check(actor.mod.call("get_pending_hits")==0 and actor.mod.call("is_configured"),"crowd queue drained")
		actor.rig.queue_free()
	common.rig.queue_free()
	await process_frame
	print("BODY_REACTIONS reference=",reference," checks=",checks," failures=",failures," visible_offset_samples=",visible_changes," max_offset_deg=",max_offset," max_protected_origin_drift=",max_foot_drift)
	print("CROWD 50 x15 submission+animation_us=",submission_usec," wall_ms=",(Time.get_ticks_usec()-start)/1000.0)
	quit(1 if failures else 0)
