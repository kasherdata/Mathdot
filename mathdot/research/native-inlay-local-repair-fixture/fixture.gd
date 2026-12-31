extends SceneTree

const DATA = "res://generated/"
const NATIVE = "res://native/"
const MODES = ["fine", "raw", "repair", "uniform", "macro"]
const VISUAL_MODES = ["fine", "raw", "repair", "uniform", "normal", "pom65", "pom130"]
var failures: Array[String] = []
var results: Array = []

func check(ok: bool, label: String) -> void:
	if not ok:
		failures.append(label)
		push_error(label)

func _initialize() -> void:
	call_deferred("_start")

func read_source(m: int, mode: String) -> Dictionary:
	var f := FileAccess.open(DATA + "%d-%s.meshbin" % [m, mode], FileAccess.READ)
	if f == null:
		return {}
	var magic := f.get_buffer(4).get_string_from_ascii()
	var version := f.get_32()
	var vc := f.get_32()
	var ic := f.get_32()
	var boundary := f.get_32()
	if magic != "INLY" or version != 1 or vc < 3 or vc > 1000000 or ic < 3 or ic > 3000000 or ic % 3 != 0 or boundary != 100 or f.get_length() != 20 + vc * 48 + ic * 4:
		return {}
	var p := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var tangent := PackedFloat32Array()
	var idx := PackedInt32Array()
	p.resize(vc)
	n.resize(vc)
	uv.resize(vc)
	tangent.resize(vc * 4)
	idx.resize(ic)
	for i in vc:
		p[i] = Vector3(f.get_float(), f.get_float(), f.get_float())
		n[i] = Vector3(f.get_float(), f.get_float(), f.get_float())
		uv[i] = Vector2(f.get_float(), f.get_float())
		for j in 4:
			tangent[4 * i + j] = f.get_float()
	for i in range(0, ic, 3):
		var a := f.get_32()
		var b := f.get_32()
		var c := f.get_32()
		if a >= vc or b >= vc or c >= vc:
			return {}
		# Godot's clockwise front-face winding; native readback audit
		# restores mathematical CCW author chart by swapping these back.
		idx[i] = a
		idx[i + 1] = c
		idx[i + 2] = b
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = p
	a[Mesh.ARRAY_NORMAL] = n
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_TANGENT] = tangent
	a[Mesh.ARRAY_INDEX] = idx
	return {"arrays": a, "vc": vc, "ic": ic, "boundary": boundary}

func write_readback(path: String, p: PackedVector3Array, idx: PackedInt32Array, boundary: int) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	check(f != null, "readback file " + path)
	if f == null:
		return
	f.store_buffer("NATV".to_ascii_buffer())
	f.store_32(1)
	f.store_32(p.size())
	f.store_32(idx.size())
	f.store_32(boundary)
	for v in p:
		f.store_float(v.x)
		f.store_float(v.y)
		f.store_float(v.z)
	for i in idx:
		f.store_32(i)

func mesh_path(m: int, mode: String, compress: bool = false) -> String:
	return NATIVE + "%d-%s%s.res" % [m, mode, "-compressed" if compress else ""]

func create_mesh(m: int, mode: String, compress: bool) -> void:
	var source := read_source(m, mode)
	check(not source.is_empty(), "source " + mode)
	if source.is_empty():
		return
	var arrays: Array = source.arrays
	var mesh := ArrayMesh.new()
	var flags: int = Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if compress else 0
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, flags)
	check(mesh.get_surface_count() == 1, "surface " + mode)
	if mesh.get_surface_count() != 1:
		return
	var first := mesh.surface_get_arrays(0)
	var path := mesh_path(m, mode, compress)
	check(ResourceSaver.save(mesh, path) == OK, "save " + path)
	var loaded := ResourceLoader.load(path, "ArrayMesh", ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
	check(loaded != null and loaded.get_surface_count() == 1, "reload " + path)
	if loaded == null or loaded.get_surface_count() != 1:
		return
	var a := loaded.surface_get_arrays(0)
	var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var nn: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var tex: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var tang: PackedFloat32Array = a[Mesh.ARRAY_TANGENT]
	check(p.size() == source.vc and idx.size() == source.ic, "counts " + path)
	check(nn.size() == source.vc and tex.size() == source.vc and tang.size() == 4 * source.vc, "attributes " + path)
	check(p == first[Mesh.ARRAY_VERTEX] and idx == first[Mesh.ARRAY_INDEX], "native save/reload parity " + path)
	check(idx == arrays[Mesh.ARRAY_INDEX], "native source index parity " + path)
	var source_pos: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var max_pos := 0.0
	var max_uv := 0.0
	var max_normal_deg := 0.0
	var src_norm: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var src_uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	for i in p.size():
		max_pos = maxf(max_pos, p[i].distance_to(source_pos[i]))
		max_uv = maxf(max_uv, tex[i].distance_to(src_uv[i]))
		max_normal_deg = maxf(max_normal_deg, rad_to_deg(acos(clampf(nn[i].normalized().dot(src_norm[i].normalized()), -1.0, 1.0))))
	if not compress:
		check(p == source_pos, "uncompressed exact position " + path)
	write_readback(path + ".readback", p, idx, source.boundary)
	var f := FileAccess.open(path, FileAccess.READ)
	results.append({"motif": m, "mode": mode, "compressed": compress, "path": path,
		"vertices": p.size(), "indices": idx.size(), "triangles": idx.size() / 3,
		"format": str(loaded.surface_get_format(0)), "resource_bytes": f.get_length() if f != null else -1,
		"save_reload_positions_exact": p == first[Mesh.ARRAY_VERTEX], "source_positions_exact": p == source_pos,
		"source_indices_exact": idx == arrays[Mesh.ARRAY_INDEX], "max_position_delta": max_pos,
		"max_uv_delta": max_uv, "max_normal_deg": max_normal_deg})
	print("MESH ", results.back())

func texture(m: int, name: String, normal: bool = false) -> ImageTexture:
	var image := Image.load_from_file(DATA + "%d-%s.png" % [m, name])
	check(image != null and image.get_width() == 1024 and image.get_height() == 1024, "texture " + name)
	if image == null:
		return null
	image.generate_mipmaps(normal)
	return ImageTexture.create_from_image(image)

func make_material(m: int, mode: String) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = texture(m, "albedo")
	mat.metallic = 1.0
	mat.metallic_texture = texture(m, "metallic")
	mat.roughness = 1.0
	mat.roughness_texture = texture(m, "roughness")
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if mode in ["normal", "pom65", "pom130"]:
		mat.normal_enabled = true
		mat.normal_texture = texture(m, "normal", true)
	if mode in ["pom65", "pom130"]:
		mat.heightmap_enabled = true
		mat.heightmap_deep_parallax = true
		mat.heightmap_min_layers = 32
		mat.heightmap_max_layers = 64
		mat.heightmap_scale = 0.65 if mode == "pom65" else 1.30
		mat.heightmap_texture = texture(m, "height")
	return mat

func make_scene(m: int, mode: String) -> Node3D:
	var mesh_mode := "macro" if mode in ["normal", "pom65", "pom130"] else mode
	var mesh := ResourceLoader.load(mesh_path(m, mesh_mode), "ArrayMesh", ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
	check(mesh != null, "scene mesh")
	var scene := Node3D.new()
	scene.name = "InlayFixture"
	var object := MeshInstance3D.new()
	object.name = "Inlay"
	object.mesh = mesh
	object.material_override = make_material(m, mode)
	scene.add_child(object)
	object.owner = scene
	var world := WorldEnvironment.new()
	world.name = "Environment"
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.026, 0.031, 0.041)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.25, 0.30, 0.35)
	e.ambient_light_energy = 0.45
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.30, 0.37, 0.48)
	sky_mat.sky_horizon_color = Color(0.58, 0.51, 0.43)
	sky_mat.ground_bottom_color = Color(0.08, 0.10, 0.14)
	sky_mat.ground_horizon_color = Color(0.32, 0.34, 0.38)
	sky.sky_material = sky_mat
	e.sky = sky
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	world.environment = e
	scene.add_child(world)
	world.owner = scene
	for i in 2:
		var light := DirectionalLight3D.new()
		light.name = "Light%d" % i
		light.light_energy = 2.6 if i == 0 else 1.2
		light.light_color = Color(1.0, 0.88, 0.74) if i == 0 else Color(0.69, 0.83, 1.0)
		light.shadow_enabled = true
		scene.add_child(light)
		light.owner = scene
	var camera := Camera3D.new()
	camera.name = "Camera"
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.near = 0.05
	camera.far = 15.0
	scene.add_child(camera)
	camera.owner = scene
	return scene

func pose(scene: Node3D, frame: int, close: bool = false) -> Dictionary:
	var e: float
	var span: float
	var ph: float
	var pan: float
	var az: float
	if close:
		var states := [[70.0, 2.18, 0.45, 0.0, -0.85], [16.0, 1.02, 2.45, 0.28, -0.4], [39.0, 0.78, 1.30, 0.10, -1.2]]
		var q: Array = states[frame]
		e = q[0]
		span = q[1]
		ph = q[2]
		pan = q[3]
		az = q[4]
	else:
		var t := float(frame) / 7.0
		e = 16.0 + 8.0 * sin(TAU * t)
		span = 1.05 + 0.17 * t
		ph = 0.2 + 5.6 * t
		pan = 0.23 + 0.07 * sin(TAU * t)
		az = -0.43 + 0.18 * t
	var r := deg_to_rad(e)
	var v := Vector3(cos(r)*cos(az), cos(r)*sin(az), sin(r))
	var target := Vector3(pan, pan*0.25, 0.065)
	var camera := scene.get_node("Camera") as Camera3D
	camera.position = target + v * 4.0
	camera.look_at(target, Vector3(0, 0, 1))
	camera.size = span
	camera.current = true
	var a := Vector3(-0.43 + 0.8*sin(ph), -0.50, 0.28 + 0.48*(0.5 + 0.5*cos(ph))).normalized()
	var b := Vector3(0.72, 0.38 + 0.02*ph, 0.55).normalized()
	(scene.get_node("Light0") as DirectionalLight3D).look_at_from_position(Vector3.ZERO, -a, Vector3.UP)
	(scene.get_node("Light1") as DirectionalLight3D).look_at_from_position(Vector3.ZERO, -b, Vector3.UP)
	return {"frame": frame, "close": close, "camera": str(camera.position), "span": span, "light0": str(a), "light1": str(b)}

func save_scene(m: int, mode: String) -> void:
	var scene := make_scene(m, mode)
	var pack := PackedScene.new()
	check(pack.pack(scene) == OK, "pack scene")
	var path := NATIVE + "%d-%s.scn" % [m, mode]
	check(ResourceSaver.save(pack, path) == OK, "save scene " + path)
	scene.free()
	var reloaded := ResourceLoader.load(path, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
	check(reloaded != null, "reload scene " + path)
	if reloaded == null:
		return
	var live := reloaded.instantiate() as Node3D
	get_root().add_child(live)
	check(live.get_node_or_null("Inlay") is MeshInstance3D and live.get_node_or_null("Camera") is Camera3D, "node paths")
	for i in 3:
		pose(live, i, true)
	for i in 8:
		pose(live, i, false)
	print("SCENE ", m, " ", mode, " 11 poses")
	get_root().remove_child(live)
	live.free()

func write_json(path: String, value: Variant) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(value, "\t"))

func _start() -> void:
	var args := OS.get_cmdline_user_args()
	var action: String = args[0] if not args.is_empty() else "build"
	if action == "build":
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(NATIVE))
		for m in 2:
			for mode in MODES:
				create_mesh(m, mode, false)
				create_mesh(m, mode, true)
			for mode in VISUAL_MODES:
				save_scene(m, mode)
		write_json(NATIVE + "native-results.json", {"godot": Engine.get_version_info(), "records": results, "failures": failures})
		print("NATIVE_RESULT records=", results.size(), " failures=", failures.size())
		quit(0 if failures.is_empty() else 1)
	elif action in ["capture", "mask"]:
		if args.size() < 4 or DisplayServer.get_name() == "headless":
			push_error("capture needs graphical display and motif mode output path")
			quit(2)
			return
		var m := int(args[1])
		var mode: String = args[2]
		var out: String = args[3]
		if m < 0 or m > 1 or mode not in VISUAL_MODES:
			quit(2)
			return
		DirAccess.make_dir_recursive_absolute(out)
		var pack := ResourceLoader.load(NATIVE + "%d-%s.scn" % [m, mode], "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
		if pack == null:
			quit(2)
			return
		var scene := pack.instantiate() as Node3D
		get_root().add_child(scene)
		if action == "mask":
			var flat := StandardMaterial3D.new()
			flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			flat.albedo_color = Color.WHITE
			(scene.get_node("Inlay") as MeshInstance3D).material_override = flat
			var env := (scene.get_node("Environment") as WorldEnvironment).environment
			env.background_mode = Environment.BG_COLOR
			env.background_color = Color.BLACK
			env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
			(scene.get_node("Light0") as DirectionalLight3D).visible = false
			(scene.get_node("Light1") as DirectionalLight3D).visible = false
		var poses: Array = []
		for close in [true, false]:
			for i in (3 if close else 8):
				poses.append(pose(scene, i, close))
				# settle state, native capture only on graphical device
				for j in 4:
					await process_frame
					await RenderingServer.frame_post_draw
				var img := get_root().get_texture().get_image()
				var name := "close" if close else "motion"
				check(img != null and img.save_png(out.path_join("%d-%s-%s-%d%s.png" % [m, mode, name, i, "-mask" if action == "mask" else ""])) == OK, "capture")
		write_json(out.path_join("%d-%s-poses%s.json" % [m, mode, "-mask" if action == "mask" else ""]), poses)
		quit(0 if failures.is_empty() else 1)
	else:
		quit(2)
