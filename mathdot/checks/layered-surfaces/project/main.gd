extends Node3D
# Five balls on a cobbled yard, each with something on it: water on stone, varnish on wood, dust on glaze,
# gold leaf on red clay, and gold leaf under varnish. Puddles lie on the ground. cyc.py builds the same scene.
# out=FILE frames=N look=none|before|now|shader gi=0|1 traced=0|1 cam=all|floor|BALL only=1 (no walls, no floor)

var arg := {"out": "", "frames": "8", "look": "now", "gi": "0", "traced": "0", "ssr": "0", "cam": "all", "lamp": "sun", "time": "0", "msaa": "0", "move": "0"}
const BALLS := ["water", "varnish", "dust", "leaf", "gilded"]
const GOLD := Color(1.0, 0.9, 0.62) # As on the screen: 1.0, 0.79, 0.34 in light.

func tex(file: String, color := false) -> Texture2D:
	var image := Image.load_from_file(ProjectSettings.globalize_path("res://tex/" + file + ".png"))
	image.convert(Image.FORMAT_RGBA8)
	image.generate_mipmaps("normal" in file)
	return ImageTexture.create_from_image(image)

func linear(r: float, g: float, b: float) -> Color:
	return Color(r, g, b).linear_to_srgb()

func base(color, normal, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	if color is String:
		m.albedo_texture = tex(color, true)
	else:
		m.albedo_color = color
	if normal != "":
		m.normal_enabled = true
		m.normal_texture = tex(normal)
	m.roughness = rough
	return m

func film(m: StandardMaterial3D, ior: float, rough: float, color: Color) -> void:
	if arg.look == "before":
		# The closest that one material could get: clear coat.
		m.clearcoat_enabled = true
		m.clearcoat = 0.5 if ior < 1.4 else 1.0
		m.clearcoat_roughness = rough * rough * 10.0
		return
	m.set("film_enabled", true)
	m.set("film_ior", ior)
	m.set("film_roughness", rough)
	m.set("film_color", color)

func leaf(m: StandardMaterial3D) -> void:
	if arg.look == "before":
		# Metal where the leaf is, all in one set of textures.
		var mask := Image.load_from_file(ProjectSettings.globalize_path("res://tex/leaf.png"))
		mask.convert(Image.FORMAT_RGB8)
		var color := mask.duplicate()
		var rough := mask.duplicate()
		for y in mask.get_height():
			for x in mask.get_width():
				var l := mask.get_pixel(x, y).r
				color.set_pixel(x, y, m.albedo_color.srgb_to_linear().lerp(GOLD.srgb_to_linear(), l).linear_to_srgb())
				rough.set_pixel(x, y, Color.WHITE * lerpf(m.roughness, 0.3, l))
		for i in [mask, color, rough]:
			i.generate_mipmaps()
		m.albedo_color = Color.WHITE
		m.albedo_texture = ImageTexture.create_from_image(color)
		m.metallic = 1.0
		m.metallic_texture = ImageTexture.create_from_image(mask)
		m.roughness = 1.0
		m.roughness_texture = ImageTexture.create_from_image(rough)
		return
	m.set("leaf_enabled", true)
	m.set("leaf_color", GOLD)
	m.set("leaf_roughness", 0.3)
	m.set("leaf_texture", tex("leaf"))

func dust(m: StandardMaterial3D, density: float) -> void:
	var color := linear(0.6, 0.52, 0.4)
	if arg.look == "before":
		var part := 1.0 - exp(-1.5 * density)
		m.albedo_color = m.albedo_color.srgb_to_linear().lerp(color.srgb_to_linear(), part).linear_to_srgb()
		m.roughness = lerpf(m.roughness, 1.0, part)
		return
	m.set("dust_enabled", true)
	m.set("dust_density", density)
	m.set("dust_color", color)

func ball_material(what: String) -> StandardMaterial3D:
	var m: StandardMaterial3D
	var bare: bool = arg.look == "none"
	match what:
		"water":
			m = base("stone_color", "stone_normal", 0.7)
			if not bare:
				film(m, 1.333, 0.03, Color.WHITE)
		"varnish":
			m = base("wood_color", "wood_normal", 0.5)
			if not bare:
				film(m, 1.5, 0.1, linear(0.9, 0.7, 0.42))
		"dust":
			m = base(linear(0.04, 0.06, 0.14), "", 0.12)
			if not bare:
				dust(m, 0.25)
		"leaf", "gilded":
			m = base(linear(0.33, 0.07, 0.04), "", 0.8)
			if not bare:
				leaf(m)
				if what == "gilded":
					film(m, 1.5, 0.05, linear(0.97, 0.85, 0.6))
	if m.albedo_texture or not bare:
		m.uv1_scale = Vector3(2, 1, 1)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

func add(mesh: Mesh, at: Vector3, m: Material) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = m
	n.position = at
	n.gi_mode = GeometryInstance3D.GI_MODE_STATIC
	add_child(n)
	return n

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		arg[kv[0]] = kv[1]
	get_viewport().msaa_3d = int(arg.msaa) as Viewport.MSAA

	var plane := PlaneMesh.new()
	plane.size = Vector2(12, 8)
	var ground := base("cobble_color", "cobble_normal", 0.75)
	ground.uv1_scale = Vector3(6, 4, 1)
	ground.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if arg.look == "glass":
		ground.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		ground.albedo_color.a = 0.8
	if arg.look != "none":
		film(ground, 1.333, 0.03, Color.WHITE)
		if arg.look == "before":
			ground.clearcoat_texture = tex("puddle")
		else:
			ground.set("film_texture", mask_only("puddle"))
	if arg.look == "shader":
		var own := ShaderMaterial.new()
		own.shader = load("res://puddle.gdshader")
		own.set_shader_parameter("color_texture", ground.albedo_texture)
		own.set_shader_parameter("normal_texture", ground.normal_texture)
		own.set_shader_parameter("puddle_texture", tex("puddle"))
		plane.size = Vector2(4, 4)
		add(plane, Vector3(0.3, 0.01, 1.2), own)
		plane = plane.duplicate()
		plane.size = Vector2(12, 8)
	add(plane, Vector3.ZERO, ground)

	var wall := PlaneMesh.new()
	wall.size = Vector2(12, 4)
	wall.orientation = PlaneMesh.FACE_Z
	add(wall, Vector3(0, 2, -2.4), base(linear(0.5, 0.3, 0.2), "", 0.9))

	var sphere := SphereMesh.new()
	sphere.radius = 0.55
	sphere.height = 1.1
	sphere.radial_segments = 128
	sphere.rings = 64
	for i in BALLS.size():
		add(sphere, Vector3((i - 2) * 1.35, 0.55, -0.7), ball_material(BALLS[i]))

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -38, 0)
	sun.light_energy = 1.6
	sun.light_color = linear(1.0, 0.86, 0.68)
	sun.light_angular_distance = 3.0
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 14.0
	sun.visible = arg.lamp == "sun"
	add_child(sun)
	if arg.lamp == "area":
		var panel := AreaLight3D.new()
		panel.area_size = Vector2(1.6, 1.6)
		panel.light_energy = 2.0
		panel.area_range = 30.0
		panel.area_attenuation = 2.0
		panel.area_normalize_energy = false
		panel.shadow_enabled = true
		add_child(panel)
		panel.look_at_from_position(Vector3(-1.5, 2.6, 2.0), Vector3(0, 0.4, -0.7))
	elif arg.lamp == "omni":
		for i in 3:
			var lamp: Light3D = SpotLight3D.new() if i == 1 else OmniLight3D.new()
			lamp.position = Vector3(i * 2.2 - 2.4, 1.9, 0.6)
			if i == 1:
				lamp.rotation_degrees.x = -70
				lamp.set("spot_range", 6.0)
				lamp.set("spot_angle", 50.0)
			else:
				lamp.set("omni_range", 6.0)
			lamp.light_energy = 3.0
			lamp.light_size = 0.06
			lamp.light_color = linear(1.0, 0.6, 0.3)
			lamp.shadow_enabled = true
			add_child(lamp)

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.radiance_size = Sky.RADIANCE_SIZE_256
	env.sky.process_mode = Sky.PROCESS_MODE_QUALITY
	var code := Shader.new()
	code.code = "shader_type sky;\nvoid sky() { float y = EYEDIR.y; COLOR = y > 0.0 ? mix(vec3(0.62, 0.72, 0.9), vec3(0.16, 0.3, 0.68), sqrt(y)) : vec3(0.24, 0.2, 0.16); }"
	env.sky.sky_material = ShaderMaterial.new()
	env.sky.sky_material.shader = code
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	if arg.lamp != "sun":
		env.background_energy_multiplier = 0.03
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.ssao_enabled = arg.gi == "0"
	env.sdfgi_enabled = arg.gi == "1"
	env.sdfgi_use_occlusion = false
	env.sdfgi_cascades = 4
	env.sdfgi_min_cell_size = 0.1
	env.ssr_enabled = arg.ssr == "1"
	env.ssr_max_steps = 128
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var cam := Camera3D.new()
	add_child(cam)
	cam.fov = 36
	cam.position = Vector3(0, 1.75, 5.2)
	cam.look_at(Vector3(0, 0.42, -0.7))
	if arg.cam in BALLS:
		var x := (BALLS.find(arg.cam) - 2) * 1.35
		cam.position = Vector3(x, 1.1, 2.0)
		cam.look_at(Vector3(x, 0.5, -0.7))
	elif arg.cam == "floor":
		cam.position = Vector3(0.4, 0.8, 3.2)
		cam.look_at(Vector3(0.2, 0.0, 0.2))
	cam.current = true

	for i in int(arg.frames):
		if arg.move == "1":
			cam.position.x += 0.02
		await RenderingServer.frame_post_draw
	if int(arg.time) > 0:
		var rid := get_viewport().get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(rid, true)
		var all: Array[float] = []
		for i in int(arg.time) + 5:
			await RenderingServer.frame_post_draw
			if i >= 5:
				all.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
		all.sort()
		print("TIME ", all[all.size() / 2], " ms")
	if arg.out != "":
		get_viewport().get_texture().get_image().save_png(arg.out)
	get_tree().quit()

# The film's texture holds its cover in red and its roughness in green.
func mask_only(file: String) -> Texture2D:
	var image := Image.load_from_file(ProjectSettings.globalize_path("res://tex/" + file + ".png"))
	image.convert(Image.FORMAT_RGB8)
	for y in image.get_height():
		for x in image.get_width():
			image.set_pixel(x, y, Color(image.get_pixel(x, y).r, 1, 1))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
