extends Node3D
# A fight in a courtyard: lit smoke, fire, a glowing spell and sparks between solid things.
# Arguments after "--":
#   mode=0|1|2      rendering/mathdot/half_size_effects/mode
#   case=fight|fog|msaa|taa|glass|calm|empty|ortho|odd
#   emitters=1      how often the smoke and the spell are repeated (for timing)
#   frames=40       frame of the picture
#   out=file.png    save a picture and quit; without it the scene keeps running
#   time=1          print the graphics card's time for the 3D view, averaged over 300 frames, and quit
#   move=1          the camera moves sideways
#   force=1         sparks at half size too

var args := {"mode": "0", "case": "fight", "emitters": "1", "frames": "40", "out": "", "time": "0", "move": "0", "force": "0"}
var frame := 0
var camera: Camera3D
var gpu_sum := 0.0
var cpu_sum := 0.0
var effects: Array[GeometryInstance3D] = []


func _ready() -> void:
	for text in OS.get_cmdline_user_args():
		var parts := text.split("=")
		args[parts[0]] = parts[1]
	if RenderingServer.has_method("instance_geometry_set_mathdot_effect_resolution"):
		ProjectSettings.set_setting("rendering/mathdot/half_size_effects/mode", int(args.mode))
	Engine.max_fps = 0
	seed(1)
	_build_yard()
	if args.case == "calm":
		_smoke(Vector3(0, 0, 0), 0)
	elif args.case != "empty":
		for i in int(args.emitters):
			_smoke(Vector3(-1.6, 0, 0.2) + Vector3(0.1, 0, -0.1) * i, i)
			_spell(Vector3(2.2, 1.1, 0.3) + Vector3(-0.1, 0, -0.1) * i, i)
		_fire(Vector3(0.3, 0, 1.4))
		_sparks(Vector3(0.3, 0.6, 1.6))
	if args.case == "glass":
		_pane(Vector3(-1.4, 1.2, 2.2), Color(0.3, 0.7, 1.0, 0.35))
		_pane(Vector3(2.2, 1.2, -1.6), Color(1.0, 0.4, 0.2, 0.5))
	match args.case:
		"msaa": get_viewport().msaa_3d = Viewport.MSAA_4X
		"taa": get_viewport().use_taa = true
		"ortho":
			camera.set_orthogonal(7.0, 0.1, 100.0)
		"odd": get_viewport().scaling_3d_scale = 0.7005
	if args.time == "1":
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)


func _process(_delta: float) -> void:
	frame += 1
	if args.move == "1":
		camera.position.x = 0.4 + 0.02 * frame
	if args.time == "1":
		if frame > 120:
			gpu_sum += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
			cpu_sum += RenderingServer.viewport_get_measured_render_time_cpu(get_viewport().get_viewport_rid())
		if frame == 420:
			print("mode %s, %s emitters: graphics card %.3f ms, processor %.3f ms" % [args.mode, args.emitters, gpu_sum / 300.0, cpu_sum / 300.0])
			get_tree().quit()
	elif args.out != "" and frame == int(args.frames):
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(args.out)
		print("shaders built while drawing: ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW))
		get_tree().quit()


func _box(place: Vector3, size: Vector3, color: Color, turn := 0.0) -> void:
	var node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.8
	mesh.material = material
	node.mesh = mesh
	node.position = place
	node.rotation.y = turn
	add_child(node)


func _build_yard() -> void:
	camera = Camera3D.new()
	camera.fov = 45
	add_child(camera)
	camera.look_at_from_position(Vector3(0.4, 4.6, 9.0), Vector3(0.2, 1.0, 0))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, 35, 0)
	sun.light_energy = 0.9
	sun.light_color = Color(1.0, 0.93, 0.82)
	sun.shadow_enabled = true
	add_child(sun)
	var world := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.32, 0.4, 0.5)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.55, 0.62, 0.75)
	environment.ambient_light_energy = 0.5
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	if args.case == "fog":
		environment.volumetric_fog_enabled = true
		environment.volumetric_fog_density = 0.04
		environment.fog_enabled = true
		environment.fog_density = 0.01
	world.environment = environment
	add_child(world)
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(0.3, 1.0, 1.6)
	lamp.light_color = Color(1.0, 0.55, 0.2)
	lamp.light_energy = 3.0
	lamp.omni_range = 5.0
	add_child(lamp)
	_box(Vector3(0, -0.1, 0), Vector3(24, 0.2, 24), Color(0.42, 0.38, 0.33))
	_box(Vector3(0, 1.5, -4), Vector3(12, 3, 0.4), Color(0.5, 0.46, 0.4))
	for i in 5:
		_box(Vector3(-4 + 2.0 * i, 1.4, -1.2), Vector3(0.35, 2.8, 0.35), Color(0.62, 0.58, 0.5), 0.3 * i)
	# A thin railing in front of the smoke.
	for i in 24:
		_box(Vector3(-3.4 + 0.16 * i, 0.5, 1.4), Vector3(0.025, 1.0, 0.025), Color(0.12, 0.12, 0.13))
	_box(Vector3(-1.56, 1.0, 1.4), Vector3(3.8, 0.04, 0.05), Color(0.12, 0.12, 0.13))
	# Somebody in the middle of it.
	for x in [-1.3, 2.3]:
		var node := MeshInstance3D.new()
		var mesh := CapsuleMesh.new()
		mesh.radius = 0.28
		mesh.height = 1.8
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(0.55, 0.12, 0.1) if x < 0 else Color(0.12, 0.25, 0.5)
		mesh.material = material
		node.mesh = mesh
		node.position = Vector3(x, 0.9, 0.5)
		add_child(node)


func _puff() -> Texture2D:
	# A soft cloud with some detail in it.
	var noise := FastNoiseLite.new()
	noise.seed = 3
	noise.frequency = 0.035
	noise.fractal_octaves = 4
	var image := Image.create(128, 128, true, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var r := Vector2(x - 63.5, y - 63.5).length() / 64.0
			var n := noise.get_noise_2d(x, y) * 0.9 + 0.55
			image.set_pixel(x, y, Color(1, 1, 1, clampf((1.0 - r) * 2.2 * n, 0, 1) * smoothstep(1.0, 0.7, r)))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func _emitter(place: Vector3, amount: int, life: float, size: float, additive: bool, lit: bool, number: int) -> GPUParticles3D:
	var node := GPUParticles3D.new()
	node.amount = amount
	node.lifetime = life
	node.preprocess = life
	node.fixed_fps = 30
	node.interpolate = false
	node.use_fixed_seed = true
	node.seed = 11 + number
	node.position = place
	node.draw_order = GPUParticles3D.DRAW_ORDER_VIEW_DEPTH
	var quad := QuadMesh.new()
	quad.size = Vector2(size, size)
	var material := StandardMaterial3D.new()
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if additive else BaseMaterial3D.BLEND_MODE_MIX
	material.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL if lit else BaseMaterial3D.SHADING_MODE_UNSHADED
	material.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	material.billboard_keep_scale = true
	material.vertex_color_use_as_albedo = true
	material.albedo_texture = _puff()
	material.proximity_fade_enabled = lit
	material.proximity_fade_distance = 0.4
	quad.material = material
	node.draw_pass_1 = quad
	var process := ParticleProcessMaterial.new()
	process.angle_min = -180
	process.angle_max = 180
	process.gravity = Vector3.ZERO
	node.process_material = process
	add_child(node)
	effects.push_back(node)
	return node


func _fade(process: ParticleProcessMaterial, colors: PackedColorArray, places: PackedFloat32Array) -> void:
	var gradient := Gradient.new()
	gradient.colors = colors
	gradient.offsets = places
	var texture := GradientTexture1D.new()
	texture.gradient = gradient
	process.color_ramp = texture


func _smoke(place: Vector3, number: int) -> void:
	var node := _emitter(place, 48, 3.0, 1.5, false, true, number)
	var process: ParticleProcessMaterial = node.process_material
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	process.emission_box_extents = Vector3(1.0, 0.2, 0.9)
	process.direction = Vector3(0.2, 1, 0)
	process.spread = 25
	process.initial_velocity_min = 0.4
	process.initial_velocity_max = 0.9
	_fade(process, [Color(0.7, 0.68, 0.66, 0), Color(0.62, 0.6, 0.6, 0.55), Color(0.5, 0.5, 0.52, 0)], [0.0, 0.25, 1.0])


func _spell(place: Vector3, number: int) -> void:
	var node := _emitter(place, 60, 1.2, 0.9, true, false, 40 + number)
	var process: ParticleProcessMaterial = node.process_material
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	process.emission_sphere_radius = 0.9
	process.spread = 180
	process.initial_velocity_max = 0.4
	_fade(process, [Color(0.2, 0.5, 1.0, 0), Color(0.25, 0.5, 1.0, 0.3), Color(0.5, 0.2, 1.0, 0)], [0.0, 0.3, 1.0])


func _fire(place: Vector3) -> void:
	var node := _emitter(place, 40, 0.8, 0.6, true, false, 80)
	var process: ParticleProcessMaterial = node.process_material
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	process.emission_sphere_radius = 0.18
	process.direction = Vector3.UP
	process.spread = 12
	process.initial_velocity_min = 0.9
	process.initial_velocity_max = 1.5
	_fade(process, [Color(1.0, 0.7, 0.25, 0), Color(1.0, 0.45, 0.1, 0.5), Color(0.8, 0.15, 0.05, 0)], [0.0, 0.2, 1.0])


func _sparks(place: Vector3) -> void:
	var node := _emitter(place, 70, 1.0, 0.04, true, false, 90)
	if args.force == "1":
		node.set("mathdot_effect_resolution", 2)
	var process: ParticleProcessMaterial = node.process_material
	process.direction = Vector3.UP
	process.spread = 55
	process.initial_velocity_min = 1.5
	process.initial_velocity_max = 3.5
	process.gravity = Vector3(0, -4, 0)
	process.color = Color(1.0, 0.8, 0.4, 1.0) * 1.0


func _pane(place: Vector3, color: Color) -> void:
	var node := MeshInstance3D.new()
	var mesh := QuadMesh.new()
	mesh.size = Vector2(1.8, 2.0)
	var material := StandardMaterial3D.new()
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = color
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh.material = material
	node.mesh = mesh
	node.position = place
	add_child(node)
