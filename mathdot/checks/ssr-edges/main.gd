extends Node3D
## A polished floor behind pillars, a railing and a figure. Arguments after "--":
##   case=hall|flat   flat: one plain wavy floor without edges, where nothing may change
##   out=picture.png shift=0.0   shift moves the camera sideways

var args := {"case": "hall", "out": "", "shift": "0", "frames": "12", "count": "1"}
var _camera := Camera3D.new()

func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		args[parts[0]] = parts[1]
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.05, 0.06, 0.08)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.5, 0.55, 0.65)
	environment.ambient_light_energy = 0.25
	environment.ssr_enabled = true
	environment.ssr_max_steps = 64
	environment.ssr_fade_in = 0.15
	environment.ssr_fade_out = 2.0
	environment.ssr_depth_tolerance = 0.2
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	add_child(_camera)
	_camera.fov = 45
	_camera.look_at_from_position(Vector3(float(args.shift), 1.7, 12), Vector3(float(args.shift), 1.0, 0))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.light_energy = 0.6
	add_child(sun)
	# Floor, and bright tall windows at the end of the hall.
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(40, 60)
	_add(floor_mesh, _material(Color(0.12, 0.1, 0.09), 0.06, 0.6), Vector3(0, 0, -10))
	for i in 5:
		_box(Vector3(1.6, 5, 0.2), Vector3((i - 2) * 3.0, 2.6, -14), Color(1.0, 0.75, 0.4), 3.0)
	_box(Vector3(30, 8, 0.2), Vector3(0, 4, -14.3), Color(0.25, 0.2, 0.17))
	if args.case == "hall":
		# Rough dark things in front of the shiny floor.
		for i in 4:
			var pillar := CylinderMesh.new()
			pillar.top_radius = 0.25
			pillar.bottom_radius = 0.25
			pillar.height = 5
			_add(pillar, _material(Color(0.12, 0.12, 0.14), 0.35, 0.0), Vector3(-4.2 + i * 2.8, 2.5, 1.0 - i * 1.5))
		for i in 40:
			_box(Vector3(0.04, 0.8, 0.04), Vector3(-4 + i * 0.2, 0.4, 5), Color(0.1, 0.1, 0.1))
		_box(Vector3(8, 0.05, 0.05), Vector3(0, 0.82, 5), Color(0.1, 0.1, 0.1))
		var body := CapsuleMesh.new()
		body.radius = 0.3
		body.height = 1.75
		_add(body, _material(Color(0.1, 0.13, 0.25), 0.5, 0.0), Vector3(0.9, 0.88, 7))
	if args.case == "tables":
		# Polished table tops and rails, facing up like the floor behind them.
		for i in 3:
			_shiny(Vector3(1.8, 0.05, 0.9), Vector3(-2.6 + i * 2.6, 0.78, 6.5), Color(0.1, 0.07, 0.05), 0.12)
			for x in [-0.8, 0.8]:
				_box(Vector3(0.06, 0.76, 0.06), Vector3(-2.6 + i * 2.6 + x, 0.38, 6.5), Color(0.1, 0.1, 0.1))
		for i in 8:
			_shiny(Vector3(9, 0.03, 0.03), Vector3(0, 0.35 + 0.15 * i, 1.0 - 0.5 * i), Color(0.1, 0.1, 0.1), 0.3)
	if args.case == "steps":
		# Wet stepping stones and planks above still water, all facing up.
		_camera.look_at_from_position(Vector3(float(args.shift), 3.2, 14), Vector3(float(args.shift), 0.5, -4))
		for i in 26:
			for j in 9:
				_shiny(Vector3(0.45, 0.06, 0.5), Vector3(-5.2 + j * 1.3 + 0.4 * (i % 2), 0.5, 8.0 - i * 0.8), Color(0.03, 0.05, 0.05), 0.02 if (i + j) % 2 else 0.2)
	for i in int(args.count):
		for j in int(args.frames):
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(args.out.replace("#", str(i)))
		_camera.position.x += 0.01
	get_tree().quit()

func _material(color: Color, rough: float, metal: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = rough
	material.metallic = metal
	return material

func _add(mesh: Mesh, material: Material, at: Vector3) -> void:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position = at
	add_child(node)

func _box(size: Vector3, at: Vector3, color: Color, glow := 0.0) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	var material := _material(color, 0.8, 0.0)
	if glow > 0.0:
		material.emission_enabled = true
		material.emission = color
		material.emission_energy_multiplier = glow
	_add(mesh, material, at)

func _shiny(size: Vector3, at: Vector3, color: Color, rough: float) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	_add(mesh, _material(color, rough, 0.6), at)
