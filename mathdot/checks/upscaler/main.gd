extends Node3D
## Thin posts, wires, cut-out leaves and turning boxes, with a camera that walks past them.
## 1 off   2 FSR 4   3 to 7 the quality steps   Escape: end
## After "--": mode=0|1 quality=0..4 out=FILE.png (saves picture 120 and ends)   truth=1 (the same picture, drawn
## 16 times as fine)   time=1 (milliseconds on the card)   toggle=1 (switches a lot before the picture)   switch=1 (everything a menu can do, one after the other)

var opt := {"mode": "0", "quality": "1", "out": "", "truth": "0", "time": "0", "switch": "0", "toggle": "0", "world": "1"}
var camera := Camera3D.new()
var world := WorldEnvironment.new()
var boxes: Array[Node3D] = []
var info := Label.new()
var frame := 0
var hand := false


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		opt[arg.get_slice("=", 0)] = arg.substr(arg.find("=") + 1)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_build()
	hand = opt.out == "" and opt.time == "0" and opt.switch == "0"
	print("driver ", RenderingServer.get_current_rendering_driver_name(), " ", RenderingServer.get_video_adapter_name())
	var view := get_viewport()
	if opt.truth == "1":
		view.scaling_3d_scale = 2.0
		view.msaa_3d = Viewport.MSAA_4X
		get_window().size = Vector2i(3840, 2160)
	elif opt.mode != "0":
		Upscaler.quality = int(opt.quality)
		Upscaler.mode = int(opt.mode)
	print("active '", Upscaler.active(), "' reason '", Upscaler.reason() if opt.mode != "0" else "", "'")
	if opt.switch == "1":
		await _switch()
	elif opt.time == "1":
		await _time()
	elif opt.out != "":
		while frame < 120:
			if opt.toggle == "1" and frame < 80:
				Upscaler.mode = Upscaler.OFF if frame % 4 < 2 else Upscaler.FSR4
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(opt.out)
	if not hand:
		print("status ", Upscaler.status())
		print("done")
		get_tree().quit()


func _process(delta: float) -> void:
	frame += 1
	var t := Time.get_ticks_msec() / 1000.0 if hand else frame / 60.0 # the same movement in every saved run
	camera.position = Vector3(sin(t * 0.7) * 1.5, 1.7, 6.0 - fmod(t * 1.2, 10.0))
	camera.rotation.y = sin(t * 0.5) * 0.25
	for i: int in boxes.size():
		boxes[i].rotation = Vector3(t * 0.7 + i, t * 1.1 + i, 0.0)
	if hand:
		info.text = "1 off   2 FSR 4   3-7 quality\n%s   %d%%   %.1f ms" % [Upscaler.active() if Upscaler.mode else "off",
				roundi(get_viewport().scaling_3d_scale * 100.0), delta * 1000.0]


func _unhandled_key_input(event: InputEvent) -> void:
	var key := (event as InputEventKey).keycode
	if not event.is_pressed():
		return
	if key == KEY_ESCAPE:
		get_tree().quit()
	elif key == KEY_1 or key == KEY_2:
		Upscaler.mode = Upscaler.OFF if key == KEY_1 else Upscaler.FSR4
	elif key >= KEY_3 and key <= KEY_7:
		Upscaler.quality = (key - KEY_3) as int


func _wait(frames: int) -> void:
	for i: int in frames:
		await get_tree().process_frame


func _say(what: String) -> void:
	await _wait(40)
	var view := get_viewport()
	var state := Upscaler.status()
	var light := view.get_texture().get_image()
	light.resize(1, 1, Image.INTERPOLATE_LANCZOS)
	print("%-22s active '%s' mode %d scale %.2f msaa %d taa %s done %s failed %s brightness %.2f" % [what, Upscaler.active(),
			view.scaling_3d_mode, view.scaling_3d_scale, view.msaa_3d, view.use_taa, state.get("done", 0),
			state.get("failed", 0), light.get_pixel(0, 0).get_luminance()])


func _switch() -> void:
	var view := get_viewport()
	view.msaa_3d = Viewport.MSAA_4X
	view.scaling_3d_scale = 0.9
	Upscaler.changed.connect(func() -> void: print("  changed: '", Upscaler.active(), "'"))
	await _say("before")
	Upscaler.mode = Upscaler.FSR4
	await _say("on")
	for step: int in 5:
		Upscaler.quality = step
		await _say("quality %d" % step)
	Upscaler.sharpness = 1.0
	await _say("sharpest")
	Upscaler.mode = Upscaler.OFF
	await _say("off")
	for i: int in 6:
		Upscaler.mode = Upscaler.FSR4 if i % 2 == 0 else Upscaler.OFF
		await _wait(2)
	Upscaler.mode = Upscaler.FSR4
	await _say("quick changes, on")
	get_window().size = Vector2i(1280, 720)
	await _say("smaller window")
	get_window().size = Vector2i(1920, 1080)
	await _say("window back")
	view.disable_3d = true
	await _say("3D off")
	view.disable_3d = false
	await _say("3D on")
	world.compositor = Compositor.new()
	await _say("world has its own")
	print("  effects in it ", world.compositor.compositor_effects.size())
	camera.compositor = Compositor.new()
	await _say("camera has its own")
	print("  effects in world's ", world.compositor.compositor_effects.size(), ", camera's ", camera.compositor.compositor_effects.size())
	camera.compositor = null
	world.compositor = null
	await _say("neither")
	remove_child(world)
	await _say("no WorldEnvironment")
	add_child(world)
	get_tree().paused = true
	await _say("paused")
	get_tree().paused = false
	var second := SubViewport.new() # a small second screen of the same world, with the engine's FSR 2.2
	second.size = Vector2i(512, 512)
	second.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2
	second.scaling_3d_scale = 0.6
	second.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var eye := Camera3D.new()
	eye.position = Vector3(0, 2, 6)
	second.add_child(eye)
	add_child(second)
	await _say("second screen")
	Upscaler.mode = Upscaler.OFF
	await _say("off at the end")


func _time() -> void:
	var view := get_viewport()
	RenderingServer.viewport_set_measure_render_time(view.get_viewport_rid(), true)
	for run: Array in [[0, 0], [1, 0], [1, 1], [1, 2], [1, 3], [1, 4], [0, 0], [1, 1]]:
		Upscaler.quality = run[1]
		Upscaler.mode = run[0]
		await _wait(100)
		var all: Array[float] = []
		for i: int in 300:
			await get_tree().process_frame
			all.append(RenderingServer.viewport_get_measured_render_time_gpu(view.get_viewport_rid()))
		all.sort()
		print("mode %d quality %d '%s': %.2f ms on the card" % [run[0], run[1], Upscaler.active(), all[all.size() / 2]])


func _build() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = ProceduralSkyMaterial.new()
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.ssao_enabled = true
	env.ssil_enabled = true
	world.environment = env
	if opt.world == "1":
		add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.8, 0.7, 0.0)
	sun.shadow_enabled = true
	add_child(sun)
	add_child(camera)
	var layer := CanvasLayer.new()
	info.position = Vector2(30, 24)
	info.add_theme_font_size_override("font_size", 28)
	info.add_theme_constant_override("outline_size", 8)
	layer.add_child(info)
	add_child(layer)
	var checks := Image.create(512, 512, true, Image.FORMAT_RGB8)
	for y: int in 512:
		for x: int in 512:
			checks.set_pixel(x, y, Color(0.55, 0.5, 0.45) if (x / 32 + y / 32) % 2 else Color(0.25, 0.24, 0.23))
	checks.generate_mipmaps()
	_box(Vector3(0, -0.05, -10), Vector3(40, 0.1, 50), Color.WHITE, checks)
	var leaf := Image.create(128, 128, true, Image.FORMAT_RGBA8)
	for y: int in 128:
		for x: int in 128:
			var p := Vector2(x % 32 - 16, y % 32 - 16)
			leaf.set_pixel(x, y, Color(0.2, 0.45, 0.12, 1.0 if absf(p.x) * 2.2 + absf(p.y) < 15.0 else 0.0))
	leaf.generate_mipmaps()
	for i: int in 24:
		var side := -1.0 if i % 2 else 1.0
		_box(Vector3(side * 3.0, 1.5, 4.0 - i * 1.3), Vector3(0.03, 3.0, 0.03), Color(0.15, 0.15, 0.17))
		_box(Vector3(side * 3.0, 2.2 + 0.1 * (i % 5), -8.0), Vector3(0.012, 0.012, 26.0), Color(0.8, 0.7, 0.3))
		boxes.append(_box(Vector3(side * (1.6 + i % 3), 1.0 + i % 2, 2.0 - i * 1.4), Vector3.ONE * 0.5,
				Color.from_hsv(i / 24.0, 0.6, 0.8)))
		var plant := _box(Vector3(side * 4.2, 1.2, 3.0 - i * 1.3), Vector3(1.6, 2.4, 0.01), Color.WHITE, leaf)
		plant.rotation.y = i * 0.7


func _box(at: Vector3, size: Vector3, color: Color, picture: Image = null) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	if picture != null:
		material.albedo_texture = ImageTexture.create_from_image(picture)
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		material.uv1_scale = Vector3(30, 30, 30) if picture.get_format() == Image.FORMAT_RGB8 else Vector3(3, 2, 1)
		if picture.detect_alpha() != Image.ALPHA_NONE:
			material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			material.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh.material = material
	node.mesh = mesh
	node.position = at
	add_child(node)
	return node
