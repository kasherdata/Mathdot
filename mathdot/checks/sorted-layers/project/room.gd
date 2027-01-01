extends Node3D
## A room with real materials: a fire behind blocks of glass, smoke that drifts through a stained pane,
## a spell around a head of hair. Start it with SCENE=room shot.sh.
##   part=fire, smoke, hair, all       cam=eye, above
##   move=1   the camera slides and the spell flies      frames=90   when the picture is taken
##   aa=taa, clean (Mathdot's own), fsr2, off            clip=folder writes every second picture from frame 60 on
##   out=a.png   time=1 prints milliseconds of the graphics card
##   truth=1  also writes the same moment without smoothing, three times as large and shrunk, as a_truth.png.
##            From the same run, because the gas is never the same twice.

var args: Dictionary[String, String] = {}
var frame := 0
var total := 0.0
var camera: Camera3D
var spells: Array[Node3D] = []
var hair: Node3D
var large: SubViewport
var large_camera: Camera3D


func box(at: Vector3, size: Vector3, look: Material, turn := 0.0) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = look
	part.mesh = mesh
	part.position = at
	part.rotation.y = turn
	add_child(part)
	return part


func stone(color: Color, size := 0.5, seed_of := 1) -> StandardMaterial3D:
	# Bricks of slightly different shades, drawn into a picture.
	var picture := Image.create(128, 128, false, Image.FORMAT_RGB8)
	var random := RandomNumberGenerator.new()
	random.seed = seed_of
	for by in 4:
		for bx in 4:
			var shade := random.randf_range(0.6, 1.1)
			for y in 32:
				for x in 32:
					var joint := x < 2 or y < 2
					var grain := random.randf_range(0.93, 1.05)
					picture.set_pixel((bx * 32 + x + (16 if by % 2 == 1 else 0)) % 128, by * 32 + y, color * (0.35 if joint else shade * grain))
	picture.generate_mipmaps()
	var look := StandardMaterial3D.new()
	look.albedo_texture = ImageTexture.create_from_image(picture)
	look.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	look.uv1_triplanar = true
	look.uv1_scale = Vector3.ONE * size
	look.roughness = 0.85
	return look


func fire(at: Vector3, preset: int, values: Dictionary) -> Node3D:
	var gas := ClassDB.instantiate(&"MathdotFire3D") as Node3D
	gas.call(&"apply_preset", preset)
	for key: String in values:
		gas.set(key, values[key])
	gas.position = at
	add_child(gas)
	return gas


func glass(color: Color, bend := 0.0) -> StandardMaterial3D:
	var look := StandardMaterial3D.new()
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.albedo_color = color
	look.roughness = 0.05
	look.metallic_specular = 0.5
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	if bend != 0.0:
		look.cull_mode = BaseMaterial3D.CULL_BACK
		look.refraction_enabled = true
		look.refraction_scale = bend
		var noise := FastNoiseLite.new()
		noise.frequency = 0.025
		var bumps := NoiseTexture2D.new()
		bumps.noise = noise
		bumps.as_normal_map = true
		bumps.bump_strength = 6.0
		bumps.seamless = true
		look.normal_enabled = true
		look.normal_texture = bumps
		look.uv1_scale = Vector3(2, 2, 2)
	return look


func make_hair(at: Vector3) -> void:
	hair = Node3D.new()
	hair.position = at
	add_child(hair)
	var head := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radius = 0.2
	ball.height = 0.46
	var skin := StandardMaterial3D.new()
	skin.albedo_color = Color(0.62, 0.42, 0.32)
	skin.roughness = 0.6
	ball.material = skin
	head.mesh = ball
	hair.add_child(head)
	var picture := Image.create(128, 256, true, Image.FORMAT_RGBA8)
	var random := RandomNumberGenerator.new()
	random.seed = 7
	picture.fill(Color(0.3, 0.16, 0.08, 0.0))
	for strand in 34:
		var x := random.randf_range(6, 122)
		var bend := random.randf_range(-10, 10)
		var shade := random.randf_range(0.5, 1.5)
		var end := random.randf_range(0.75, 1.0)
		for y in 256:
			var t := y / 255.0
			var sx := x + bend * t * t
			for dx in range(-2, 3):
				var px := int(sx) + dx
				if px >= 0 and px < 128:
					var a := clampf(1.9 - absf(px + 0.5 - sx), 0.0, 1.0) * smoothstep(end, end - 0.25, t)
					if a > picture.get_pixel(px, y).a:
						picture.set_pixel(px, y, Color(0.42 * shade, 0.2 * shade, 0.09 * shade, a))
	picture.generate_mipmaps()
	var look := StandardMaterial3D.new()
	look.albedo_texture = ImageTexture.create_from_image(picture)
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	look.roughness = 0.45
	# One mesh with all cards, as hair comes from a modeling program: nothing can sort its triangles.
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 70:
		var yaw := i * 2.399963
		var layer := 0.205 + 0.02 * (i % 4)
		var out := Vector3(sin(yaw), 0, cos(yaw))
		var side := Vector3(cos(yaw), 0, -sin(yaw)) * 0.085
		var last: Array[Vector3] = []
		for step in 9:
			var t := step / 8.0
			var angle := lerpf(0.25, 1.5, minf(t * 1.5, 1.0))
			var place := out * (sin(angle) * layer + 0.05 * t * t) + Vector3.UP * (cos(angle) * layer * 1.15 + 0.03 - maxf(t - 0.55, 0.0) * 0.75)
			var now: Array[Vector3] = [place - side, place + side]
			if step > 0:
				var v0 := (step - 1) / 8.0
				for c: Array in [[last[0], 0, v0], [last[1], 1, v0], [now[1], 1, t], [last[0], 0, v0], [now[1], 1, t], [now[0], 0, t]]:
					tool.set_uv(Vector2(c[1], c[2]))
					tool.set_normal((out + Vector3.UP * 0.4).normalized())
					tool.add_vertex(c[0])
			last = now
	tool.set_material(look)
	var cards := MeshInstance3D.new()
	cards.mesh = tool.commit()
	hair.add_child(cards)


func spell(at: Vector3, color: Color) -> void:
	var one := Node3D.new()
	one.position = at
	one.set_meta("home", at)
	add_child(one)
	spells.append(one)
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	look.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	look.albedo_color = color
	var fade := GradientTexture2D.new()
	fade.fill = GradientTexture2D.FILL_RADIAL
	fade.fill_from = Vector2(0.5, 0.5)
	fade.fill_to = Vector2(0.5, 0.0)
	fade.gradient = Gradient.new()
	fade.gradient.colors = PackedColorArray([Color(1, 1, 1, 1), Color(0.5, 0.5, 0.5, 0.5), Color(0, 0, 0, 0)])
	fade.gradient.offsets = PackedFloat32Array([0.0, 0.25, 1.0])
	look.albedo_texture = fade
	for size: float in [0.34, 0.13]:
		var part := MeshInstance3D.new()
		var mesh := QuadMesh.new()
		mesh.size = Vector2(size, size)
		mesh.material = look
		part.mesh = mesh
		one.add_child(part)
	var lamp := OmniLight3D.new()
	lamp.light_color = color
	lamp.light_energy = 0.35
	lamp.omni_range = 1.5
	one.add_child(lamp)


func has_part(name_of: String) -> bool:
	return args.get("part", "all") in ["all", name_of]


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		var both: PackedStringArray = arg.split("=", true, 1)
		args[both[0]] = both[1] if both.size() > 1 else "1"
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.01, 0.012, 0.02)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color(0.5, 0.6, 0.8)
	world.environment.ambient_light_energy = 0.45
	world.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	world.environment.glow_enabled = true
	add_child(world)
	box(Vector3(0, -0.1, 0), Vector3(12, 0.2, 9), stone(Color(0.52, 0.47, 0.42), 0.5, 1))
	box(Vector3(0, 1.6, -2.1), Vector3(12, 3.4, 0.2), stone(Color(0.6, 0.5, 0.4), 0.45, 2))
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(0.5, 2.9, 2.0)
	lamp.light_energy = 2.2
	lamp.light_color = Color(1.0, 0.9, 0.78)
	lamp.omni_range = 9.0
	lamp.shadow_enabled = true
	add_child(lamp)
	var iron := StandardMaterial3D.new()
	iron.albedo_color = Color(0.06, 0.06, 0.07)
	iron.metallic = 0.8
	iron.roughness = 0.4
	if has_part("fire"):
		# A fire behind a wall of wavy glass, and a block of it lying in front of both.
		fire(Vector3(1.9, 0.25, -0.75), 0, {"fuel_smoke": 3.0})
		box(Vector3(1.9, 0.12, -0.75), Vector3(0.7, 0.24, 0.7), iron)
		for i in (0 if args.has("open") else 3): # open=1 leaves the glass out.
			box(Vector3(1.28 + i * 0.62, 0.75, 0.1), Vector3(0.6, 1.5, 0.12), glass(Color(0.85, 0.97, 0.92, 0.16), 0.045))
		box(Vector3(1.9, 1.53, 0.1), Vector3(2.0, 0.06, 0.18), iron)
	if has_part("smoke"):
		# Smoke that rises through two stained panes standing in a cross.
		fire(Vector3(-1.9, 0.05, 0.0), 5, {"smoke_color": Color(0.85, 0.83, 0.8)})
		box(Vector3(-1.9, 0.85, 0.0), Vector3(1.9, 1.5, 0.02), glass(Color(0.1, 0.3, 0.95, 0.5)), 0.65)
		box(Vector3(-1.9, 0.85, 0.0), Vector3(1.9, 1.5, 0.02), glass(Color(1.0, 0.35, 0.05, 0.5)), -0.75)
	if has_part("hair"):
		box(Vector3(0, 0.4, 0.6), Vector3(0.3, 0.8, 0.3), stone(Color(0.5, 0.5, 0.52), 1.2, 3))
		make_hair(Vector3(0, 1.12, 0.6))
		for i in 4:
			spell(Vector3(0, 1.0 + 0.1 * i, 0.6), Color(0.25, 0.75, 1.0) if i % 2 == 0 else Color(0.8, 0.35, 1.0))
	camera = Camera3D.new()
	camera.fov = 45 if args.get("cam", "eye") == "eye" else 38
	add_child(camera)
	match args.get("aa", "off"):
		"taa", "clean": get_viewport().use_taa = true
		"fsr2": get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2
	if args.has("truth"):
		large = SubViewport.new()
		large.size = get_window().size * 3
		large.world_3d = get_viewport().world_3d
		large.render_target_update_mode = SubViewport.UPDATE_DISABLED
		add_child(large)
		large_camera = Camera3D.new()
		large_camera.fov = camera.fov
		large.add_child(large_camera)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), args.has("time"))
	place(0)


func place(at: int) -> void:
	var t := at / 60.0
	var slide := sin(t * 1.1) * 0.9 if args.has("move") else 0.0
	var eye := Vector3(slide, 1.75, 4.9)
	var to := Vector3(slide * 0.35, 0.85, 0.0)
	if args.get("cam", "eye") == "above":
		eye = Vector3(slide, 6.2, 6.2)
		to = Vector3(slide, 0.5, 0.0)
	match args.get("part", "all"):
		"hair":
			eye = Vector3(slide * 0.3, 1.25, 2.2)
			to = Vector3(0, 1.0, 0.6)
		"fire":
			eye = Vector3(1.9 + slide * 0.5, 1.3, 3.1)
			to = Vector3(1.9, 0.8, 0.0)
		"smoke":
			eye = Vector3(-1.9 + slide * 0.5, 1.5, 3.3)
			to = Vector3(-1.9, 0.85, 0.0)
	camera.look_at_from_position(eye, to)
	for i in spells.size():
		var turn := (t if args.has("move") else 1.0) * (2.6 + 0.5 * i) + i * 1.7
		spells[i].position = spells[i].get_meta("home") + Vector3(sin(turn) * 0.36, 0.06 * sin(turn * 1.7), cos(turn) * 0.36)


func _process(_delta: float) -> void:
	frame += 1
	place(frame)
	var last := int(args.get("frames", "90"))
	if args.has("time") and frame > last / 2:
		total += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	if args.has("clip") and frame >= 60 and frame % 2 == 0:
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%04d.png" % [args["clip"], frame])
	if frame == last:
		if large:
			large_camera.global_transform = camera.global_transform
			large.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		if large:
			var picture := large.get_texture().get_image()
			picture.convert(Image.FORMAT_RGB8)
			picture.save_png(args["out"].get_basename() + "_truth.png")
		if args.has("out"):
			get_viewport().get_texture().get_image().save_png(args["out"])
		if args.has("time"):
			print("ms ", total / (last - last / 2))
		get_tree().quit()
