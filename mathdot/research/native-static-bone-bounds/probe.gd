extends Node3D

const SETTING := "rendering/mathdot/rd_static_bone_bounds"
var results: Array = []
var failures: Array[String] = []
var a: MeshInstance3D
var b: MeshInstance3D
var c: MeshInstance3D
var sa: Skeleton3D
var sb: Skeleton3D
var sc: Skeleton3D
var shared := ArrayMesh.new()

func require(cond: bool, why: String) -> void:
	if not cond:
		failures.append(why)

func surface(mesh: ArrayMesh, offset: float, count: int) -> void:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	for j in range(count):
		# Bone 3 deliberately unused, but 10+ others actively weighted in eligible case.
		var bone := j + (1 if j >= 3 else 0)
		var x := offset + float(j) * 0.25
		for v in [Vector3(x, 0.25, 0.25), Vector3(x + 0.15, 0.8, 0.25), Vector3(x + 0.10, 0.25, 0.9)]:
			vertices.append(v)
			normals.append(Vector3(0, 0, 1))
			bones.append_array(PackedInt32Array([bone, 0, 0, 0]))
			weights.append_array(PackedFloat32Array([1.0, 0.0, 0.0, 0.0]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)

func pair(label: String, x: float, mesh: ArrayMesh) -> Array:
	var group := Node3D.new()
	group.name = label
	add_child(group)
	group.position.x = x
	var rig := Skeleton3D.new()
	rig.name = "Rig"
	for j in range(16):
		rig.add_bone("Bone%d" % j)
		rig.set_bone_rest(j, Transform3D.IDENTITY)
	group.add_child(rig)
	var mi := MeshInstance3D.new()
	mi.name = "Mesh"
	mi.mesh = mesh
	mi.skin = rig.create_skin_from_rest_transforms()
	mi.skeleton = NodePath("../Rig")
	group.add_child(mi)
	return [mi, rig]

func pose(rig: Skeleton3D, dx: float, twist: float) -> void:
	for j in range(rig.get_bone_count()):
		rig.set_bone_pose_position(j, Vector3(dx, 0, 0))
		rig.set_bone_pose_rotation(j, Quaternion(Vector3(0, 0, 1), twist * float(j) / 16.0))

func sample(label: String) -> Array:
	# Editor debug cull forces update of queued rendering resources (not physics).
	await get_tree().process_frame
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var scenario := get_world_3d().scenario
	var bits: Array = []
	for i in range(-8, 81):
		var q := AABB(Vector3(float(i) - 0.25, -10.0, -10.0), Vector3(0.5, 20.0, 20.0))
		var ids := RenderingServer.instances_cull_aabb(q, scenario)
		bits.append([ids.has(a.get_instance_id()), ids.has(b.get_instance_id()), ids.has(c.get_instance_id())])
	results.append({"stage": label, "bits": bits})
	return bits

func probe(bits: Array, world_x: int, index: int) -> bool:
	return bool(bits[world_x + 8][index])

func _ready() -> void:
	var camera := Camera3D.new()
	add_child(camera)
	camera.position = Vector3(25, 10, 60)
	camera.look_at(Vector3(25, 0, 0))
	camera.current = true
	var light := DirectionalLight3D.new()
	add_child(light)
	light.rotation_degrees = Vector3(-45, -30, 0)
	surface(shared, 0.0, 12)
	surface(shared, 0.8, 11)
	var p := pair("A", 0, shared)
	a = p[0]
	sa = p[1]
	p = pair("B", 40, shared)
	b = p[0]
	sb = p[1]
	var small := ArrayMesh.new()
	surface(small, 0.0, 4)
	p = pair("C_fallback", 65, small)
	c = p[0]
	sc = p[1]
	var first := await sample("initial")
	require(probe(first, 1, 0) and probe(first, 41, 1) and probe(first, 65, 2), "initial actual skinned instance membership")
	require(not probe(first, 79, 0) and not probe(first, -7, 1), "distant negative")
	var repeat_bits := await sample("same_version")
	require(first == repeat_bits, "unchanged revision repeat")
	pose(sa, 12.0, 0.07)
	pose(sb, -10.0, -0.08)
	pose(sc, -3.0, 0.0)
	var moved := await sample("two_skeletons")
	require(probe(moved, 13, 0) and probe(moved, 31, 1) and probe(moved, 62, 2), "animated same mesh distinct skeleton RIDs")
	sa.set_bone_pose_position(11, Vector3(20.0, 0, 0))
	var sparse := await sample("one_bone")
	require(probe(sparse, 22, 0), "single changed bone reaches new range")
	# Existing custom bounds path must bypass skinned cache (no new public method).
	shared.custom_aabb = AABB(Vector3(-1, -1, -1), Vector3(4, 4, 4))
	var custom := await sample("custom")
	require(probe(custom, 1, 0), "custom AABB overrides bone bounds")
	shared.custom_aabb = AABB()
	# Replace native surfaces on the same ArrayMesh, then change actual pose again.
	shared.clear_surfaces()
	surface(shared, 3.0, 12)
	pose(sa, 5.0, 0.0)
	pose(sb, 2.0, 0.0)
	var replaced := await sample("surface_replacement")
	require(probe(replaced, 9, 0) and probe(replaced, 46, 1), "replacement metadata + current pose")
	# Bypass original skeleton by removing skin/skeleton, then use new instance with fresh rig
	# on same mesh (exercise RID lifecycle and original unskinned path).
	a.skeleton = NodePath()
	a.skin = null
	var no_skin := await sample("detach_shared")
	require(a.skeleton.is_empty() and a.skin == null and a.get_skin_reference() == null, "actual MeshInstance3D skin reference and skeleton path detached")
	# The renderer's existing shared mesh->aabb is also its last skinned bound.
	# With no skeleton, MeshStorage::mesh_get_aabb returns that cached value,
	# not necessarily the authored static bound. Keep this exact parity trace.
	var detached_hit := false
	for row in no_skin:
		detached_hit = detached_hit or bool(row[0])
	require(detached_hit and not probe(no_skin, -7, 0) and not probe(no_skin, 79, 0), "detached shared instance remains discoverable in bounded region")
	# A fresh independent, never-skinned mesh has a known static AABB. Keep
	# the actual detached instance, replace its resource, then change old rig.
	var unskinned := ArrayMesh.new()
	surface(unskinned, 3.0, 12)
	a.mesh = unskinned
	var independent := await sample("detach_independent")
	require(probe(independent, 4, 0), "detached instance fresh independent static bound")
	pose(sa, 45.0, 0.1)
	var after_old_rig := await sample("detach_old_rig_moved")
	require(independent == after_old_rig, "detached instance no longer follows former rig")
	require(a.skeleton.is_empty() and a.get_skin_reference() == null, "detachment remains after former rig motion")
	a.get_parent().queue_free()
	await get_tree().process_frame
	p = pair("A2", 0, shared)
	a = p[0]
	sa = p[1]
	pose(sa, 2.0, 0.0)
	var fresh := await sample("fresh_skeleton")
	require(probe(fresh, 6, 0), "new skeleton instance")
	print("MATHDOT_STATIC_BONE_BOUNDS_FIXTURE=" + JSON.stringify({"enabled":bool(ProjectSettings.get_setting(SETTING, false)), "failures":failures, "trace":results}))
	get_tree().quit(0 if failures.is_empty() else 2)
