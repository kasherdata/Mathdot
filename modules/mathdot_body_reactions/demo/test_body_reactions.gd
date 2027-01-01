extends SceneTree
# GODOT --headless --path . --script res://test_body_reactions.gd
const Fixture = preload("res://fixture.gd")
var checks := 0
var failures := 0
var before := {}
var after := {}
var largest := 0.0
var foot_drift := 0.0

func _initialize() -> void:
	run.call_deferred()
	OS.low_processor_usage_mode = false

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures < 30:
			printerr("FAIL: ", label)

func snapshot(r: Dictionary) -> Dictionary:
	var out := {"q": [], "x": [], "p": []}
	for i in r.sk.get_bone_count():
		out.q.append(r.sk.get_bone_pose_rotation(i))
		out.p.append(r.sk.get_bone_pose_position(i))
		out.x.append(r.sk.get_bone_global_pose(i))
	return out

func step(r: Dictionary, seconds: float) -> void:
	r.sk.advance(seconds)
	await process_frame

func top(r: Dictionary, bone := "head") -> Vector3:
	return after.x[r.id[bone]].origin - before.x[r.id[bone]].origin

func inspect(r: Dictionary, label: String) -> void:
	for name_value in Fixture.PROTECTED + ["thigh_l", "shin_r"]:
		var i: int = r.id[name_value]
		foot_drift = maxf(foot_drift, before.x[i].origin.distance_to(after.x[i].origin))
		check(before.x[i].is_equal_approx(after.x[i]), label + " still: " + name_value)
	for i in r.sk.get_bone_count():
		check(before.p[i] == after.p[i] and after.q[i].is_finite() and after.q[i].is_normalized(), label + " only turns")
	for i in Fixture.REACT.size():
		var b: int = r.id[Fixture.REACT[i]]
		var angle := rad_to_deg(before.q[b].angle_to(after.q[b]))
		largest = maxf(largest, angle)
		check(angle <= Fixture.LIMIT[i] + 0.1, "%s limit of %s: %.1f" % [label, Fixture.REACT[i], angle])

func rig(scale := Vector3.ONE) -> Dictionary:
	var r := Fixture.add_rig(root, true, scale)
	if r.is_empty():
		quit(2)
		return r
	r.plant.modification_processed.connect(func(): before = snapshot(r))
	r.mod.modification_processed.connect(func(): after = snapshot(r))
	return r

func run() -> void:
	var r := rig(Vector3(1.25, 0.9, 1.1))
	if r.is_empty():
		return
	check(r.mod.get_reacting_bones().size() == Fixture.REACT.size(), "finds every joint")
	for b in Fixture.REACT:
		check(r.mod.get_reacting_bones().has(b), "finds " + b)
	var dirs := [Vector3.RIGHT, Vector3.LEFT, Vector3.FORWARD, Vector3.BACK]
	# The body gives way in the direction of the blow, in every animation.
	for mode in 3:
		for d: Vector3 in dirs:
			r.mod.clear_reactions()
			Fixture.pose(r, 0.3, mode)
			await step(r, 1.0 / 60)
			check(r.mod.add_hit(r.sk.global_transform * Vector3(0, 1.35, 0) - d * 0.15, d, 1.0), "hit taken")
			var most := 0.0
			for f in 120:
				Fixture.pose(r, 0.3, mode)
				await step(r, 1.0 / 60)
				inspect(r, "mode %d" % mode)
				most = maxf(most, (r.sk.global_basis * top(r)).dot(d))
			check(most > 0.05 and most < 0.4, "head goes with the blow: %.3f" % most)
			check(top(r).length() < 0.01, "settled after two seconds: %.4f" % top(r).length())
	# Ten heavy blows in a second, on top of an attack.
	r.mod.clear_reactions()
	for f in 120:
		Fixture.pose(r, f / 60.0, 2)
		if f < 60 and f % 6 == 0:
			r.mod.add_hit(r.sk.global_transform * Vector3(0.1, 1.4, 0.1), Vector3.LEFT, 3.0)
		await step(r, 1.0 / 60)
		inspect(r, "ten blows")
	for f in 240:
		Fixture.pose(r, 0, 0)
		await step(r, 1.0 / 60)
	check(r.mod.is_at_rest() and top(r) == Vector3.ZERO, "comes to rest")
	check(not r.mod.add_hit(Vector3.ZERO, Vector3.ZERO), "no direction, no hit")
	# 20, 30, 60 and 120 pictures a second move alike.
	var ends := []
	for rate in [20, 30, 60, 120]:
		r.mod.clear_reactions()
		Fixture.pose(r, 0, 0)
		r.mod.add_hit(r.sk.global_transform * Vector3(0.1, 1.4, 0.15), Vector3.FORWARD, 1.0)
		for f in rate / 5:
			Fixture.pose(r, 0, 0)
			await step(r, 1.0 / rate)
		ends.append(top(r))
	var apart := 0.0
	for e in ends:
		apart = maxf(apart, e.distance_to(ends[2]))
	check(apart < 0.002, "frame rates apart: %.5f" % apart)
	r.rig.queue_free()
	await process_frame

	# Leaning follows the movement of the node itself.
	r = rig()
	var speed := 0.0
	var forward := 0.0
	var back := 0.0
	for f in 180:
		speed = move_toward(speed, 5.0 if f < 90 else 0.0, 10.0 / 60)
		r.rig.position.z += speed / 60
		Fixture.pose(r, 0, 0)
		await step(r, 1.0 / 60)
		forward = maxf(forward, top(r).z)
		back = minf(back, top(r).z)
		inspect(r, "start and stop")
	check(forward > 0.02 and back < -0.02, "leans into the start %.3f and the stop %.3f" % [forward, back])
	var yaw := 0.0
	for f in 90:
		yaw += 2.5 / 60
		r.rig.rotation.y = yaw
		r.rig.position += Vector3(sin(yaw), 0, cos(yaw)) * 4.0 / 60
		Fixture.pose(r, 0, 0)
		await step(r, 1.0 / 60)
		inspect(r, "curve")
	check(top(r).x > 0.03, "leans into the curve %.3f" % top(r).x)
	for f in 120:
		Fixture.pose(r, 0, 0)
		await step(r, 1.0 / 60)
	r.rig.position += Vector3(40, 0, 5)
	Fixture.pose(r, 0, 0)
	await step(r, 1.0 / 60)
	check(top(r).length() < 0.001, "a teleport doesn't throw the body")
	r.rig.queue_free()
	await process_frame

	# Names of other skeletons.
	for names in [
		["Hips", "Spine", "Chest", "Neck", "Head", "LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand", "LeftFoot", "RightShoulder", "RightUpperArm", "RightLowerArm", "RightHand", "RightFoot"],
		["mixamorig_Hips", "mixamorig_Spine", "mixamorig_Spine1", "mixamorig_Neck", "mixamorig_Head", "mixamorig_LeftShoulder", "mixamorig_LeftArm", "mixamorig_LeftForeArm", "mixamorig_LeftHand", "mixamorig_LeftFoot", "mixamorig_RightShoulder", "mixamorig_RightArm", "mixamorig_RightForeArm", "mixamorig_RightHand", "mixamorig_RightFoot"],
		["pelvis", "spine_01", "spine_02", "neck_01", "head", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "foot_l", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "foot_r"],
		["hips", "spine", "chest", "neck", "head", "shoulder.L", "upper_arm.L", "forearm.L", "hand.L", "foot.L", "shoulder.R", "upper_arm.R", "forearm.R", "hand.R", "foot.R"],
		["Bip01 Pelvis", "Bip01 Spine1", "Bip01 Spine2", "Bip01 Neck", "Bip01 Head", "Bip01 L Clavicle", "Bip01 L UpperArm", "Bip01 L Forearm", "Bip01 L Hand", "Bip01 L Foot", "Bip01 R Clavicle", "Bip01 R UpperArm", "Bip01 R Forearm", "Bip01 R Hand", "Bip01 R Foot"],
	]:
		var sk := Skeleton3D.new()
		root.add_child(sk)
		var place := [1.0, 1.15, 1.35, 1.5, 1.6]
		for i in names.size():
			var b := sk.add_bone(names[i])
			var parent: int = [-1, 0, 1, 2, 3, 2, 5, 6, 7, 0, 2, 10, 11, 12, 0][i]
			sk.set_bone_parent(b, parent)
			var at := Vector3(0, place[mini(i, 4)], 0) if i < 5 else Vector3((1 if i < 10 else -1) * (0.1 if (i - 5) % 5 == 4 else 0.15 * ((i - 5) % 5 + 1)), 0.1 if (i - 5) % 5 == 4 else 1.45, 0)
			sk.set_bone_rest(b, Transform3D(Basis(), at - (sk.get_bone_global_rest(parent).origin if parent >= 0 else Vector3.ZERO)))
		sk.add_bone("ik_hand_l")
		sk.add_bone("ik_hand_r")
		sk.reset_bone_poses()
		var m: SkeletonModifier3D = ClassDB.instantiate("MathdotBodyReactions3D")
		sk.add_child(m)
		var found: PackedStringArray = m.get_reacting_bones()
		for i in names.size():
			check(found.has(names[i]) == (i not in [0, 8, 9, 13, 14]), "right choice: " + names[i])
		sk.queue_free()
	await process_frame

	# A crowd of fifty, all struck again and again.
	var crowd := []
	for i in 50:
		var actor := Fixture.add_rig(root, false)
		actor.rig.position = Vector3(i % 10, 0, i / 10) * 2.0
		crowd.append(actor)
	var times := []
	for pass_index in 2:
		for actor in crowd:
			actor.mod.active = pass_index == 1
		var spent := 0
		for f in 60:
			for actor in crowd:
				Fixture.pose(actor, f / 60.0, 1)
				if pass_index == 1 and f % 10 == 0:
					check(actor.mod.add_hit(actor.rig.global_position + Vector3(0, 1.4, 0.2), Vector3.FORWARD), "crowd hit")
			var begin := Time.get_ticks_usec()
			for actor in crowd:
				actor.sk.advance(1.0 / 60)
			await process_frame # the modifiers run at the end of the frame
			spent += Time.get_ticks_usec() - begin
		times.append(spent / 60000.0)
	for actor in crowd:
		actor.rig.queue_free()
	await process_frame
	print("BODY_REACTIONS checks=%d failures=%d largest turn=%.1f degrees, feet moved %.6f m, frame rates apart %.6f m" % [checks, failures, largest, foot_drift, apart])
	print("CROWD 50 struck characters: %.3f ms more a frame (%.3f without)" % [times[1] - times[0], times[0]])
	quit(1 if failures else 0)
