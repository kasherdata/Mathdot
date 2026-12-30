extends Node3D
## A small yard where things move.
##
## mode=off      as Godot draws it
## mode=blur     with rendering/mathdot/motion_blur
## mode=truth    64 pictures from the time the shutter is open, for reference.py to add up; out=FOLDER
## cam=still     still (default), follow (goes along with the runner), pan (turns), game (from high above, goes along)
## shutter=0.5, samples=16, camera=1.0, longest=0.08   settings of the effect
## taa=1, frames=N, out=FILE, seconds=N to time it

const AT := 1.0 # The picture is taken at this time, in seconds.

var args := {}
var runner := Node3D.new()
var blade := Node3D.new()
var orb := Node3D.new()
var legs: Array[Node3D] = []
var camera := Camera3D.new()


func value(key: String, otherwise: String) -> String:
	return args.get(key, otherwise)


func paint(color: Color, glow := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.7
	if glow > 0.0:
		m.emission_enabled = true
		m.emission = color
		m.emission_energy_multiplier = glow
	return m


func add(parent: Node3D, mesh: Mesh, at: Vector3, material: Material, turn := Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.position = at
	node.rotation = turn
	node.material_override = material
	parent.add_child(node)
	return node


func box(size: Vector3) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = size
	return m


func ball(radius: float, height := 0.0) -> Mesh:
	if height > 0.0:
		var c := CapsuleMesh.new()
		c.radius = radius
		c.height = height
		return c
	var m := SphereMesh.new()
	m.radius = radius
	m.height = radius * 2.0
	return m


func pose(t: float) -> void:
	runner.position = Vector3(-4.0 + 4.0 * t, 0, 0)
	for i in 2:
		legs[i].rotation.z = sin(t * 11.0 + i * PI) * 0.8
	blade.rotation = Vector3(0, 0, 0.5 - (t - AT) * 18.0)
	orb.position = Vector3(3.4 - 12.0 * (t - 0.85), 1.5, 1.3)
	match value("cam", "still"):
		"follow":
			camera.look_at_from_position(runner.position + Vector3(0.6, 1.9, 5.2), runner.position + Vector3(0.4, 0.9, 0))
		"pan":
			camera.look_at_from_position(Vector3(0.6, 1.9, 5.2), Vector3(0.4, 0.9, 0))
			camera.rotate_y((t - AT) * 1.4)
		"game":
			camera.look_at_from_position(runner.position + Vector3(0, 10, 9.5), runner.position)
		_:
			camera.look_at_from_position(Vector3(0.6, 1.9, 5.2), Vector3(0.4, 0.9, 0))


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if "=" in a:
			args[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	var blur := value("mode", "blur") == "blur"
	ProjectSettings.set_setting("rendering/mathdot/motion_blur/enabled", blur)
	for pair: Array in [["shutter", "shutter"], ["samples", "samples"], ["camera", "camera_motion"], ["longest", "longest"]]:
		if args.has(pair[0]):
			ProjectSettings.set_setting("rendering/mathdot/motion_blur/" + pair[1], str_to_var(args[pair[0]]))
	get_viewport().use_taa = value("taa", "0") == "1"

	var world := Environment.new()
	world.background_mode = Environment.BG_COLOR
	world.background_color = Color(0.55, 0.62, 0.7)
	world.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.ambient_light_color = Color(0.6, 0.68, 0.8)
	world.ambient_light_energy = 0.5
	var environment := WorldEnvironment.new()
	environment.environment = world
	add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.light_energy = 0.7
	sun.shadow_enabled = true
	add_child(sun)

	var picture := Image.create(256, 256, false, Image.FORMAT_RGB8)
	var random := RandomNumberGenerator.new()
	random.seed = 3
	for y in 8:
		for x in 8:
			var tone := random.randf_range(0.35, 0.7)
			picture.fill_rect(Rect2i(x * 32 + 1, y * 32 + 1, 30, 30), Color(tone, tone * 0.93, tone * 0.82))
	picture.generate_mipmaps()
	var stone := StandardMaterial3D.new()
	stone.albedo_texture = ImageTexture.create_from_image(picture)
	stone.uv1_triplanar = true
	stone.uv1_scale = Vector3.ONE * 0.4
	stone.roughness = 0.9
	add(self, box(Vector3(60, 1, 40)), Vector3(0, -0.5, 0), stone)
	add(self, box(Vector3(60, 3, 0.5)), Vector3(0, 1.5, -4), stone)
	for i in 9:
		add(self, box(Vector3(0.5, 2.6, 0.5)), Vector3(-10.0 + i * 2.5, 1.3, -2.4), paint(Color(0.5, 0.33, 0.2)))
	add(self, box(Vector3(0.35, 1.5, 0.35)), Vector3(1.9, 0.75, 1.0), paint(Color(0.25, 0.4, 0.3)))

	add(runner, ball(0.24, 1.0), Vector3(0, 1.2, 0), paint(Color(0.7, 0.2, 0.15)))
	add(runner, ball(0.16), Vector3(0, 1.88, 0), paint(Color(0.85, 0.65, 0.5)))
	for i in 2:
		var leg := Node3D.new()
		leg.position = Vector3(0, 0.8, 0.12 if i == 0 else -0.12)
		add(leg, ball(0.09, 0.85), Vector3(0, -0.38, 0), paint(Color(0.2, 0.2, 0.3)))
		runner.add_child(leg)
		legs.append(leg)
	blade.position = Vector3(0.1, 1.3, 0.3)
	add(blade, box(Vector3(1.1, 0.09, 0.03)), Vector3(0.85, 0, 0), paint(Color(0.85, 0.88, 0.95)))
	runner.add_child(blade)
	add_child(runner)
	add(orb, ball(0.13), Vector3.ZERO, paint(Color(1.0, 0.55, 0.15), 0.6))
	add_child(orb)
	camera.fov = 50 if value("cam", "still") != "game" else 35
	add_child(camera)

	var step := 1.0 / float(value("fps", "60"))
	if value("mode", "blur") == "truth":
		var open := float(value("shutter", "0.5")) / 60.0
		for i in 64:
			pose(AT + ((i + 0.5) / 64.0 - 0.5) * open)
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%02d.png" % [args.out, i])
		get_tree().quit()
		return
	var frames := int(value("frames", "5"))
	for i in frames:
		pose(AT - (frames - 1 - i) * step)
		await RenderingServer.frame_post_draw
		if args.has("film"):
			get_viewport().get_texture().get_image().save_png("%s/%03d.png" % [args.film, i])
	if args.has("out"):
		get_viewport().get_texture().get_image().save_png(args.out)
	if args.has("seconds"):
		await measure(float(args.seconds), step)
	get_tree().quit()


## Prints the middle GPU time of a frame.
func measure(seconds: float, step: float) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var times: Array[float] = []
	var end := Time.get_ticks_msec() + int((seconds + 2.0) * 1000.0)
	var i := 0
	while Time.get_ticks_msec() < end:
		i += 1
		pose(AT + fmod(i * step, 1.0))
		await RenderingServer.frame_post_draw
		if Time.get_ticks_msec() > end - int(seconds * 1000.0):
			times.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
	times.sort()
	print("GPU ms per frame: %.3f (middle of %d frames), mode %s" % [times[times.size() / 2] if times else 0.0, times.size(), value("mode", "blur")])
