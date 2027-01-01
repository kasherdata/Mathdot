extends SceneTree

const MAX_VERTICES := 10000
const MAX_BONES := 128
const MAX_CLIPS := 32
const MAX_TRACKS := 64
const MAX_KEYS := 1024
const EPS := 0.0001
const MAX_DIAGNOSTICS := 128

func diag(out: Array, code: String, context: String) -> void:
	if out.size() < MAX_DIAGNOSTICS:
		out.append({"code": code, "context": context})
	elif out.size() == MAX_DIAGNOSTICS:
		out.append({"code": "DIAGNOSTICS_TRUNCATED", "context": "limit"})

func make_fixture(kind: String) -> Node3D:
	var model := Node3D.new()
	model.name = "Fixture"
	var sk := Skeleton3D.new()
	sk.name = "Skeleton"
	model.add_child(sk)
	sk.add_bone("root")
	sk.add_bone("arm")
	sk.set_bone_parent(1,0)
	sk.set_bone_rest(1, Transform3D(Basis.IDENTITY, Vector3(0,1,0)))
	var skin := Skin.new()
	skin.add_named_bind("root", Transform3D.IDENTITY)
	skin.add_named_bind("missing" if kind == "missing_bone" else "arm", Transform3D(Basis.IDENTITY,Vector3(0,-1,0)))
	var mesh := ArrayMesh.new()
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO,Vector3.RIGHT,Vector3.UP])
	arrays[Mesh.ARRAY_BONES] = PackedInt32Array([0,1,0,0,0,1,0,0,1,0,0,0])
	arrays[Mesh.ARRAY_WEIGHTS] = PackedFloat32Array([0.5,0.25 if kind == "weights" else 0.5,0,0,1,0,0,0,1,0,0,0])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var instance := MeshInstance3D.new()
	instance.name = "Mesh"
	instance.mesh = mesh
	instance.skin = skin
	instance.skeleton = NodePath("../Skeleton")
	model.add_child(instance)
	var player := AnimationPlayer.new()
	player.name = "Player"
	model.add_child(player)
	var clip := Animation.new()
	clip.length = 1.0
	var track := clip.add_track(Animation.TYPE_POSITION_3D)
	clip.track_set_path(track,NodePath("Skeleton:unknown" if kind == "orphan" else "Skeleton:arm"))
	clip.position_track_insert_key(track,0.0,Vector3.ZERO)
	clip.position_track_insert_key(track,1.5 if kind == "duration" else 1.0,Vector3(0,1,0))
	var rt := clip.add_track(Animation.TYPE_ROTATION_3D)
	clip.track_set_path(rt,NodePath("Skeleton:arm"))
	clip.rotation_track_insert_key(rt,0.0,Quaternion.IDENTITY)
	clip.rotation_track_insert_key(rt,1.0,Quaternion(Vector3.UP, PI/2))
	if kind == "unsupported":
		var mt := clip.add_track(Animation.TYPE_METHOD)
		clip.track_set_path(mt,NodePath("Skeleton"))
		clip.track_insert_key(mt, 0.5, {"method": "clear_bones", "args": []})
	if kind == "space":
		instance.position.x = 1.0
	if kind == "bind":
		skin.set_bind_pose(1, Transform3D.IDENTITY)
	var lib := AnimationLibrary.new()
	lib.add_animation("raise",clip)
	player.add_animation_library("",lib)
	return model

func inspect(sk: Skeleton3D, mi: MeshInstance3D, player: AnimationPlayer) -> Dictionary:
	var errors: Array = []
	var samples: Array = []
	if mi.get_parent() != sk.get_parent() or player.get_parent() != sk.get_parent() or mi.skeleton != NodePath("../Skeleton") or sk.name != &"Skeleton" or player.root_node != NodePath(".."):
		diag(errors,"UNSUPPORTED_LAYOUT","fixture")
		return {"diagnostics":errors,"samples":samples}
	if not sk.transform.is_equal_approx(Transform3D.IDENTITY) or not mi.transform.is_equal_approx(Transform3D.IDENTITY):
		diag(errors,"UNSUPPORTED_TRANSFORM_SPACE","fixture")
		return {"diagnostics":errors,"samples":samples}
	var bone_count := sk.get_bone_count()
	if bone_count < 1 or bone_count > MAX_BONES:
		diag(errors,"BONE_LIMIT","skeleton")
		return {"diagnostics":errors,"samples":samples}
	for i in range(bone_count):
		if not sk.get_bone_rest(i).is_finite() or absf(sk.get_bone_rest(i).basis.determinant()) < EPS:
			diag(errors,"INVALID_REST",str(i))
	var skin := mi.skin
	if skin == null or skin.get_bind_count() > MAX_BONES:
		diag(errors,"SKIN_LIMIT","mesh")
		return {"diagnostics":errors,"samples":samples}
	var bind_count := skin.get_bind_count()
	for i in range(bind_count):
		var n := skin.get_bind_name(i)
		var bone := sk.find_bone(n) if n != &"" else skin.get_bind_bone(i)
		if bone < 0 or bone >= bone_count:
			diag(errors,"MISSING_BONE","bind:%d"%i)
		else:
			var bind := skin.get_bind_pose(i)
			if not bind.is_finite() or absf(bind.basis.determinant()) < EPS:
				diag(errors,"INVALID_BIND",str(i))
			elif not (sk.get_bone_global_rest(bone) * bind).is_equal_approx(Transform3D.IDENTITY):
				diag(errors,"REST_BIND_MISMATCH","bind:%d"%i)
	if mi.mesh == null or mi.mesh.get_surface_count() > 8:
		diag(errors,"SURFACE_LIMIT","mesh")
		return {"diagnostics":errors,"samples":samples}
	for s in range(mi.mesh.get_surface_count()):
		if mi.mesh.surface_get_array_len(s) > MAX_VERTICES:
			diag(errors,"VERTEX_LIMIT",str(s))
			continue
		var a := mi.mesh.surface_get_arrays(s)
		var n: int = a[Mesh.ARRAY_VERTEX].size()
		var bones: PackedInt32Array = a[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
		var influences := 8 if mi.mesh.surface_get_format(s) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS else 4
		if bones.size() != n*influences or weights.size() != n*influences:
			diag(errors,"WEIGHT_LAYOUT",str(s))
			continue
		for v in range(n):
			var sum := 0.0
			for j in range(influences):
				var index := v*influences+j
				var w := weights[index]
				sum += w
				if not is_finite(w) or w < 0.0:
					diag(errors,"INVALID_WEIGHT","%d:%d:%d"%[s,v,j])
				if w > 0 and (bones[index] < 0 or bones[index] >= bind_count):
					diag(errors,"INVALID_BIND_INDEX","%d:%d:%d"%[s,v,j])
			if not is_finite(sum) or absf(sum-1.0) > EPS:
				diag(errors,"WEIGHT_SUM","%d:%d"%[s,v])
	var names := player.get_animation_list()
	if names.size() > MAX_CLIPS:
		diag(errors,"CLIP_LIMIT","player")
		return {"diagnostics":errors,"samples":samples}
	for name in names:
		var clip := player.get_animation(name)
		var start: int = errors.size()
		if start > MAX_DIAGNOSTICS:
			break
		if not is_finite(clip.length) or clip.length <= 0.0 or clip.get_track_count() > MAX_TRACKS:
			diag(errors,"CLIP_LIMIT",str(name))
			continue
		for t in range(clip.get_track_count()):
			var key_count := clip.track_get_key_count(t)
			var ctx := "%s:%d"%[name,t]
			if key_count < 1 or key_count > MAX_KEYS:
				diag(errors,"KEY_LIMIT",ctx)
				continue
			var kind := clip.track_get_type(t)
			if kind not in [Animation.TYPE_POSITION_3D, Animation.TYPE_ROTATION_3D, Animation.TYPE_SCALE_3D]:
				diag(errors,"UNSUPPORTED_TRACK",ctx)
				continue
			var path := clip.track_get_path(t)
			if path.get_name_count() != 1 or path.get_name(0) != sk.name or path.get_subname_count() != 1 or sk.find_bone(path.get_subname(0)) < 0:
				diag(errors,"ORPHAN_TRACK",ctx)
				continue
			var previous := -INF
			for k in range(key_count):
				var time := clip.track_get_key_time(t,k)
				if not is_finite(time) or time < 0.0 or time > clip.length+EPS or time <= previous:
					diag(errors,"KEY_TIME",ctx+":"+str(k))
				previous = time
				var value: Variant = clip.track_get_key_value(t,k)
				if not value.is_finite() or (kind == Animation.TYPE_ROTATION_3D and absf(value.length()-1.0)>EPS):
					diag(errors,"INVALID_TRANSFORM_KEY",ctx+":"+str(k))
		if errors.size() != start:
			continue
		for t in range(clip.get_track_count()):
			for frac in [0.0,0.25,0.5,0.75,1.0]:
				var time: float = frac*clip.length
				var value: Variant
				match clip.track_get_type(t):
					Animation.TYPE_POSITION_3D: value = clip.position_track_interpolate(t,time)
					Animation.TYPE_ROTATION_3D: value = clip.rotation_track_interpolate(t,time)
					Animation.TYPE_SCALE_3D: value = clip.scale_track_interpolate(t,time)
				if not value.is_finite():
					diag(errors,"INVALID_SAMPLE","%s:%d:%s"%[name,t,frac])
				var components := [value.x,value.y,value.z]
				if value is Quaternion:
					components.append(value.w)
				samples.append({"clip":name,"track":t,"fraction":frac,"value":components})
	return {"diagnostics":errors,"samples":samples}

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var expected := {"good":[], "missing_bone":["MISSING_BONE"],"weights":["WEIGHT_SUM"],"orphan":["ORPHAN_TRACK"],"duration":["KEY_TIME"],"bind":["REST_BIND_MISMATCH"],"unsupported":["UNSUPPORTED_TRACK"],"space":["UNSUPPORTED_TRANSFORM_SPACE"]}
	var failures := 0
	for kind in expected:
		var f := make_fixture(kind)
		## Deliberately never add the asset to a SceneTree or run AnimationPlayer.
		var result := inspect(f.get_node("Skeleton"),f.get_node("Mesh"),f.get_node("Player"))
		var replay := inspect(f.get_node("Skeleton"),f.get_node("Mesh"),f.get_node("Player"))
		var actual := []
		for d in result.diagnostics:
			actual.append(d.code)
		var ok: bool = actual == expected[kind] and JSON.stringify(result) == JSON.stringify(replay) and f.get_node("Skeleton").get_bone_count() == 2
		if kind == "good":
			ok = ok and result.samples.size() == 10 and result.samples[2].value == [0.0,0.5,0.0]
			var q: Array = result.samples[7].value
			ok = ok and absf(q[1] - sin(PI/8)) < EPS and absf(q[3]-cos(PI/8)) < EPS
		if not ok:
			failures += 1
		print(JSON.stringify({"fixture":kind,"match":ok,"result":result}))
		f.free()
	print("VALIDATION_FAILURES=",failures)
	quit(failures)
