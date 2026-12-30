extends Node3D
# Does auto exposure see the whole picture? A gray picture with one bright strip,
# once along each edge. The gray should come out the same every time.
# godot --path . --fixed-fps 30 --resolution 1920x1080

func _ready() -> void:
	var cam := Camera3D.new()
	add_child(cam)
	var ca := CameraAttributesPractical.new()
	ca.auto_exposure_enabled = true
	ca.auto_exposure_speed = 30.0 # with --fixed-fps 30, there at once
	ca.auto_exposure_min_sensitivity = 0.0
	ca.auto_exposure_max_sensitivity = 100000.0
	ca.auto_exposure_scale = 0.1
	cam.attributes = ca
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sh := Shader.new()
	sh.code = "shader_type spatial; render_mode unshaded, cull_disabled, depth_test_disabled; uniform int side; void vertex() { POSITION = vec4(VERTEX.xy * 2.0, 0.5, 1.0); } void fragment() { float d = side == 0 ? SCREEN_UV.x : side == 1 ? SCREEN_UV.y : side == 2 ? 1.0 - SCREEN_UV.x : 1.0 - SCREEN_UV.y; ALBEDO = vec3(side < 4 && d < 0.12 ? 1.0 : 0.05); }"
	var m := ShaderMaterial.new()
	m.shader = sh
	var q := MeshInstance3D.new()
	q.mesh = QuadMesh.new()
	q.material_override = m
	q.extra_cull_margin = 1000.0
	q.position.z = -1.0
	add_child(q)
	for side in 5:
		m.set_shader_parameter("side", side)
		for i in 8:
			await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		var c := img.get_pixel(img.get_width() / 2, img.get_height() / 2).srgb_to_linear()
		print("STRIP ", ["left", "top", "right", "bottom", "none"][side], ": gray in the middle ", snappedf(c.g, 0.0001))
	get_tree().quit()
