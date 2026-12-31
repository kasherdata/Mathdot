extends SceneTree
## Measures how bright a white, SDFGI-lit panel gets under a constant sky while the sky's energy changes.
## Run in a project of its own with the Forward+ renderer (not headless):
##   godot --path <project> --script sky_energy.gd           starts with a dark sky
##   godot --path <project> --script sky_energy.gd -- light  starts with a lit sky
## With `mathdot_correct_sky_energy` on, every "ratio" must be close to 1.

var energies: Array[float] = [0.0, 1.0, 0.25, 0.5, 2.0, 1.0]
const FRAMES := 90


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	if "light" in OS.get_cmdline_user_args():
		energies[0] = 0.5 # Starts lit, so the default shows the squared energy instead of black.
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	root.use_hdr_2d = true # Keeps the picture linear, so values above 1 are kept too.
	var shader := Shader.new()
	shader.code = "shader_type sky; void sky() { COLOR = vec3(0.4); }"
	var sky_material := ShaderMaterial.new()
	sky_material.shader = shader
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = Sky.new()
	environment.sky.sky_material = sky_material
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	environment.sdfgi_enabled = true
	environment.sdfgi_bounce_feedback = 0.0
	environment.sdfgi_energy = 1.0
	var world := WorldEnvironment.new()
	world.environment = environment
	root.add_child(world)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color.WHITE
	material.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	var panel := MeshInstance3D.new()
	panel.mesh = QuadMesh.new()
	panel.mesh.size = Vector2(3, 3)
	panel.material_override = material
	panel.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	root.add_child(panel)
	var camera := Camera3D.new()
	camera.position = Vector3(0, 0, 3)
	root.add_child(camera)
	camera.make_current()
	var values: Array[float] = []
	for energy in energies:
		environment.background_energy_multiplier = energy
		for i in FRAMES:
			await process_frame
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		values.append(image.get_pixel(image.get_width() / 2, image.get_height() / 2).g)
	var unit := values[energies.rfind(1.0)]
	for i in energies.size():
		var ratio := values[i] / (unit * energies[i]) if energies[i] > 0.0 and unit > 0.0 else -1.0
		print("SKY energy=%.2f value=%.5f ratio=%.4f" % [energies[i], values[i], ratio])
	print("SKY driver=%s format=%d" % [RenderingServer.get_current_rendering_driver_name(), root.get_texture().get_image().get_format()])
	quit()
