extends Node3D
## Bounced light (SSIL) near bright things. Arguments after "--":
##   case=door|lamps|plain  out=picture.png  lights=1  0 leaves only what SSIL adds visible on grey walls

var args := {"case": "door", "out": "", "frames": "20", "energy": "3", "move": "0", "poles": "1", "ultra": "0", "half": "0"}
var _mover: Node3D

func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		args[parts[0]] = parts[1]
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color.BLACK
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.5, 0.55, 0.65)
	environment.ambient_light_energy = 0.12
	environment.ssil_enabled = true
	environment.ssil_radius = 4.0
	environment.ssil_intensity = 1.0
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	RenderingServer.environment_set_ssil_quality(RenderingServer.ENV_SSIL_QUALITY_HIGH + int(args.ultra), args.half == "1", 0.5, 2, 50, 300)
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	var camera := Camera3D.new()
	add_child(camera)
	camera.fov = 55
	camera.look_at_from_position(Vector3(0, 1.7, 5), Vector3(0, 1.3, 0))
	_box(Vector3(14, 0.2, 14), Vector3(0, -0.1, 0), Color(0.6, 0.6, 0.6))
	var e := float(args.energy)
	if args.case == "door":
		# A bright room far behind a doorway in a grey wall, and dark pillars near the camera.
		_box(Vector3(5, 4, 0.2), Vector3(-3.4, 2, 0), Color(0.6, 0.6, 0.6))
		_box(Vector3(5, 4, 0.2), Vector3(3.4, 2, 0), Color(0.6, 0.6, 0.6))
		_box(Vector3(30, 12, 0.2), Vector3(0, 4, -18), Color(1.0, 0.45, 0.15), e)
	elif args.case == "lamps":
		# Bright red poles close to the camera, a white wall with niches far behind them.
		_box(Vector3(14, 5, 0.2), Vector3(0, 2.5, -4), Color(0.7, 0.7, 0.7))
		for i in 6:
			_box(Vector3(0.5, 5, 0.8), Vector3(-5 + i * 2.0, 2.5, -3.5), Color(0.7, 0.7, 0.7))
		for i in 3 * int(args.poles):
			_box(Vector3(0.08, 3, 0.08), Vector3(-1.5 + i * 1.5, 1.5, 2.2), Color(1.0, 0.08, 0.04), e)
	elif args.case == "close":
		# The same poles right at the wall: their glow on it is real and must stay.
		_box(Vector3(14, 5, 0.2), Vector3(0, 2.5, -4), Color(0.7, 0.7, 0.7))
		for i in 3:
			_box(Vector3(0.15, 3, 0.15), Vector3(-2.5 + i * 2.5, 1.5, -3.5), Color(1.0, 0.08, 0.04), e)
	elif args.case == "cellar":
		environment.ambient_light_color = Color(0.45, 0.55, 0.8)
		environment.ambient_light_energy = 0.35
		var stone := Color(0.5, 0.47, 0.43)
		_box(Vector3(14, 5, 0.2), Vector3(0, 2.5, -5), stone)
		for i in 5:
			_box(Vector3(0.6, 5, 0.6), Vector3(-5 + i * 2.5, 2.5, -4.6), stone)
			_box(Vector3(2.5, 0.35, 0.5), Vector3(-5 + i * 2.5, 3.1, -4.7), stone)
		for i in 7:
			_box(Vector3(0.7, 0.7, 0.7), Vector3(-3.9 + i * 1.3, 0.35, -3.6 - 0.4 * (i % 2)), Color(0.45, 0.33, 0.22))
		# Lanterns that hang close to the camera.
		for i in 3:
			_box(Vector3(0.22, 0.32, 0.22), Vector3(-1.6 + i * 1.6, 1.75 - 0.35 * (i % 2), 2.0), Color(1.0, 0.45, 0.12), e * 4.0)
			_box(Vector3(0.02, 3, 0.02), Vector3(-1.6 + i * 1.6, 3.4 - 0.35 * (i % 2), 2.0), Color(0.1, 0.1, 0.1))
	else:
		_box(Vector3(14, 5, 0.2), Vector3(0, 2.5, -4), Color(0.7, 0.7, 0.7))
		_box(Vector3(1, 1, 0.2), Vector3(0, 0.5, -3.8), Color(1.0, 0.3, 0.1), e)
	for j in int(args.frames):
		camera.position.x += float(args.move)
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(args.out)
	get_tree().quit()

func _box(size: Vector3, at: Vector3, color: Color, glow := 0.0) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 1.0
	material.metallic_specular = 0.0
	if glow > 0.0:
		material.emission_enabled = true
		material.emission = color
		material.emission_energy_multiplier = glow
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position = at
	add_child(node)
