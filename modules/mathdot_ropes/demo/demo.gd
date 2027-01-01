extends Node3D
# Ship's rigging in the wind, a chain railing, a lantern that a walker bumps into.
# --close looks at the lantern, --railing at the chain, --rigging at a rope; --shots=DIR saves three
# pictures, --once ends by itself. A model scene can replace the capsule: --body=PATH
var lamp: Node3D
var walker: CharacterBody3D
var hanging: Node3D
var clock := 0.0
var shots := ""
var once := false
var taken := 0

func _mat(color: Color, metal := 0.0, rough := 0.7) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metal
	m.roughness = rough
	return m

func _box(pos: Vector3, size: Vector3, mat: Material, parent: Node3D = self) -> MeshInstance3D:
	var inst := MeshInstance3D.new()
	inst.mesh = BoxMesh.new()
	inst.mesh.size = size
	inst.material_override = mat
	parent.add_child(inst)
	inst.position = pos
	return inst

func _post(pos: Vector3, height: float, mat: Material, r := 0.09) -> void:
	var inst := MeshInstance3D.new()
	inst.mesh = CylinderMesh.new()
	inst.mesh.top_radius = r * 0.85
	inst.mesh.bottom_radius = r
	inst.mesh.height = height
	inst.material_override = mat
	add_child(inst)
	inst.position = pos + Vector3.UP * height * 0.5

func _rope(from: Vector3, to: Vector3, length: float, radius: float, chain := false) -> Node3D:
	var r: Node3D = ClassDB.instantiate("MathdotRope3D")
	r.position = from
	r.end_offset = to - from
	r.rope_length = length
	r.radius = radius
	r.collision_mask = 2
	if chain:
		r.look = 1
		r.material_override = _mat(Color(0.30, 0.31, 0.33), 0.85, 0.42)
	else:
		r.material_override = ShaderMaterial.new()
		r.material_override.shader = preload("rope_fiber.gdshader")
	add_child(r)
	return r

func _lantern() -> Node3D:
	var l := Node3D.new()
	add_child(l)
	var iron := _mat(Color(0.10, 0.09, 0.08), 0.6, 0.5)
	_box(Vector3(0, -0.10, 0), Vector3(0.24, 0.03, 0.24), iron, l)
	_box(Vector3(0, -0.06, 0), Vector3(0.14, 0.05, 0.14), iron, l)
	_box(Vector3(0, -0.44, 0), Vector3(0.24, 0.04, 0.24), iron, l)
	for x in [-0.1, 0.1]:
		for z in [-0.1, 0.1]:
			_box(Vector3(x, -0.27, z), Vector3(0.018, 0.33, 0.018), iron, l)
	var flame := _mat(Color(1, 0.7, 0.35))
	flame.emission_enabled = true
	flame.emission = Color(1, 0.55, 0.2)
	flame.emission_energy_multiplier = 5.0
	var f := MeshInstance3D.new()
	f.mesh = SphereMesh.new()
	f.mesh.radius = 0.035
	f.mesh.height = 0.11
	f.material_override = flame
	f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	l.add_child(f)
	f.position.y = -0.3
	var light := OmniLight3D.new()
	l.add_child(light)
	light.position.y = -0.27
	light.light_color = Color(1, 0.62, 0.3)
	light.light_energy = 2.2
	light.light_size = 0.03
	light.omni_range = 7
	light.shadow_enabled = true
	return l

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	once = "--once" in args
	var body := ""
	for arg in args:
		if arg.begins_with("--shots="):
			shots = arg.trim_prefix("--shots=")
		if arg.begins_with("--body="):
			body = arg.trim_prefix("--body=")
	var stone := _mat(Color(0.33, 0.31, 0.28), 0, 0.95)
	var wood := _mat(Color(0.26, 0.17, 0.10), 0, 0.85)
	_box(Vector3(0, -0.1, 0), Vector3(20, 0.2, 10), stone)
	_box(Vector3(-4.8, 0.22, 0), Vector3(3.1, 0.45, 2.7), wood)
	_post(Vector3(-5.5, 0.45, 0), 4.2, wood, 0.12)
	_post(Vector3(-3.8, 0.45, 0), 3.6, wood, 0.11)
	for r in [
			_rope(Vector3(-5.5, 4.45, 0), Vector3(-3.8, 3.85, 0), 2.1, 0.028),
			_rope(Vector3(-5.5, 4.45, 0), Vector3(-6.2, 0.45, 1.2), 4.35, 0.022),
			_rope(Vector3(-5.5, 4.45, 0), Vector3(-4.3, 0.45, 1.2), 4.5, 0.022),
			_rope(Vector3(-3.8, 3.85, 0), Vector3(-3.4, 0.45, 1.2), 3.7, 0.022)]:
		r.wind = Vector3(1.5, 0, 1.0)
		r.gusts = 1.0
	_box(Vector3(0, 0.1, 0), Vector3(4.1, 0.2, 2), wood)
	for i in 3:
		_post(Vector3(-2 + i * 2, 0.2, 0.92), 1.0, wood)
	for i in 2:
		_rope(Vector3(-2 + i * 2, 1.12, 0.92), Vector3(i * 2, 1.12, 0.92), 2.3, 0.011, true)
	_post(Vector3(4.5, 0, -0.9), 3.3, wood, 0.11)
	_box(Vector3(4.9, 3.2, -0.45), Vector3(0.13, 0.13, 1.3), wood).look_at_from_position(Vector3(4.85, 3.2, -0.45), Vector3(5.2, 3.2, 0))
	lamp = _lantern()
	hanging = _rope(Vector3(5.2, 3.15, 0), Vector3.ZERO, 1.35, 0.009, true)
	hanging.fixed_end = false
	hanging.hanging_node = hanging.get_path_to(lamp)
	hanging.hanging_weight = 5.0
	hanging.hanging_radius = 0.2
	walker = CharacterBody3D.new()
	walker.collision_layer = 2
	walker.collision_mask = 0
	add_child(walker)
	walker.position = Vector3(2.6, 0.9, 0.05)
	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	shape.shape.radius = 0.2
	shape.shape.height = 1.8
	walker.add_child(shape)
	if body.is_empty():
		var figure := MeshInstance3D.new()
		figure.mesh = CapsuleMesh.new()
		figure.mesh.radius = 0.2
		figure.mesh.height = 1.8
		figure.material_override = _mat(Color(0.28, 0.39, 0.60))
		walker.add_child(figure)
	else:
		var figure: Node3D = load(body).instantiate()
		walker.add_child(figure)
		figure.position.y = -0.9
		figure.rotation.y = PI * 0.5
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.10, 0.13, 0.19)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.45, 0.53, 0.68)
	env.environment.ambient_light_energy = 0.8
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	add_child(env)
	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_energy = 1.6
	sun.light_color = Color(0.75, 0.82, 1.0)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 30
	var camera := Camera3D.new()
	add_child(camera)
	camera.fov = 40
	if "--close" in args:
		camera.look_at_from_position(Vector3(4.3, 2.3, 4.6), Vector3(5.1, 1.7, 0))
	elif "--railing" in args:
		camera.fov = 30
		camera.look_at_from_position(Vector3(0.6, 1.9, 3.3), Vector3(0, 1.0, 0.92))
	elif "--rigging" in args:
		camera.fov = 25
		camera.look_at_from_position(Vector3(-4.3, 3.9, 2.6), Vector3(-4.75, 3.75, 0))
	else:
		camera.look_at_from_position(Vector3(0, 9.0, 11.5), Vector3(0, 1.2, 0))
	camera.current = true

func _physics_process(dt: float) -> void:
	clock += dt
	walker.velocity = Vector3(1.4, 0, 0)
	walker.move_and_slide()
	if not shots.is_empty() and DisplayServer.get_name() != "headless":
		var times := [1.5, 2.1, 4.5]
		if taken < times.size() and clock > times[taken]:
			_capture.call_deferred(taken)
			taken += 1
	if once and clock > 6.0:
		print("demo complete, lamp at ", lamp.global_position, ", chain length ", hanging.get_current_length())
		get_tree().quit()

func _capture(index: int) -> void:
	await RenderingServer.frame_post_draw
	print("capture ", get_viewport().get_texture().get_image().save_png(shots.path_join("rope_%d.png" % index)))
