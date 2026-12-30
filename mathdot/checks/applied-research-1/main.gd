extends Node3D
## One scene in which every shortcut of this batch has something to skip.
## Arguments after "--":
##   case=ssil|contact|lamps|sun|softsun|decals|cluster|fog|msaa|ssr|shear|sheartrue|all   which effects are on
##   out=picture.png    save the picture after `frames` frames and quit
##   time=600           instead, measure that many frames and print the graphics time
##   scan=1             print what MathdotAdvisor finds and quit

var args := {"case": "all", "out": "", "frames": "12", "time": "0", "scan": "0"}
var _rng := RandomNumberGenerator.new()
var _bumps: ImageTexture


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		if parts.size() == 2:
			args[parts[0]] = parts[1]
	_rng.seed = 7
	_build()
	if args.scan == "1":
		await get_tree().process_frame
		for feature in MathdotAdvisor.scan(get_tree().root):
			print("%s\t%s\t%s" % ["fits" if feature.fits else "no", feature.name, feature.found])
		get_tree().quit()
	elif int(args.time) > 0:
		_measure(int(args.time))
	else:
		_picture()


func _on(name_: String) -> bool:
	return args.case == name_ or args.case == "all"


func _picture() -> void:
	for i in int(args.frames):
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(args.out)
	get_tree().quit()


func _measure(count: int) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	for i in 200:
		await RenderingServer.frame_post_draw
	var times: Array[float] = []
	for i in count:
		await RenderingServer.frame_post_draw
		times.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
	times.sort()
	print("gpu_ms median %.4f p95 %.4f case %s" % [times[count / 2], times[int(count * 0.95)], args.case])
	get_tree().quit()


func _material(color: Color, bumps := false, rough := 0.6) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = rough
	if bumps:
		if _bumps == null:
			var noise := FastNoiseLite.new()
			noise.seed = 3
			noise.frequency = 0.05
			var image := noise.get_seamless_image(256, 256)
			image.bump_map_to_normal_map(6.0)
			image.generate_mipmaps()
			_bumps = ImageTexture.create_from_image(image)
		material.normal_enabled = true
		material.normal_texture = _bumps
		material.uv1_triplanar = true
	return material


func _add(mesh: Mesh, at: Vector3, material: Material, turn := Vector3.ZERO) -> void:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = material
	instance.position = at
	instance.rotation = turn
	add_child(instance)


func _box(size: Vector3, at: Vector3, material: Material, turn := Vector3.ZERO) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	_add(mesh, at, material, turn)


func _build() -> void:
	var camera := Camera3D.new()
	camera.position = Vector3(7.0, 7.0, 13.0)
	camera.fov = 55.0
	camera.far = 200.0
	add_child(camera)
	camera.look_at(Vector3(0.0, 0.5, -2.0))

	_box(Vector3(120, 1, 120), Vector3(0, -0.5, -30), _material(Color(0.55, 0.5, 0.42), false, 0.25 if args.case == "ssr" else 0.6))
	_box(Vector3(18, 5, 0.6), Vector3(0, 2.5, -7), _material(Color(0.75, 0.35, 0.25)))
	_box(Vector3(0.6, 5, 12), Vector3(-9, 2.5, -1), _material(Color(0.3, 0.5, 0.75), true))
	for i in 40:
		var size := _rng.randf_range(0.4, 1.8)
		var at := Vector3(_rng.randf_range(-8, 8), size * 0.5, _rng.randf_range(-6, 6))
		_box(Vector3.ONE * size, at, _material(Color.from_hsv(_rng.randf(), 0.5, 0.8), i % 3 == 0),
				Vector3(0, _rng.randf() * TAU, 0))
	for i in 12:
		var ball := SphereMesh.new()
		ball.radius = 0.6
		ball.height = 1.2
		_add(ball, Vector3(-7 + i * 1.2, 0.6, 4.0), _material(Color(0.8, 0.8, 0.8), false, i / 12.0))
	for i in 60:
		_box(Vector3(1, _rng.randf_range(2, 9), 1), Vector3(_rng.randf_range(-40, 40), 2, _rng.randf_range(-80, -12)),
				_material(Color(0.5, 0.6, 0.4)))

	if args.case.begins_with("shear"):
		_sheared_ball(args.case == "sheartrue")

	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.45, 0.6, 0.8)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.5, 0.55, 0.65)
	environment.ambient_light_energy = 0.4
	environment.ssil_enabled = _on("ssil") or _on("msaa")
	environment.ssr_enabled = args.case == "ssr"
	environment.ssao_enabled = _on("msaa")
	environment.volumetric_fog_enabled = _on("fog")
	environment.volumetric_fog_density = 0.03
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)

	if not args.case in ["lamps", "cluster"]:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-42, -50, 0)
		sun.shadow_enabled = true
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
		sun.directional_shadow_blend_splits = true
		sun.directional_shadow_max_distance = 45.0
		sun.directional_shadow_split_1 = 0.42
		sun.directional_shadow_split_2 = 0.65
		sun.directional_shadow_split_3 = 0.85
		sun.light_angular_distance = 0.0 if args.case == "sun" else 0.5
		sun.shadow_contact_shadows_allow = _on("contact")
		add_child(sun)

	if _on("lamps") or _on("fog"):
		for i in 8:
			var lamp := OmniLight3D.new()
			lamp.position = Vector3(-7.5 + i * 2.1, 2.2, -5.5 + (i % 3) * 3.5)
			lamp.omni_range = 7.0
			lamp.light_energy = 1.5
			lamp.light_color = Color.from_hsv(i / 8.0, 0.35, 1.0)
			lamp.light_size = 0.15 if i % 2 == 0 else 0.0
			lamp.shadow_enabled = true
			add_child(lamp)
		for i in 3:
			var spot := SpotLight3D.new()
			spot.position = Vector3(-5 + i * 5, 5, 0)
			spot.rotation_degrees = Vector3(-90, 0, 0)
			spot.spot_range = 9.0
			spot.spot_angle = 40.0
			spot.shadow_enabled = true
			add_child(spot)

	if _on("cluster"):
		for i in 160:
			var lamp := OmniLight3D.new()
			lamp.position = Vector3(_rng.randf_range(-9, 9), _rng.randf_range(0.3, 2.5), _rng.randf_range(-40, 8))
			lamp.omni_range = 2.5
			lamp.light_color = Color.from_hsv(_rng.randf(), 0.7, 1.0)
			add_child(lamp)

	if _on("decals"):
		var disc := _disc(false)
		var normal := _disc(true)
		var shine := Image.create_empty(64, 64, false, Image.FORMAT_RGBA8)
		shine.fill(Color(1.0, 0.1, 0.0))
		for i in 30:
			var decal := Decal.new()
			decal.position = Vector3(_rng.randf_range(-7, 7), 0.0, _rng.randf_range(-5, 6))
			decal.rotation.y = _rng.randf() * TAU
			decal.size = Vector3(4, 1, 4)
			decal.texture_albedo = disc
			decal.texture_normal = normal
			decal.texture_orm = ImageTexture.create_from_image(shine)
			decal.modulate = Color.from_hsv(_rng.randf(), 0.8, 0.6)
			add_child(decal)


## A ball below a stretched parent, turned so that its axes are equally long but not at right angles.
## `baked` puts the same shape and the exact normals into the mesh instead.
func _sheared_ball(baked: bool) -> void:
	var parent := Node3D.new()
	parent.position = Vector3(1.0, 4.0, 5.0)
	add_child(parent)
	var ball := MeshInstance3D.new()
	ball.material_override = _material(Color(0.9, 0.9, 0.9))
	var mesh := SphereMesh.new()
	mesh.radial_segments = 96
	mesh.rings = 48
	var stretch := Vector3(2.0, 1.0, 0.5)
	var length_x_and_z := sqrt((stretch.x ** 2 + stretch.z ** 2) / 2.0)
	var child := Basis(Vector3.UP, PI / 4.0) * Basis.from_scale(Vector3(1.0, length_x_and_z, 1.0))
	var all := Basis.from_scale(stretch) * child
	parent.add_child(ball)
	if not baked:
		parent.scale = stretch
		ball.basis = child
		ball.mesh = mesh
		return
	var arrays := mesh.get_mesh_arrays()
	var to_normals := all.inverse().transposed()
	for i in arrays[Mesh.ARRAY_VERTEX].size():
		arrays[Mesh.ARRAY_VERTEX][i] = all * arrays[Mesh.ARRAY_VERTEX][i]
		arrays[Mesh.ARRAY_NORMAL][i] = (to_normals * arrays[Mesh.ARRAY_NORMAL][i]).normalized()
	arrays[Mesh.ARRAY_TANGENT] = null
	var exact := ArrayMesh.new()
	exact.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	ball.mesh = exact


## A round spot with a see-through border, or its bumps.
func _disc(bumps: bool) -> ImageTexture:
	var image := Image.create_empty(128, 128, false, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var from_middle := Vector2(x - 63.5, y - 63.5) / 64.0
			var alpha := clampf((0.6 - from_middle.length()) * 6.0, 0.0, 1.0)
			if bumps:
				image.set_pixel(x, y, Color(0.5 + 0.4 * from_middle.x, 0.5 + 0.4 * from_middle.y, 1.0))
			else:
				image.set_pixel(x, y, Color(1, 1, 1, alpha))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
