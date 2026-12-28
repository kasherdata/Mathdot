
extends SceneTree

# Trusted, isolated offline adapter. No PackedScene instantiation, no game scripts.
const MAX_FILE := 16 * 1024 * 1024
const MAX_VERTICES := 100000
const CODE_DEN := 65535
var phase := "manifest"
var qa_world: Node3D
var active_pid := -1

func _initialize() -> void:
	call_deferred("_run")

func _bad() -> Dictionary:
	return {"status": "REFUSED", "phase": phase}

func _number(x: Variant, lim: float) -> bool:
	return (typeof(x) == TYPE_FLOAT or typeof(x) == TYPE_INT) and is_finite(float(x)) and absf(float(x)) <= lim

func _integer(x: Variant, lo: int, hi: int) -> bool:
	return hi >= lo and _number(x, maxf(absf(float(lo)), absf(float(hi)))) and float(x) == floor(float(x)) and int(x) >= lo and int(x) <= hi

func _transform(a: Variant) -> Transform3D:
	# Row-major 3x4 affine matrix, basis columns reconstructed explicitly.
	return Transform3D(Basis(Vector3(a[0], a[4], a[8]), Vector3(a[1], a[5], a[9]), Vector3(a[2], a[6], a[10])), Vector3(a[3], a[7], a[11]))

func _array(t: Transform3D) -> Array:
	return [t.basis.x.x, t.basis.y.x, t.basis.z.x, t.origin.x, t.basis.x.y, t.basis.y.y, t.basis.z.y, t.origin.y, t.basis.x.z, t.basis.y.z, t.basis.z.z, t.origin.z]

func _vec(v: Vector3) -> Array:
	return [v.x, v.y, v.z]

func _resource(path: Variant, klass: String) -> Resource:
	# Only trusted built-in native resource exports, no PackedScene or script dependency.
	# Type/dependency checks are not a sandbox against malicious embedded resources.
	if typeof(path) != TYPE_STRING or not path.begins_with("res://") or ".." in path or not path.ends_with(".res"):
		return null
	if ResourceLoader.get_resource_type(path) != klass or not ResourceLoader.get_dependencies(path).is_empty():
		return null
	var r = ResourceLoader.load(path, klass, ResourceLoader.CACHE_MODE_IGNORE)
	if r == null or r.get_class() != klass or r.get_script() != null:
		return null
	return r

func _mesh_safe(mesh: ArrayMesh, binds: int) -> bool:
	if mesh.get_blend_shape_count() != 0 or mesh.get_surface_count() < 1 or mesh.get_surface_count() > 16:
		return false
	var total := 0
	for s in mesh.get_surface_count():
		var f = mesh.surface_get_format(s)
		if mesh.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES or (f & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS) or (f & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES):
			return false
		# Export duplicate with materials removed; no arbitrary shader/resources.
		if mesh.surface_get_material(s) != null:
			return false
		var a = mesh.surface_get_arrays(s)
		var p = a[Mesh.ARRAY_VERTEX]
		var b = a[Mesh.ARRAY_BONES]
		var w = a[Mesh.ARRAY_WEIGHTS]
		if not p is PackedVector3Array or not b is PackedInt32Array or not w is PackedFloat32Array or p.size() == 0 or b.size() != 4 * p.size() or w.size() != b.size():
			return false
		total += p.size()
		if total > MAX_VERTICES:
			return false
		for v in p:
			if not v.is_finite():
				return false
		for i in b.size():
			# Native bake dereferences before its error check: validate even zero weights.
			if b[i] < 0 or b[i] >= binds or not _number(w[i], 1.0) or w[i] < 0:
				return false
		var n = a[Mesh.ARRAY_NORMAL]
		if n != null:
			if not n is PackedVector3Array or (not n.is_empty() and n.size() != p.size()):
				return false
			for q in n:
				if not q.is_finite():
					return false
		var t = a[Mesh.ARRAY_TANGENT]
		if t != null:
			if not t is PackedFloat32Array or (not t.is_empty() and t.size() != 4 * p.size()):
				return false
			for i in t.size():
				if not is_finite(t[i]) or (i % 4 == 3 and absf(t[i]) != 1.0):
					return false
		var idx = a[Mesh.ARRAY_INDEX]
		if idx == null or (idx is PackedInt32Array and idx.is_empty()):
			if p.size() % 3 != 0:
				return false
		else:
			if not idx is PackedInt32Array or idx.size() % 3 != 0:
				return false
			for i in idx:
				if i < 0 or i >= p.size():
					return false
	return true

func _proper_rotation(b: Basis) -> bool:
	# Basis.is_rotation() is C++ only; use the exposed finite/dot/determinant APIs.
	const EPS := 1e-5
	return b.is_finite() and absf(b.x.length_squared() - 1.0) <= EPS and absf(b.y.length_squared() - 1.0) <= EPS and absf(b.z.length_squared() - 1.0) <= EPS and absf(b.x.dot(b.y)) <= EPS and absf(b.x.dot(b.z)) <= EPS and absf(b.y.dot(b.z)) <= EPS and absf(b.determinant() - 1.0) <= EPS

func _near(a: Transform3D, b: Transform3D) -> bool:
	var x = _array(a)
	var y = _array(b)
	for k in 12:
		if not _number(x[k], 1e4) or not _number(y[k], 1e4) or absf(x[k] - y[k]) > 1e-5 * maxf(1.0, absf(y[k])):
			return false
	return true

func _rs_slots(skel: Skeleton3D, inst: MeshInstance3D, skin: Skin, mapping: Array) -> Array:
	var ref = inst.get_skin_reference()
	if ref == null:
		return []
	var rid = ref.get_skeleton()
	if not rid.is_valid():
		return []
	for attempt in 6:
		await process_frame
		RenderingServer.force_sync()
		if RenderingServer.skeleton_get_bone_count(rid) != mapping.size():
			continue
		var slots: Array = []
		for i in mapping.size():
			var t = RenderingServer.skeleton_bone_get_transform(rid, i)
			var expected = skel.get_bone_global_pose(mapping[i]) * skin.get_bind_pose(i)
			if not _near(t, expected):
				break
			slots.append(t)
		if slots.size() == mapping.size():
			return slots
	return []

func _clip(native: Animation, skeleton: Skeleton3D, source_path: String) -> Animation:
	if native == null or not _number(native.length, 3600.0) or native.length <= 0 or native.get_track_count() < 1 or native.get_track_count() > skeleton.get_bone_count() * 3:
		return null
	for i in native.get_track_count():
		if native.track_is_compressed(i):
			return null # refuse before key enumeration or copying compressed data
	var copy = native.duplicate(true) as Animation
	for i in copy.get_track_count():
		var typ = copy.track_get_type(i)
		if typ != Animation.TYPE_POSITION_3D and typ != Animation.TYPE_ROTATION_3D and typ != Animation.TYPE_SCALE_3D:
			return null
		if copy.track_get_key_count(i) < 1 or copy.track_get_key_count(i) > 4096:
			return null
		for k in copy.track_get_key_count(i):
			var time = copy.track_get_key_time(i, k)
			var value = copy.track_get_key_value(i, k)
			if not _number(time, native.length) or time < 0:
				return null
			if typ == Animation.TYPE_ROTATION_3D:
				if not value is Quaternion or not value.is_finite() or not value.is_normalized():
					return null
			elif not value is Vector3 or not value.is_finite() or not _number(value.x, 1e4) or not _number(value.y, 1e4) or not _number(value.z, 1e4):
				return null
		var p = copy.track_get_path(i)
		if p.is_absolute() or p.get_subname_count() != 1 or String(p.get_concatenated_names()) != source_path:
			return null
		var bone = String(p.get_subname(0))
		if skeleton.find_bone(bone) < 0:
			return null
		copy.track_set_path(i, NodePath("Rig:" + bone))
	return copy

func _run() -> void:
	var result = await _work()
	if not result is Dictionary:
		result = _bad()
	if active_pid > 0 and OS.is_process_running(active_pid):
		OS.kill(active_pid)
	active_pid = -1
	if is_instance_valid(qa_world):
		qa_world.free()
		qa_world = null
	RenderingServer.force_sync()
	await process_frame
	print(JSON.stringify(result))
	quit(0 if result.get("status") == "OK" else 2)

func _work() -> Dictionary:
	# Must run in the provided separate clean project; never launch the game's project.
	for p in ProjectSettings.get_property_list():
		if String(p.name).begins_with("autoload/"):
			return _bad()
	var args = OS.get_cmdline_user_args()
	if args.size() != 1 or not args[0].begins_with("res://") or ".." in args[0] or not args[0].ends_with(".json"):
		return _bad() # isolated local manifest only; fixed Node entrypoint
	var f = FileAccess.open(args[0], FileAccess.READ)
	if f == null or f.get_length() < 2 or f.get_length() > MAX_FILE:
		return _bad()
	var m = JSON.parse_string(f.get_as_text())
	f.close()
	if not m is Dictionary or m.get("schema") != 1 or m.get("trusted_builtin_exports") != true or m.get("source_mesh_skeleton_identity") != true or m.get("source_linear_skinning") != true or m.get("source_no_morph_or_modifiers") != true or not m.get("bones") is Array or not m.get("clips") is Array:
		return _bad()
	if not _integer(m.get("surface"), 0, 15) or not _integer(m.get("max_vertices"), 1, 256) or not _integer(m.get("budget"), 2, 128):
		return _bad()
	if not _number(m.get("reference_abs_tolerance"), 0.001) or m.reference_abs_tolerance < 0 or not _number(m.get("reference_rel_tolerance"), 0.001) or m.reference_rel_tolerance < 0:
		return _bad()
	if m.bones.size() < 4 or m.bones.size() > 256 or m.clips.size() < 2 or m.clips.size() > 16 or typeof(m.get("source_skeleton_path")) != TYPE_STRING:
		return _bad()

	phase = "resources"
	var mesh = _resource(m.get("mesh"), "ArrayMesh") as ArrayMesh
	var skin = _resource(m.get("skin"), "Skin") as Skin
	if mesh == null or skin == null or skin.get_bind_count() < 4 or skin.get_bind_count() > 256 or not _mesh_safe(mesh, skin.get_bind_count()) or int(m.surface) >= mesh.get_surface_count():
		return _bad()

	phase = "skeleton"
	var world = Node3D.new()
	qa_world = world
	root.add_child(world)
	var skel = Skeleton3D.new()
	skel.name = "Rig"
	world.add_child(skel)
	for i in m.bones.size():
		var b = m.bones[i]
		if not b is Dictionary or typeof(b.get("name")) != TYPE_STRING or b.name.is_empty() or ":" in b.name or "/" in b.name or skel.find_bone(b.name) >= 0 or not _integer(b.get("parent"), -1, i - 1) or not b.get("rest") is Array or b.rest.size() != 12:
			return _bad()
		for x in b.rest:
			if not _number(x, 1e4):
				return _bad()
		var t = _transform(b.rest)
		if not _proper_rotation(t.basis):
			return _bad() # narrow rigid-rest control; do not decompose scaled/sheared rests
		skel.add_bone(b.name)
		if int(b.parent) >= 0:
			skel.set_bone_parent(i, int(b.parent))
		skel.set_bone_rest(i, t)
	skel.reset_bone_poses(true)
	var mapping: Array = []
	for i in skin.get_bind_count():
		var name = skin.get_bind_name(i)
		var bone = skel.find_bone(name) if name != &"" else skin.get_bind_bone(i)
		if bone < 0 or bone >= skel.get_bone_count() or not skin.get_bind_pose(i).is_finite():
			return _bad()
		mapping.append(bone)
	var inst = MeshInstance3D.new()
	inst.name = "Surface"
	inst.mesh = mesh
	inst.skin = skin
	inst.skeleton = NodePath("../Rig")
	world.add_child(inst)

	phase = "samples"
	var surface = int(m.surface)
	var a = mesh.surface_get_arrays(surface)
	var rest: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var bones: PackedInt32Array = a[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
	var start = m.get("vertex_start", 0)
	var count = m.get("vertex_count", rest.size())
	if not _integer(start, 0, rest.size() - 1) or not _integer(count, 1, rest.size() - int(start)):
		return _bad()
	var eligible: Array = []
	var invalid_sum := 0
	for i in range(int(start), int(start) + int(count)):
		var by_bind: Dictionary = {}
		var mass := 0
		for j in 4:
			var w = weights[4 * i + j]
			var code = roundi(w * CODE_DEN)
			if code < 0 or code > CODE_DEN or absf(w - float(code) / CODE_DEN) > 5e-8:
				return _bad()
			mass += code
			if code > 0:
				var b = bones[4 * i + j]
				by_bind[b] = by_bind.get(b, 0) + code
		if mass != CODE_DEN:
			invalid_sum += 1
			continue # native bake includes rest residual; not a normalized simplex.
		var joints = by_bind.keys()
		joints.sort()
		for b in skin.get_bind_count():
			if joints.size() == 4:
				break
			if b not in joints:
				joints.append(b)
		var reference: Array = []
		for b in joints:
			reference.append(float(by_bind.get(b, 0)) / CODE_DEN)
		eligible.append({"index": i, "rest": _vec(rest[i]), "joints": joints, "reference_weights": reference, "observed": []})
	if eligible.is_empty():
		return {"status": "REFUSED", "phase": phase, "invalid_weight_sum": invalid_sum}
	var selected: Array = []
	var slots_used: Array = []
	var n = mini(int(m.max_vertices), eligible.size())
	for k in n:
		var v = eligible[int(floor(float(k) * eligible.size() / n))]
		selected.append(v)
		for b in v.joints:
			if b not in slots_used:
				slots_used.append(b)
	slots_used.sort()
	if slots_used.size() > 32:
		return {"status": "REFUSED", "phase": "candidate_union", "sampled_vertices": n, "bind_slots": slots_used.size()}
	for v in selected:
		v.joints = v.joints.map(func(b): return slots_used.find(b))
		for x in v.rest:
			if not _number(x, 1e4):
				return _bad()

	phase = "clips"
	var player = AnimationPlayer.new()
	player.root_node = NodePath("..")
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	world.add_child(player)
	var lib = AnimationLibrary.new()
	var clip_names: Array = []
	var clip_paths: Array = []
	var clip_hashes: Array = []
	var train_count := 0
	var hold_count := 0
	for c in m.clips:
		if not c is Dictionary or c.get("split") not in ["train", "heldout"] or not _integer(c.get("samples"), 2, 16) or typeof(c.get("resource")) != TYPE_STRING or c.resource in clip_paths:
			return _bad()
		clip_paths.append(c.resource)
		var resource = _resource(c.resource, "Animation") as Animation
		if resource == null:
			return _bad()
		var fingerprint = FileAccess.get_sha256(c.resource)
		if fingerprint.is_empty() or fingerprint in clip_hashes:
			return _bad()
		clip_hashes.append(fingerprint)
		var clip = _clip(resource, skel, m.source_skeleton_path)
		if clip == null:
			return _bad()
		var clip_name = "clip_%d" % clip_names.size()
		clip_names.append(clip_name)
		if lib.add_animation(clip_name, clip) != OK:
			return _bad()
		if c.split == "train":
			train_count += int(c.samples)
		else:
			hold_count += int(c.samples)
	if train_count < int(m.budget) or hold_count < 2 or train_count + hold_count > 128:
		return _bad()
	player.add_animation_library(&"", lib)

	phase = "native_bake"
	var poses: Array = []
	var max_error := 0.0
	var sum_sq := 0.0
	var errors := 0
	var extent_min = rest[selected[0].index]
	var extent_max = extent_min
	for v in selected:
		extent_min = extent_min.min(rest[v.index])
		extent_max = extent_max.max(rest[v.index])
	var extent = extent_min.distance_to(extent_max)
	for ci in m.clips.size():
		var c = m.clips[ci]
		var clip = lib.get_animation(clip_names[ci])
		for frame in int(c.samples):
			player.stop(true)
			skel.reset_bone_poses(true)
			player.play(clip_names[ci], 0.0)
			# Midpoint samples avoid duplicated loop endpoints.
			player.seek(clip.length * (float(frame) + 0.5) / int(c.samples), true, true)
			player.advance(0.0)
			var slots = await _rs_slots(skel, inst, skin, mapping)
			if slots.size() != skin.get_bind_count():
				return _bad()
			var baked = inst.bake_mesh_from_current_skeleton_pose()
			if baked == null or baked.get_surface_count() != mesh.get_surface_count():
				return _bad()
			var ba = baked.surface_get_arrays(surface)
			var bp: PackedVector3Array = ba[Mesh.ARRAY_VERTEX]
			if bp.size() != rest.size() or ba[Mesh.ARRAY_INDEX] != a[Mesh.ARRAY_INDEX]:
				return _bad()
			var matrices: Array = []
			for j in slots_used:
				matrices.append(_array(slots[j]))
			poses.append({"split": c.split, "skin": matrices})
			for v in selected:
				var original = rest[v.index]
				var actual = bp[v.index]
				if not actual.is_finite():
					return _bad()
				var predicted := Vector3.ZERO
				var scale = maxf(original.length(), actual.length())
				for j in 4:
					var transformed: Vector3 = slots[slots_used[v.joints[j]]] * original
					predicted += transformed * v.reference_weights[j]
					scale = maxf(scale, transformed.length())
				var err = predicted.distance_to(actual)
				if not is_finite(err) or err > float(m.reference_abs_tolerance) + float(m.reference_rel_tolerance) * scale:
					return {"status": "REFUSED", "phase": "native_reference_mismatch", "max_error_so_far": maxf(err, max_error), "checked_samples": errors}
				max_error = maxf(max_error, err)
				sum_sq += err * err
				errors += 1
				v.observed.append(_vec(actual))
	for v in selected:
		v.erase("index")
	var payload = {"schema": 1, "observation_source": "independent_native", "weights_source": "independent_reference", "poses": poses, "vertices": selected}

	phase = "fit"
	var encoded = JSON.stringify({"budget": int(m.budget), "data": payload})
	if encoded.to_utf8_buffer().size() > MAX_FILE:
		return _bad()
	var runner = ProjectSettings.globalize_path("res://pipe_runner.cjs")
	if not FileAccess.file_exists(runner):
		return _bad()
	var pipe = OS.execute_with_pipe("node", PackedStringArray([runner]), true)
	if pipe.is_empty():
		return _bad()
	active_pid = int(pipe.get("pid", -1))
	var io = pipe.get("stdio")
	if io == null or active_pid <= 0 or not io.store_line(encoded):
		return _bad()
	# Fixed Node runner has a 60-second watchdog, including worker computation.
	var reply = io.get_line()
	var fit = JSON.parse_string(reply)
	for attempt in 40:
		if not OS.is_process_running(active_pid):
			break
		await create_timer(0.05).timeout
	if OS.is_process_running(active_pid) or OS.get_process_exit_code(active_pid) != 0 or not fit is Dictionary or fit.get("status") != "OK":
		return _bad()
	active_pid = -1
	return {"status": "OK", "eligible_vertices": eligible.size(), "sampled_vertices": n, "invalid_weight_sum": invalid_sum, "reference_samples": errors, "reference_native_rms": sqrt(sum_sq / errors), "reference_native_max": max_error, "reference_sample_extent_relative_max": max_error / extent if extent > 1e-8 else null, "fit": fit.metrics}
