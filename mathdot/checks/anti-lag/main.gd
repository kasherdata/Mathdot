extends Node3D
## The ring follows the mouse. The further it stays behind the mouse pointer, the longer the way from input to picture.
## A: switched on or off   V: VSync   L: work for the graphics card   Escape: end
## After "--": seconds=N ends by itself after N seconds and switches it on after half of them.

var device := RenderingServer.get_rendering_device()
var ring := Control.new()
var help := Label.new()
var boxes := Node3D.new()
var end_after := 0.0
var time := 0.0


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("seconds="):
			end_after = float(arg.trim_prefix("seconds="))
	get_window().mode = Window.MODE_FULLSCREEN
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = ProceduralSkyMaterial.new()
	env.ssao_enabled = true
	env.ssil_enabled = true
	env.volumetric_fog_enabled = true
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.6, 0.0)
	sun.shadow_enabled = true
	add_child(sun)
	var camera := Camera3D.new()
	camera.position = Vector3(0, 3, 9)
	camera.rotation.x = -0.25
	add_child(camera)
	add_child(boxes)
	for i: int in 60:
		var box := MeshInstance3D.new()
		box.mesh = BoxMesh.new()
		box.position = Vector3(i % 10 - 4.5, 0.0, -float(i / 10)) * 1.6
		boxes.add_child(box)
	get_viewport().scaling_3d_scale = 2.0
	var layer := CanvasLayer.new()
	add_child(layer)
	help.position = Vector2(60, 40)
	help.add_theme_font_size_override("font_size", 28)
	help.add_theme_constant_override("outline_size", 8)
	layer.add_child(help)
	ring.draw.connect(func() -> void: ring.draw_arc(Vector2.ZERO, 40.0, 0.0, TAU, 48, Color.ORANGE_RED, 5.0, true))
	layer.add_child(ring)


func _input(event: InputEvent) -> void:
	if not (event is InputEventKey) or not event.pressed or event.echo:
		return
	match (event as InputEventKey).keycode:
		KEY_A:
			device.low_latency_set_enabled(not device.low_latency_is_enabled())
		KEY_V:
			var on := DisplayServer.window_get_vsync_mode() != DisplayServer.VSYNC_DISABLED
			DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED if on else DisplayServer.VSYNC_ENABLED)
		KEY_L:
			get_viewport().scaling_3d_scale = {2.0: 0.5, 0.5: 1.0}.get(get_viewport().scaling_3d_scale, 2.0)
		KEY_ESCAPE:
			get_tree().quit()


func _process(delta: float) -> void:
	time += delta
	ring.position = get_viewport().get_mouse_position()
	boxes.rotation.y = sin(time) * 0.3
	var name_of_it := device.low_latency_get_name() if device != null else ""
	help.text = "%s: %s\n%d FPS\n\nA: on / off     V: VSync (%s)     L: work for the graphics card     Esc: end" % [
			name_of_it if name_of_it != "" else "No way to shorten the delay on this card",
			"ON" if device != null and device.low_latency_is_enabled() else "OFF", Engine.get_frames_per_second(),
			"off" if DisplayServer.window_get_vsync_mode() == DisplayServer.VSYNC_DISABLED else "on"]
	if end_after > 0.0:
		if time > end_after * 0.5 and device != null and not device.low_latency_is_enabled():
			print(help.text)
			device.low_latency_set_enabled(true)
		if time > end_after:
			print(help.text)
			end_after = 0.0
			get_tree().quit()
