
extends SceneTree
# Original synthetic fixture generator; writes only a new isolated res://qa_fixture.
func _initialize() -> void:
	call_deferred("_run")

func _save(r: Resource, name: String) -> bool:
	return ResourceSaver.save(r, "res://qa_fixture/" + name) == OK

func _mesh(eight: bool, bad_sum: bool) -> ArrayMesh:
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-.05,.03,0), Vector3(.05,.03,0), Vector3(0,.2,.02), Vector3(-.05,.22,0), Vector3(.05,.22,0), Vector3(0,.4,.02)])
	var bones = PackedInt32Array()
	var weights = PackedFloat32Array()
	for v in 6:
		var codes = [20000, 15000, 10000, 20535 if not bad_sum else 20534]
		if v % 2:
			codes = [10000, 22000, 15535, 18000 if not bad_sum else 17999]
		for j in 4:
			bones.append(j)
			# Intentionally lie inside the target UINT16 bin; native packing truncates.
			weights.append((float(codes[j]) + 0.25) / 65535.0)
		if eight:
			for j in 4:
				bones.append(j)
				weights.append(0.0)
	a[Mesh.ARRAY_BONES] = bones
	a[Mesh.ARRAY_WEIGHTS] = weights
	var mesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if eight else 0)
	return mesh

func _run() -> void:
	# Run only in a clean QA project with no existing fixture directory.
	var directory = ProjectSettings.globalize_path("res://qa_fixture")
	if DirAccess.dir_exists_absolute(directory) or DirAccess.make_dir_absolute(directory) != OK:
		print('{"status":"REFUSED"}')
		quit(2)
		return
	var ok = _save(_mesh(false, false), "mesh.res") and _save(_mesh(true, false), "eight.res") and _save(_mesh(false, true), "nonunit.res")
	var skin = Skin.new()
	skin.set_bind_count(4)
	var permutation = [2, 0, 3, 1]
	for i in 4:
		var b = permutation[i]
		if i % 2 == 0:
			skin.set_bind_name(i, "b%d" % b)
		else:
			skin.set_bind_bone(i, b)
		skin.set_bind_pose(i, Transform3D(Basis.IDENTITY, Vector3(0, -.15 * b, 0)))
	ok = ok and _save(skin, "skin.res")
	var clips: Array = []
	for ci in 3:
		var anim = Animation.new()
		anim.length = 1.0
		for b in 4:
			var track = anim.add_track(Animation.TYPE_ROTATION_3D)
			anim.track_set_path(track, NodePath("OriginalRig:b%d" % b))
			var axis = [Vector3.RIGHT, Vector3.UP, Vector3.FORWARD][(b + ci) % 3]
			for k in 4:
				var angle = 0.0 if k == 0 else .2 * (b + 1) * sin((ci + 1) * (k + 1) * .7)
				anim.track_insert_key(track, float(k) / 3.0, Quaternion(axis, angle))
		var filename = "clip_%d.res" % ci
		ok = ok and _save(anim, filename)
		clips.append({"resource": "res://qa_fixture/" + filename, "split": "heldout" if ci == 2 else "train", "samples": 4})
	var bones: Array = []
	for b in 4:
		bones.append({"name": "b%d" % b, "parent": b - 1, "rest": [1,0,0,0,0,1,0,.15 if b else 0.0,0,0,1,0]})
	var manifest = {"schema":1,"trusted_builtin_exports":true,"source_mesh_skeleton_identity":true,"source_linear_skinning":true,"source_no_morph_or_modifiers":true,"source_skeleton_path":"OriginalRig","mesh":"res://qa_fixture/mesh.res","skin":"res://qa_fixture/skin.res","bones":bones,"clips":clips,"surface":0,"max_vertices":6,"budget":4,"reference_abs_tolerance":1e-6,"reference_rel_tolerance":1e-5}

	var variants = {"manifest.json": manifest}
	var eight = manifest.duplicate(true)
	eight.mesh = "res://qa_fixture/eight.res"
	variants["manifest_eight.json"] = eight
	var nonunit = manifest.duplicate(true)
	nonunit.mesh = "res://qa_fixture/nonunit.res"
	variants["manifest_nonunit.json"] = nonunit
	var duplicate = manifest.duplicate(true)
	duplicate.clips[2].resource = duplicate.clips[0].resource
	variants["manifest_duplicate.json"] = duplicate
	for name in variants:
		var f = FileAccess.open("res://qa_fixture/" + name, FileAccess.WRITE)
		if f == null:
			ok = false
		else:
			f.store_string(JSON.stringify(variants[name]))
			f.close()
	print(JSON.stringify({"status":"OK" if ok else "REFUSED"}))
	quit(0 if ok else 2)
