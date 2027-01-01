extends Node3D

const SETTING := "rendering/mathdot/rd_static_bone_bounds"
const BONE_COUNT := 64
var rigs: Array[Skeleton3D] = []
var instances: Array[MeshInstance3D] = []
var skeleton_rids: Array[RID] = []
var meshes: Array[ArrayMesh] = []
var instance_ids: Dictionary = {}
var errors: Array[String] = []
var scenario: RID
var broad := AABB(Vector3(-10, -10, -10), Vector3(160, 160, 20))
var material := StandardMaterial3D.new()
var total_bones := 0
var surfaces_created := 0
var surface_rebuilds := 0
var actual_surface_records := 0

func check(value: bool, why: String) -> void:
	if not value:
		errors.append(why)

func make_surface(mesh: ArrayMesh, phase: int = 0) -> void:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	var dz := float(phase % 2) * 0.03125
	for j in range(BONE_COUNT):
		var x := float(j % 8) * 0.45 + 0.125
		var y := float(floori(float(j) / 8.0)) * 0.45 + 0.125
		for v in [Vector3(x, y, dz + 0.125), Vector3(x + 0.32, y, dz + 0.125), Vector3(x + 0.15, y + 0.32, dz + 0.25)]:
			vertices.append(v)
			normals.append(Vector3(0, 0, 1))
			bones.append_array(PackedInt32Array([j, 0, 0, 0]))
			weights.append_array(PackedFloat32Array([1.0, 0.0, 0.0, 0.0]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(mesh.get_surface_count() - 1, material)
	surfaces_created += 1

func add_pair(idx: int, mesh: ArrayMesh) -> void:
	var group := Node3D.new()
	add_child(group)
	group.position = Vector3(float(idx % 12) * 7.0, float(floori(float(idx) / 12.0)) * 7.0, 0)
	var rig := Skeleton3D.new()
	rig.name = "Rig"
	for j in range(BONE_COUNT):
		rig.add_bone("Bone%d" % j)
		rig.set_bone_rest(j, Transform3D.IDENTITY)
	group.add_child(rig)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.skin = rig.create_skin_from_rest_transforms()
	mi.skeleton = NodePath("../Rig")
	group.add_child(mi)
	rigs.append(rig)
	instances.append(mi)
	instance_ids[mi.get_instance_id()] = idx

func cull(query: AABB) -> PackedInt64Array:
	return RenderingServer.instances_cull_aabb(query, scenario)

func signature(ids: PackedInt64Array) -> Array[int]:
	var found: Array[int] = []
	for id in ids:
		if instance_ids.has(id):
			found.append(int(instance_ids[id]))
	found.sort()
	return found

func monitor() -> Dictionary:
	return {
		"allocator_bytes": Performance.get_monitor(Performance.MEMORY_STATIC),
		"allocator_max_bytes": Performance.get_monitor(Performance.MEMORY_STATIC_MAX),
		"objects": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
		"primitives": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
		"draw_calls": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		"video_bytes": Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED),
		"texture_bytes": Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED),
		"buffer_bytes": Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED),
		"process_ms": Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
	}

func row(frame: int, idx: int, bone: int) -> Transform3D:
	# Tiny deterministic motion, no accumulated state or imported assets.
	var x := float(((frame * 7 + idx * 3 + bone * 5) % 17) - 8) * 0.015625
	var z := float(((frame * 3 + idx + bone) % 9) - 4) * 0.015625
	return Transform3D(Basis.IDENTITY, Vector3(x, 0.0, z))

func _ready() -> void:
	# Fixed local benchmark parameters only; no arbitrary assets or methods.
	var args := OS.get_cmdline_user_args()
	if args.size() != 3:
		push_error("workload, warmup, samples required")
		get_tree().quit(2)
		return
	var workload := args[0]
	var warmup := int(args[1])
	var count := int(args[2])
	if workload not in ["shared_sparse", "unique_sparse", "shared_dense", "steady_no_revision", "unique_rebuild"] or warmup < 4 or warmup > 120 or count < 8 or count > 300:
		push_error("invalid benchmark parameters")
		get_tree().quit(2)
		return
	var n := 96
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.albedo_color = Color(0.85, 0.6, 0.25)
	var camera := Camera3D.new()
	add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 75.0
	camera.position = Vector3(42, 26, 80)
	camera.look_at(Vector3(42, 26, 0))
	camera.current = true
	scenario = get_world_3d().scenario
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var before := monitor()
	var construction_start := Time.get_ticks_usec()
	var unique := workload.begins_with("unique")
	var shared := ArrayMesh.new()
	if not unique:
		make_surface(shared)
		meshes.append(shared)
	for i in range(n):
		var mesh := shared
		if unique:
			mesh = ArrayMesh.new()
			make_surface(mesh)
			meshes.append(mesh)
		add_pair(i, mesh)
	var construction_us := Time.get_ticks_usec() - construction_start
	await get_tree().process_frame
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	for mi in instances:
		var skin_ref := mi.get_skin_reference()
		check(skin_ref != null, "actual native skin reference exists")
		if skin_ref == null:
			get_tree().quit(2)
			return
		var rid: RID = skin_ref.get_skeleton()
		check(rid.is_valid(), "actual native skeleton RID exists")
		skeleton_rids.append(rid)
		total_bones += BONE_COUNT
	# Read native metadata samples outside construction timing and frame measurements.
	# Avoid introducing buffer readback into each rebuild timing.
	for mesh in [meshes[0], meshes[meshes.size()-1]]:
		var data := RenderingServer.mesh_get_surface(mesh.get_rid(), 0)
		var native_bounds = data.get("bone_aabbs", [])
		check(native_bounds.size() == BONE_COUNT, "sample of actual native surface metadata has 64 records")
	actual_surface_records = meshes.size() * BONE_COUNT
	var start_memory := monitor()
	var initial := signature(cull(broad))
	check(initial.size() == n, "all own instances broad-phase control")
	var frames: Array = []
	var probe_signatures: Array = []
	var expected_transforms: Array[Transform3D] = []
	expected_transforms.resize(n)
	var last_ticks := Time.get_ticks_usec()
	var total_writes := 0
	for frame in range(warmup + count):
		await get_tree().process_frame
		var frame_start := Time.get_ticks_usec()
		var rebuild_us := 0
		if workload == "unique_rebuild" and frame % 12 == 0:
			var rb := Time.get_ticks_usec()
			var index := floori(float(frame) / 12.0) % n
			var m := meshes[index]
			m.clear_surfaces()
			make_surface(m, floori(float(frame) / 12.0))
			surface_rebuilds += 1
			rebuild_us = Time.get_ticks_usec() - rb
		var t := Time.get_ticks_usec()
		var writes := 0
		if workload != "steady_no_revision":
			for i in range(n):
				if workload == "shared_dense":
					for j in range(BONE_COUNT):
						RenderingServer.skeleton_bone_set_transform(skeleton_rids[i], j, row(frame, i, j))
						writes += 1
				else:
					# One native row per actual skin RID, not a script skeleton proxy.
					RenderingServer.skeleton_bone_set_transform(skeleton_rids[i], 0, row(frame, i, 0))
					writes += 1
				expected_transforms[i] = row(frame, i, 0)
		var writes_us := Time.get_ticks_usec() - t
		total_writes += writes
		# No await among these queries: first can upload dirty skeletons and
		# queue dependent instances; second can consume newly dirty bounds.
		t = Time.get_ticks_usec()
		var _first := cull(broad)
		var flush1_us := Time.get_ticks_usec() - t
		t = Time.get_ticks_usec()
		var second := cull(broad)
		var flush2_us := Time.get_ticks_usec() - t
		t = Time.get_ticks_usec()
		var third := cull(broad)
		var clean_us := Time.get_ticks_usec() - t
		check(signature(second) == initial and signature(third) == initial, "broad membership/parity on native queries")
		if frame % 15 == 0:
			var partial: Array = []
			# Small fixed spatial probes, all outside timed cull region.
			for q in [AABB(Vector3(0, 0, -1), Vector3(4, 4, 2)), AABB(Vector3(21, 14, -1), Vector3(4, 4, 2)), AABB(Vector3(77, 49, -1), Vector3(4, 4, 2)), AABB(Vector3(-100, -100, -10), Vector3(1, 1, 1))]:
				partial.append(signature(cull(q)))
			check(partial[3].is_empty(), "distant cull negative control")
			probe_signatures.append({"frame":frame, "members":partial})
		var wait_start := Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		var end := Time.get_ticks_usec()
		# Make sure actual rendered skeleton rows retain our native test writes.
		if workload != "steady_no_revision" and frame % 15 == 0:
			for i in [0, 48, n-1]:
				var got := RenderingServer.skeleton_bone_get_transform(skeleton_rids[int(i)], 0)
				check(got == expected_transforms[int(i)], "native skeleton retained own row through render")
		if frame >= warmup:
			var m := monitor()
			frames.append({"frame":frame, "writes":writes, "writes_us":writes_us, "flush1_us":flush1_us, "flush2_us":flush2_us, "clean_us":clean_us, "rebuild_us":rebuild_us, "render_wait_us":end-wait_start, "process_to_draw_us":end-frame_start, "draw_interval_us":end-last_ticks, "monitor":m})
		last_ticks = end
	var final_memory := monitor()
	check(frames.size() == count, "measured frame count")
	check(frames.any(func(f): return f.monitor.primitives > 0 and f.monitor.draw_calls > 0), "actual visible native rendering, not dummy/headless")
	print("MATHDOT_STATIC_BOUNDS_PERF=" + JSON.stringify({"workload":workload,"flag":bool(ProjectSettings.get_setting(SETTING,false)),"errors":errors,"instances":n,"bones_per_instance":BONE_COUNT,"authored_surface_records":actual_surface_records,"cache_payload_upper_bytes_float32":actual_surface_records*24,"total_bones":total_bones,"total_writes":total_writes,"surfaces_created":surfaces_created,"surface_rebuilds":surface_rebuilds,"construction_us":construction_us,"before":before,"start_memory":start_memory,"final_memory":final_memory,"broad_signature":initial,"probe_signatures":probe_signatures,"frames":frames}))
	get_tree().quit(0 if errors.is_empty() else 2)
