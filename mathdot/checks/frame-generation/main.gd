extends Node3D
## Test place: a camera that runs along a street of posts, turning boxes, thin leaves, a floating label and an interface.
## After "--": fg=0|1 vsync=0|1 cap=FPS load=N seconds=N shots=N out=FOLDER taa=0|1 scale=0.67 toggle=0|1 resize=0|1 menu=0|1 step=SECONDS (the same movement in every run; saves pictures at 3 s)

var opt := {"fg": "1", "vsync": "0", "cap": "0", "load": "0", "seconds": "8", "shots": "0", "out": "", "taa": "1",
		"scale": "1.0", "toggle": "0", "resize": "0", "ui": "1", "step": "0", "menu": "0", "older": "0", "full": "0"}
var camera := Camera3D.new()
var boxes: Array[MeshInstance3D] = []
var world := WorldEnvironment.new()
var label := Label.new()
var floating := Label.new()
var time := 0.0
var measuring := false


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		opt[arg.get_slice("=", 0)] = arg.substr(arg.find("=") + 1)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if opt.vsync == "1" else DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = int(opt.cap)
	if opt.full != "0": # 1: as most games' "borderless", 2: exclusive
		get_window().mode = Window.MODE_FULLSCREEN if opt.full == "1" else Window.MODE_EXCLUSIVE_FULLSCREEN
	_build()
	var view := get_viewport()
	view.use_taa = opt.taa == "1"
	view.scaling_3d_scale = float(opt.scale)
	if opt.fg == "1":
		print("available: ", FrameGeneration.available(), " ", FrameGeneration.reason())
		FrameGeneration.bridge().call("command", "older=" + String(opt.older))
		print("on: ", FrameGeneration.use(view))
		FrameGeneration.give_to(world)
	if float(opt.step) > 0.0:
		while time < 3.0 - 0.5 * float(opt.step):
			await get_tree().process_frame
		if opt.fg == "1":
			FrameGeneration.bridge().call("command", "shots=4:%s" % opt.out)
		while time < 3.6:
			await get_tree().process_frame
		if opt.fg == "1":
			FrameGeneration.bridge().call("command", "flush")
			print("status ", FrameGeneration.status())
		print("done")
		get_tree().quit()
		return
	await get_tree().create_timer(2.0, true, false, true).timeout
	var bridge := FrameGeneration.bridge()
	if bridge == null and FrameGeneration.available(): # only to keep times without frame generation
		bridge = FrameGeneration.bridge()
	if bridge != null:
		bridge.call("command", "log=1")
	measuring = true
	if int(opt.shots) > 0 and bridge != null:
		bridge.call("command", "shots=%s:%s" % [opt.shots, opt.out])
	var first := Engine.get_frames_drawn()
	var began := Time.get_ticks_usec()
	var parts := 6 if opt.toggle == "1" or opt.resize == "1" or opt.menu == "1" else 1
	for i: int in parts:
		await get_tree().create_timer(float(opt.seconds) / parts, true, false, true).timeout
		if opt.toggle == "1":
			print("switch ", i, " -> ", FrameGeneration.use(view, i % 2 == 1), " ", FrameGeneration.status())
		if opt.menu == "1": # a screen without 3D, and back
			view.disable_3d = i % 2 == 0
			print("3D off ", view.disable_3d, " ", FrameGeneration.status())
		if opt.resize == "1":
			get_window().borderless = false
			get_window().size = Vector2i(1280, 720) if i % 2 == 0 else Vector2i(1600, 900)
			await get_tree().create_timer(0.3, true, false, true).timeout
			print("size ", get_window().size, " ", FrameGeneration.status())
	var spent := (Time.get_ticks_usec() - began) / 1000000.0
	print("real FPS %.1f" % ((Engine.get_frames_drawn() - first) / spent))
	if bridge != null:
		bridge.call("command", "flush")
		var ticks := String(bridge.call("command", "log=0"))
		if opt.out != "":
			var file := FileAccess.open(opt.out + "/ticks.txt", FileAccess.WRITE)
			file.store_string(ticks)
			file.close()
	print("status ", FrameGeneration.status())
	print("done")
	get_tree().quit()


func _process(delta: float) -> void:
	time += delta if float(opt.step) == 0.0 else float(opt.step)
	if opt.fg == "0" and time > 2.97 and time < 3.13 and float(opt.step) > 0.0:
		_save_true("%s/true_%04d.png" % [opt.out, roundi(time * 1000.0)])
	camera.position = Vector3(sin(time * 0.7) * 1.5, 2.0, -time * 5.0)
	camera.rotation = Vector3(-0.12, sin(time * 0.9) * 0.35, 0.0)
	for i: int in boxes.size():
		boxes[i].rotation.y = time * (1.0 + i % 3)
		boxes[i].position.y = 1.2 + sin(time * 3.0 + i) * 0.6
	label.text = "Health 742 / 900     Gold 1,284     FPS %d" % Engine.get_frames_per_second()
	var ahead := camera.position + Vector3(1.0, -0.2, -7.0)
	floating.position = camera.unproject_position(ahead) if not camera.is_position_behind(ahead) else Vector2.ZERO


func _save_true(file: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(file)


func _build() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = ProceduralSkyMaterial.new()
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.ssao_enabled = int(opt.load) > 0
	env.sdfgi_enabled = int(opt.load) > 1
	env.volumetric_fog_enabled = int(opt.load) > 2
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.6, 0.0)
	sun.shadow_enabled = true
	add_child(sun)
	add_child(camera)
	var pattern := NoiseTexture2D.new()
	pattern.seamless = true
	pattern.noise = FastNoiseLite.new()
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(60, 400)
	ground.mesh = plane
	ground.position.z = -150
	var stone := StandardMaterial3D.new()
	stone.albedo_texture = pattern
	stone.uv1_scale = Vector3(12, 80, 1)
	ground.material_override = stone
	add_child(ground)
	var image := Image.create(64, 64, true, Image.FORMAT_RGBA8)
	for y: int in 64:
		for x: int in 64:
			var leaf := absf(sin(x * 0.4) * 20.0) > absf(y - 32.0)
			image.set_pixel(x, y, Color(0.2, 0.5 + y * 0.005, 0.15, 1.0 if leaf else 0.0))
	image.generate_mipmaps()
	var leaves := StandardMaterial3D.new()
	leaves.albedo_texture = ImageTexture.create_from_image(image)
	leaves.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	leaves.cull_mode = BaseMaterial3D.CULL_DISABLED
	for i: int in 50:
		for side: int in [-1, 1]:
			var post := MeshInstance3D.new()
			var shape := CylinderMesh.new()
			shape.top_radius = 0.06
			shape.bottom_radius = 0.06
			shape.height = 4.0
			post.mesh = shape
			post.position = Vector3(side * 4.0, 2.0, -i * 3.0)
			add_child(post)
			var bush := MeshInstance3D.new()
			bush.mesh = QuadMesh.new()
			(bush.mesh as QuadMesh).size = Vector2(2, 2)
			bush.material_override = leaves
			bush.position = Vector3(side * 5.5, 1.0, -i * 3.0 - 1.5)
			add_child(bush)
		if i % 2 == 0:
			var box := MeshInstance3D.new()
			box.mesh = BoxMesh.new()
			var paint := StandardMaterial3D.new()
			paint.albedo_color = Color.from_hsv(i * 0.07, 0.7, 0.9)
			box.material_override = paint
			box.position = Vector3(sin(i * 1.7) * 2.5, 1.2, -i * 3.0 - 6.0)
			add_child(box)
			boxes.append(box)
	if opt.ui != "1":
		return
	var layer := CanvasLayer.new()
	add_child(layer)
	var bar := ColorRect.new()
	bar.color = Color(0.7, 0.1, 0.1, 0.8)
	bar.position = Vector2(60, 980)
	bar.size = Vector2(500, 26)
	layer.add_child(bar)
	label.position = Vector2(60, 1010)
	label.add_theme_font_size_override("font_size", 28)
	layer.add_child(label)
	var middle := Label.new()
	middle.text = "Thin text over the moving street: Il1 | /\\ ##"
	middle.position = Vector2(700, 520)
	middle.add_theme_font_size_override("font_size", 22)
	layer.add_child(middle)
	floating.text = "A name above a head"
	layer.add_child(floating)
