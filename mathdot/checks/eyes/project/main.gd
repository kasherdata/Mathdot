extends Node3D
## Two eyes between lids, made by this script.
##
## mode=painted  a sphere with the same iris painted on it, smooth and shiny, as games usually do
## mode=new      MathdotEyeMaterial
## cam=near      near (default), side, talk
## light=front   front (default), side, lamp; with -nosky or -nosun added, only one of the two
## look=X        the eyes turn by X degrees to the side
## frames=N, out=FILE, seconds=N to time it

const RADIUS := 0.012
const IRIS := 0.49
const DEPTH := 0.08
const BULGE := 0.65

var args := {}


func value(key: String, otherwise: String) -> String:
	return args.get(key, otherwise)


## Lids: from the edge of an opening like an almond to the back, a little above the eye.
func lids() -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	const AROUND := 96
	const ROWS := 14
	for row in ROWS + 1:
		for i in AROUND + 1:
			var a := i / float(AROUND) * TAU
			var open := Vector2(cos(a) * 1.1, sin(a) * (0.52 if sin(a) > 0.0 else 0.42) * (1.0 - 0.25 * pow(cos(a), 2.0)))
			var far := 1.105
			var angles := open
			if row == 0:
				far = 1.0
			elif row > 2:
				angles = open.lerp(open.normalized() * 1.9, (row - 2) / float(ROWS - 2))
			elif row == 1:
				far = 1.09
				angles *= 1.0
			else:
				far = 1.12
				angles *= 1.06
			var turn := angles.length()
			var side := angles / turn
			tool.add_vertex(Vector3(side.x * sin(turn), side.y * sin(turn), cos(turn)) * far * RADIUS)
	for row in ROWS:
		for i in AROUND:
			var a := row * (AROUND + 1) + i
			for index: int in [a, a + 1, a + AROUND + 1, a + 1, a + AROUND + 2, a + AROUND + 1]:
				tool.add_index(index)
	tool.generate_normals()
	return tool.commit()


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if "=" in a:
			args[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	var picture := ImageTexture.create_from_image(Image.load_from_file("res://iris.png"))
	var material: Material
	if value("mode", "new") == "new" and ClassDB.class_exists("MathdotEyeMaterial"):
		material = ClassDB.instantiate("MathdotEyeMaterial")
		material.set("eye_radius", RADIUS)
		material.set("iris_texture", picture)
		material.set("iris_color", Color.WHITE)
		material.set("pupil_size", 0.3333)
		for key: String in args:
			if key.begins_with("eye_"):
				material.set(key.trim_prefix("eye_"), str_to_var(args[key]))
	else:
		var painted := ShaderMaterial.new()
		painted.shader = load("res://painted.gdshader")
		painted.set_shader_parameter("iris_texture", picture)
		material = painted
	var skin := StandardMaterial3D.new()
	skin.albedo_color = Color(0.72, 0.52, 0.43)
	skin.roughness = 0.6
	var ball := SphereMesh.new()
	ball.radius = RADIUS
	ball.height = RADIUS * 2.0
	ball.radial_segments = 128
	ball.rings = 64
	for side in [-1.0, 1.0]:
		var lid := MeshInstance3D.new()
		lid.mesh = lids()
		lid.material_override = skin
		lid.position.x = side * 0.032
		add_child(lid)
		var eye := MeshInstance3D.new()
		eye.mesh = ball
		eye.material_override = material
		eye.position.x = side * 0.032
		eye.rotation_degrees.y = float(value("look", "0"))
		add_child(eye)

	var light := value("light", "front")
	var world := Environment.new()
	world.background_mode = Environment.BG_COLOR
	world.background_color = Color(0.5, 0.53, 0.58)
	world.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.ambient_light_color = Color(0.5, 0.53, 0.58)
	world.reflected_light_source = Environment.REFLECTION_SOURCE_BG
	world.ssao_enabled = true
	world.ssao_radius = 0.01
	var environment := WorldEnvironment.new()
	environment.environment = world
	add_child(environment)
	if "nosky" in light:
		world.background_color = Color.BLACK
		world.ambient_light_color = Color.BLACK
	if "lamp" in light:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(0.12, 0.1, 0.12)
		lamp.light_energy = 0.03
		lamp.omni_range = 1.0
		lamp.omni_attenuation = 2.0
		lamp.light_size = 0.007
		lamp.shadow_enabled = true
		add_child(lamp)
	else:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-25, 25, 0) if "front" in light else Vector3(-12, 68, 0)
		sun.light_energy = 0.0 if "nosun" in light else 1.4
		sun.light_angular_distance = 3.0
		sun.shadow_enabled = true
		sun.directional_shadow_max_distance = 0.6
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		sun.shadow_bias = 0.01
		sun.shadow_normal_bias = 0.3
		add_child(sun)
	var camera := Camera3D.new()
	camera.near = 0.01
	add_child(camera)
	var places := {"near": [Vector3(0.032, 0.0, 0.16), Vector3(0.032, 0, 0), 12.0], "side": [Vector3(0.032 - 0.11, 0.02, 0.115), Vector3(0.032, 0, 0.004), 12.0], "talk": [Vector3(0.1, 0.04, 0.8), Vector3.ZERO, 12.0]}
	var place: Array = places[value("cam", "near")]
	camera.fov = place[2]
	camera.look_at_from_position(place[0], place[1])

	for i in int(value("frames", "8")):
		await RenderingServer.frame_post_draw
	if args.has("out"):
		get_viewport().get_texture().get_image().save_png(args.out)
	if args.has("seconds"):
		await measure(float(args.seconds))
	get_tree().quit()


## Prints the middle GPU time of a frame.
func measure(seconds: float) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var times: Array[float] = []
	var end := Time.get_ticks_msec() + int((seconds + 2.0) * 1000.0)
	while Time.get_ticks_msec() < end:
		await RenderingServer.frame_post_draw
		if Time.get_ticks_msec() > end - int(seconds * 1000.0):
			times.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
	times.sort()
	print("GPU ms per frame: %.3f (middle of %d frames), mode %s" % [times[times.size() / 2] if times else 0.0, times.size(), value("mode", "new")])
