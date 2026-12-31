extends SceneTree
## Requires an actual graphical renderer. Refuses the dummy/headless renderer.
## Saves images for visual inspection; the numeric invariant is only default-off.
## The enabled comparison is evidence of an effect, not an optical accuracy test.

const F0 := Color(0.529, 0.513, 0.494)
const F82 := Color(0.572, 0.567, 0.584)
var viewport: SubViewport
var material: StandardMaterial3D
var environment: Environment
var light: Light3D
var output_dir: String

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	if DisplayServer.get_name() == "headless" or not ClassDB.class_has_method("BaseMaterial3D", "set_metallic_f82_color"):
		push_error("Requires a graphical Mathdot F82 build; no dummy renderer results accepted.")
		quit(2)
		return
	output_dir = OS.get_environment("MATHDOT_F82_OUTPUT")
	if output_dir.is_empty():
		output_dir = "user://f82-probe"
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(output_dir))
	viewport = SubViewport.new()
	viewport.size = Vector2i(480, 320)
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var camera := Camera3D.new()
	camera.position = Vector3(0, 0, 3.2)
	camera.current = true
	viewport.add_child(camera)
	environment = Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.025, 0.025, 0.025)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var world := WorldEnvironment.new()
	world.environment = environment
	viewport.add_child(world)
	var mesh_instance := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = 0.85
	sphere.height = 1.7
	sphere.radial_segments = 128
	sphere.rings = 64
	mesh_instance.mesh = sphere
	material = StandardMaterial3D.new()
	material.albedo_color = F0.linear_to_srgb()
	material.metallic = 1.0
	mesh_instance.material_override = material
	viewport.add_child(mesh_instance)
	var image := Image.create_empty(128, 64, false, Image.FORMAT_RGBAF)
	image.fill(Color(0.5, 0.5, 0.5))
	var sky_material := PanoramaSkyMaterial.new()
	sky_material.panorama = ImageTexture.create_from_image(image)
	var sky := Sky.new()
	sky.sky_material = sky_material
	environment.sky = sky
	var failures := 0
	var mode := RenderingServer.get_current_rendering_method()
	print("Rendering method: ", mode, ", driver: ", RenderingServer.get_current_rendering_driver_name())
	for kind: String in ["directional", "omni", "spot", "area", "environment"]:
		_set_light(kind)
		for roughness: float in [0.15, 0.65]:
			material.roughness = roughness
			material.set("metallic_f82_enabled", false)
			material.set("metallic_f82_color", Color.WHITE)
			var old: Image = await _capture()
			material.set("metallic_f82_color", F82.linear_to_srgb())
			var disabled: Image = await _capture()
			material.set("metallic_f82_enabled", true)
			var corrected: Image = await _capture()
			if old == null or disabled == null or corrected == null or old.is_empty() or disabled.is_empty() or corrected.is_empty():
				push_error("Renderer did not return valid images")
				quit(3)
				return
			var comparison := _difference(old, disabled)
			var effect := _difference(old, corrected)
			var prefix := output_dir.path_join("%s_%s_%.2f" % [mode, kind, roughness])
			old.save_png(prefix + "_off.png")
			disabled.save_png(prefix + "_off_changed_edge.png")
			corrected.save_png(prefix + "_on.png")
			print("%s roughness %.2f: default-off max RGB %.8f, changed RGB pixels %d; enabled max RGB %.8f, changed RGB pixels %d" % [kind, roughness, comparison.x, comparison.y, effect.x, effect.y])
			if comparison.x > 1.0 / 255.0 or effect.y == 0:
				failures += 1
	print("Probe failures: ", failures, ". PNGs saved to ", output_dir)
	quit(1 if failures else 0)

func _set_light(kind: String) -> void:
	if is_instance_valid(light):
		light.free()
		light = null
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	match kind:
		"directional":
			light = DirectionalLight3D.new()
		"omni":
			var omni := OmniLight3D.new()
			omni.omni_range = 10.0
			light = omni
		"spot":
			var spot := SpotLight3D.new()
			spot.spot_range = 10.0
			spot.spot_angle = 70.0
			light = spot
		"area":
			var area := AreaLight3D.new()
			area.area_range = 10.0
			area.area_size = Vector2(1.2, 0.8)
			light = area
		"environment":
			environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
			return
	light.light_color = Color.WHITE
	light.light_energy = 2.0
	light.shadow_enabled = false
	light.position = Vector3(2.0, 1.0, -1.0)
	viewport.add_child(light)
	light.look_at(Vector3.ZERO)

func _capture() -> Image:
	# Allow material and sky updates and shader compilation to settle.
	for frame: int in range(12):
		await process_frame
	await RenderingServer.frame_post_draw
	return viewport.get_texture().get_image()

func _difference(a: Image, b: Image) -> Vector2:
	var changed := 0
	var maximum := 0.0
	for y: int in range(a.get_height()):
		for x: int in range(a.get_width()):
			var rgb_a := a.get_pixel(x, y)
			var rgb_b := b.get_pixel(x, y)
			var difference := maxf(absf(rgb_a.r - rgb_b.r), maxf(absf(rgb_a.g - rgb_b.g), absf(rgb_a.b - rgb_b.b)))
			maximum = maxf(maximum, difference)
			if difference > 0.0:
				changed += 1
	return Vector2(maximum, changed)
