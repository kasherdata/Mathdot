extends Node3D
## Cobbles lit by a low sun, with the shader piece deep_relief. Arguments after "--":
##   piece=file      a text file with the shader piece; without it, the one in the engine
##   cam=play|mid|near      the game's camera, 14 m away, half way, or right above the stones
##   sun=25          height of the sun in degrees
##   show=light      only the shadows; show=none: as if the light met no stones, to see what the shadows cost
##   size=960x540
##   out=file        raw half floats, linear, RGBA
##   time=600        instead, measure that many frames and print the graphics time

const TILE := 2.0
const DEPTH := 0.015 # In units of UV: 3 cm.
var args := {"piece": "", "cam": "play", "sun": "25", "show": "", "out": "", "time": "0", "size": "960x540"}
var _view := SubViewport.new()


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		if parts.size() == 2:
			args[parts[0]] = parts[1]
	_view.size = Vector2i(int(args.size.get_slice("x", 0)), int(args.size.get_slice("x", 1)))
	_view.use_hdr_2d = true
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_view)
	_build()
	if int(args.time) > 0:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(_view.get_viewport_rid(), true)
		var times: Array[float] = []
		for i in int(args.time) + int(args.time) / 4:
			await RenderingServer.frame_post_draw
			if i >= int(args.time) / 4:
				times.append(RenderingServer.viewport_get_measured_render_time_gpu(_view.get_viewport_rid()))
		times.sort()
		print("gpu_ms median %.4f" % times[times.size() / 2])
		get_tree().quit()
		return
	for i in 3:
		await RenderingServer.frame_post_draw
	var image := _view.get_texture().get_image()
	image.convert(Image.FORMAT_RGBAH)
	FileAccess.open(args.out, FileAccess.WRITE).store_buffer(image.get_data())
	get_tree().quit()


func _map(name: String, format: Image.Format) -> ImageTexture:
	var data := FileAccess.get_file_as_bytes("res://out/%s.raw" % name)
	var size := int(sqrt(data.size() / 4.0))
	var image := Image.create_from_data(size, size, false, format, data)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func _build() -> void:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.55, 0.65, 0.85)
	environment.ambient_light_energy = 0.0 if args.show == "light" else 0.35
	var world := WorldEnvironment.new()
	world.environment = environment
	_view.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-float(args.sun), 55, 0)
	sun.light_color = Color.WHITE if args.show == "light" else Color(1, 0.9, 0.75)
	sun.light_energy = 1.0 if args.show == "light" else 3.0
	_view.add_child(sun)

	var piece: String = FileAccess.get_file_as_string(args.piece) if args.piece else MathdotShaders.get_include("deep_relief").code
	var shader := Shader.new()
	shader.code = "\n".join([
		"shader_type spatial;",
		"uniform sampler2D heights : filter_linear_mipmap, repeat_enable;",
		"uniform sampler2D colors : source_color, filter_linear_mipmap_anisotropic, repeat_enable;",
		"uniform sampler2D normals : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;",
		piece,
		"varying vec3 hit; varying vec3 tangent; varying vec3 binormal; varying vec3 up;",
		"void fragment() {",
		"	vec3 to_eye = normalize(vec3(dot(VIEW, TANGENT), -dot(VIEW, BINORMAL), dot(VIEW, NORMAL)));",
		"	hit = mathdot_relief(heights, UV, to_eye, %f);" % DEPTH,
		"	tangent = TANGENT; binormal = BINORMAL; up = NORMAL;",
		"	ALBEDO = textureGrad(colors, hit.xy, dFdx(UV), dFdy(UV)).rgb;",
		"	NORMAL_MAP = textureGrad(normals, hit.xy, dFdx(UV), dFdy(UV)).xyz;",
		"	ROUGHNESS = 0.9;",
		"}",
		"void light() {",
		"	vec3 to_light = normalize(vec3(dot(LIGHT, tangent), -dot(LIGHT, binormal), dot(LIGHT, up)));",
		"	float lit = 1.0;" if args.show == "none" else "	float lit = mathdot_relief_light(heights, hit, to_light, %f);" % DEPTH,
		"	DIFFUSE_LIGHT += vec3(lit);" if args.show == "light" else "	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * lit * max(dot(NORMAL, LIGHT), 0.0) / PI;",
		"}",
	])
	if args.show == "light":
		shader.code = shader.code.replace("ALBEDO = textureGrad(colors, hit.xy, dFdx(UV), dFdy(UV)).rgb;", "ALBEDO = vec3(1.0);")
	var material := ShaderMaterial.new()
	material.shader = shader
	material.set_shader_parameter("heights", _map("heights", Image.FORMAT_RF))
	material.set_shader_parameter("colors", _map("colors", Image.FORMAT_RGBA8))
	material.set_shader_parameter("normals", _map("normals", Image.FORMAT_RGBA8))
	var plane := PlaneMesh.new()
	plane.size = Vector2(60, 60)
	var arrays := plane.get_mesh_arrays()
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	for i in uvs.size():
		uvs[i] *= 60.0 / TILE
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var ground := MeshInstance3D.new()
	ground.mesh = mesh
	ground.material_override = material
	_view.add_child(ground)

	# 40 degrees over 1080 pixels, as in the game. The picture shows a part of it, pixel for pixel.
	var camera := Camera3D.new()
	_view.add_child(camera)
	camera.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(20.0)) * 540.0 / 1080.0))
	var away: float = {"play": 14.0, "mid": 7.0, "near": 1.6}[args.cam]
	camera.look_at_from_position(Vector3(0.3, away * sin(deg_to_rad(50.0)), 0.2 + away * cos(deg_to_rad(50.0))), Vector3(0.3, 0, 0.2))
