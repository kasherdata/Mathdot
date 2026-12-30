extends Node3D
## Scenes for the fifth batch. Arguments after "--":
##   case=shadow|sky|brushed       a shadow over relief, the glow of the sun, or brushed metal
##   mode=flat|shadow|depth|mesh   shadow: relief that shadows see as flat, or as relief, also for things that touch it, or real geometry
##   mode=unguarded|behind         shadow: "depth" with the search in the shadow maps too, or with render_mode depth_only_behind
##   big=1 floors=4                shadow: 64 m of floor from eye height, and hidden floors below it
##   front=1                       shadow: writes a depth in front of everything, which depth_only_behind has to undo
##   mode=copy|exact|average       sky: Godot's formula, one without cancellation, or that one averaged over the sun's disk
##   g=0.8                         sky: how sharp the glow is
##   roughness=0.1                 brushed: of the left ball, and more for each one to the right
##   out=picture.png               save a picture and quit
##   time=600                      instead, measure that many frames and print the graphics time

var args := {"case": "shadow", "mode": "depth", "roughness": "0.05", "g": "0.8", "big": "0", "front": "0", "floors": "1", "out": "", "time": "0"}
var _camera := Camera3D.new()


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		if parts.size() == 2:
			args[parts[0]] = parts[1]
	add_child(_camera)
	call("_build_" + args.case)
	if int(args.time) > 0:
		_measure(int(args.time))
		return
	for i in 3:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(args.out)
	get_tree().quit()


func _measure(count: int) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	for i in (200 if count > 100 else 5):
		await RenderingServer.frame_post_draw
	var times: Array[float] = []
	for i in count:
		await RenderingServer.frame_post_draw
		times.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
	times.sort()
	print("gpu_ms median %.4f" % times[count / 2])
	get_tree().quit()


func _light() -> void:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.55, 0.65, 0.8)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.55, 0.62, 0.75)
	environment.ambient_light_energy = 0.45
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, 55, 0)
	sun.light_color = Color(1, 0.93, 0.82)
	sun.light_energy = 1.4
	sun.shadow_enabled = true
	sun.shadow_bias = 0.02
	sun.shadow_normal_bias = 0.5
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 12
	add_child(sun)


## Round stones with gaps, as height, color and normal map. They repeat.
func _stones(size: int, count: int, relief: float) -> Array[Image]:
	var heights := Image.create_empty(size, size, false, Image.FORMAT_L8)
	var colors := Image.create_empty(size, size, false, Image.FORMAT_RGB8)
	var random := RandomNumberGenerator.new()
	random.seed = 11
	var middles := PackedVector2Array()
	var tints := PackedFloat32Array()
	for y in count:
		for x in count:
			middles.push_back(Vector2(x + 0.5 + (y % 2) * 0.5 + random.randf_range(-0.14, 0.14), y + 0.5 + random.randf_range(-0.14, 0.14)))
			tints.push_back(random.randf_range(0.6, 1.0))
	for y in size:
		for x in size:
			var at := Vector2(x + 0.5, y + 0.5) / size * count
			var first := 9.0
			var second := 9.0
			var which := 0
			for oy in range(-1, 2):
				for ox in range(-2, 2):
					var c := Vector2i(floori(at.x) + ox, floori(at.y) + oy)
					var w := Vector2i(posmod(c.x, count), posmod(c.y, count))
					var i := w.y * count + w.x
					var d := at.distance_to(middles[i] + Vector2(c - w))
					if d < first:
						second = first
						first = d
						which = i
					elif d < second:
						second = d
			var edge := clampf((second - first) * 2.6, 0, 1)
			var h := sqrt(1.0 - (1.0 - edge) * (1.0 - edge)) * (0.75 + 0.25 * tints[which])
			heights.set_pixel(x, y, Color(h, h, h))
			colors.set_pixel(x, y, Color(0.23, 0.19, 0.15).lerp(Color(0.62, 0.57, 0.5) * tints[which], smoothstep(0.1, 0.5, h)))
	var normals := Image.create_empty(size, size, false, Image.FORMAT_RGB8)
	for y in size:
		for x in size:
			var dx := heights.get_pixel(posmod(x + 1, size), y).r - heights.get_pixel(posmod(x - 1, size), y).r
			var dy := heights.get_pixel(x, posmod(y + 1, size)).r - heights.get_pixel(x, posmod(y - 1, size)).r
			var n := Vector3(-dx * size * 0.5 * relief, dy * size * 0.5 * relief, 1).normalized()
			normals.set_pixel(x, y, Color(n.x * 0.5 + 0.5, n.y * 0.5 + 0.5, n.z * 0.5 + 0.5))
	for image: Image in [heights, colors, normals]:
		image.generate_mipmaps()
	return [heights, colors, normals]


const DEPTH := 0.05
const TILE := 2.0

func _build_shadow() -> void:
	_light()
	var maps := _stones(256, 6, DEPTH)
	var shader := Shader.new()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://out"))
	ResourceSaver.save(MathdotShaders.get_include("deep_relief"), "res://out/deep_relief.gdshaderinc")
	shader.code = "\n".join([
		"shader_type spatial;",
		"render_mode depth_only_behind;" if args.mode == "behind" else "",
		"#include \"res://out/deep_relief.gdshaderinc\"",
		"uniform sampler2D heights : filter_linear_mipmap, repeat_enable;",
		"uniform sampler2D colors : source_color, filter_linear_mipmap_anisotropic, repeat_enable;",
		"uniform sampler2D normals : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;",
		"void vertex() { if (IN_SHADOW_PASS) { VERTEX -= NORMAL * %f; } }" % (DEPTH * TILE) if args.mode in ["shadow", "depth", "unguarded", "behind"] else "",
		"void fragment() {",
		"	vec2 uv = UV;",
		"	vec2 ddx = dFdx(UV); vec2 ddy = dFdy(UV);",
		"" if args.mode == "mesh" else "	vec3 to_eye = normalize(vec3(dot(VIEW, TANGENT), -dot(VIEW, BINORMAL), dot(VIEW, NORMAL)));\n	vec3 hit = vec3(UV, 1.0);",
		"	if (!IN_SHADOW_PASS) {" if args.mode in ["depth", "behind"] else "	{",
		"" if args.mode == "mesh" else "		hit = mathdot_relief(heights, UV, to_eye, %f);\n		uv = hit.xy;" % DEPTH,
		"		LIGHT_VERTEX = mathdot_relief_place(VERTEX, UV, VIEW, to_eye, hit, %f);" % DEPTH if args.mode in ["shadow", "depth", "unguarded", "behind"] else "",
		"	}",
		"	vec4 screen = PROJECTION_MATRIX * vec4(LIGHT_VERTEX, 1.0);\n	DEPTH = IN_SHADOW_PASS ? FRAGCOORD.z : screen.z / screen.w;" if args.mode in ["depth", "unguarded", "behind"] else "",
		"	DEPTH = 0.999;" if int(args.front) else "",
		"	ALBEDO = textureGrad(colors, uv, ddx, ddy).rgb;",
		"	NORMAL_MAP = textureGrad(normals, uv, ddx, ddy).xyz;" ,
		"	ROUGHNESS = 0.9;",
		"}",
	])
	var material := ShaderMaterial.new()
	material.shader = shader
	material.set_shader_parameter("heights", ImageTexture.create_from_image(maps[0]))
	material.set_shader_parameter("colors", ImageTexture.create_from_image(maps[1]))
	material.set_shader_parameter("normals", ImageTexture.create_from_image(maps[2]))
	var ground := MeshInstance3D.new()
	ground.material_override = material
	ground.mesh = _ground(maps[0], 1024 if args.mode == "mesh" else 1, args.mode == "mesh")
	ground.custom_aabb = AABB(Vector3(-2, -0.1, -2), Vector3(4, 0.3, 4))
	add_child(ground)
	if int(args.big):
		_make_big(ground)
		return
	# Things that stand on the ground, sunk into the gaps between the stones.
	_thing(CylinderMesh.new(), Vector3(0.035, 1.2, 0.035), Vector3(-0.45, 0.5, 0.35), Color(0.35, 0.22, 0.12))
	_thing(CylinderMesh.new(), Vector3(0.035, 1.2, 0.035), Vector3(-0.2, 0.5, 0.2), Color(0.35, 0.22, 0.12))
	_thing(SphereMesh.new(), Vector3(0.22, 0.22, 0.22), Vector3(0.42, 0.045, 0.62), Color(0.65, 0.12, 0.08))
	_thing(BoxMesh.new(), Vector3(0.3, 0.3, 0.3), Vector3(0.75, 0.09, 0.1), Color(0.2, 0.3, 0.45))
	_camera.fov = 50
	_camera.look_at_from_position(Vector3(0.35, 0.85, 1.75), Vector3(0.1, 0.05, 0.25))


## A quay: 64 m of floor from eye height, sun shadows in four parts, and walls that hide more floors behind them.
func _make_big(ground: MeshInstance3D) -> void:
	ground.scale = Vector3(16, 1, 16)
	(ground.material_override as ShaderMaterial).shader.code = (ground.material_override as ShaderMaterial).shader.code.replace("void vertex() {", "void vertex() { UV *= 16.0;")
	if args.mode == "flat":
		(ground.material_override as ShaderMaterial).shader.code = (ground.material_override as ShaderMaterial).shader.code.replace("void fragment() {", "void vertex() { UV *= 16.0; }\nvoid fragment() {")
	for i in int(args.floors) - 1:
		var below := ground.duplicate() as MeshInstance3D
		below.position.y = -0.5 * (i + 1)
		add_child(below)
	for i in 5:
		_thing(BoxMesh.new(), Vector3(4, 3, 0.4), Vector3(i * 7 - 14, 1.4, -6 - (i % 2) * 4), Color(0.5, 0.45, 0.4))
	for node in get_children():
		if node is DirectionalLight3D:
			node.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
			node.directional_shadow_max_distance = 60
	_camera.look_at_from_position(Vector3(0, 1.7, 8), Vector3(0, 0.6, 0))


func _thing(mesh: Mesh, size: Vector3, at: Vector3, color: Color) -> void:
	var node := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	node.mesh = mesh
	node.material_override = material
	node.scale = size / mesh.get_aabb().size
	node.position = at
	add_child(node)


func _ground(heights: Image, steps: int, real: bool) -> ArrayMesh:
	var vertices := PackedVector3Array()
	var uvs := PackedVector2Array()
	var normals := PackedVector3Array()
	var tangents := PackedFloat32Array()
	var indices := PackedInt32Array()
	var size := heights.get_width()
	for y in steps + 1:
		for x in steps + 1:
			var uv := Vector2(x, y) / steps * 4.0 / TILE
			var up := 0.0
			if real:
				var p := uv * size - Vector2(0.5, 0.5)
				var c := Vector2i(p.floor())
				var f := p - Vector2(c)
				var h := func(ox: int, oy: int) -> float: return heights.get_pixel(posmod(c.x + ox, size), posmod(c.y + oy, size)).r
				up = lerpf(lerpf(h.call(0, 0), h.call(1, 0), f.x), lerpf(h.call(0, 1), h.call(1, 1), f.x), f.y) * DEPTH * TILE - DEPTH * TILE
			vertices.push_back(Vector3(uv.x * TILE - 2, up, uv.y * TILE - 2))
			uvs.push_back(uv)
			normals.push_back(Vector3.UP)
			tangents.append_array([1, 0, 0, 1])
	for y in steps:
		for x in steps:
			var i := y * (steps + 1) + x
			indices.append_array([i, i + 1, i + steps + 1, i + 1, i + steps + 2, i + steps + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _build_sky() -> void:
	var original := PhysicalSkyMaterial.new()
	original.mie_eccentricity = float(args.g)

	var sky := Sky.new()
	sky.process_mode = Sky.PROCESS_MODE_REALTIME
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky
	if args.mode == "engine":
		sky.sky_material = original
	else:
		var file := FileAccess.get_file_as_string("res://out/sky.gdshader")
		var phase := "{ vec3 d = normalize(to_eye) - normalize(to_sun); return k * (1.0 - g) * (1.0 + g) / pow((1.0 - g) * (1.0 - g) + g * dot(d, d), 1.5); }"
		if args.mode == "copy": # Godot's formula again, to see what copying the shader changes.
			phase = "{ return k * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * dot(to_eye, normalize(to_sun)), 1.5); }"
		if args.mode == "average":
			phase = "{ vec3 l = normalize(to_sun); vec3 u = normalize(cross(l, vec3(0.3, 0.8, 0.1))); vec3 v = cross(l, u); float sum = 0.0; for (int i = 0; i < 256; i++) { float r = sqrt((float(i) + 0.5) / 256.0) * 0.00465; float a = float(i) * 2.39996323; vec3 d = to_eye - normalize(l + r * (cos(a) * u + sin(a) * v)); sum += (1.0 - g) * (1.0 + g) / pow((1.0 - g) * (1.0 - g) + g * dot(d, d), 1.5); } return k * sum / 256.0; }"
		file = file.replace("return k * (1.0 - g * g) / (pow(1.0 + g * g - 2.0 * g * cos_theta, 1.5));", phase)
		file = file.replace("float henyey_greenstein(float cos_theta, float g)", "float henyey_greenstein(vec3 to_eye, vec3 to_sun, float g)").replace("henyey_greenstein(cos_theta,", "henyey_greenstein(EYEDIR, LIGHT0_DIRECTION,")
		var shader := Shader.new()
		shader.code = file
		var material := ShaderMaterial.new()
		material.shader = shader
		for key: String in ["rayleigh", "rayleigh_color", "mie", "mie_eccentricity", "mie_color", "turbidity", "sun_disk_scale", "ground_color", "exposure"]:
			material.set_shader_parameter(key, original.get({"rayleigh": "rayleigh_coefficient", "mie": "mie_coefficient", "exposure": "energy_multiplier"}.get(key, key)))
		sky.sky_material = material
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-12, 0, 0)
	sun.light_angular_distance = 0.5
	add_child(sun)
	_camera.fov = 40
	_camera.look_at_from_position(Vector3.ZERO, Vector3(0, sin(deg_to_rad(12.0)), cos(deg_to_rad(12.0))))


func _build_brushed() -> void:
	_light()
	for y in 2:
		for x in 5:
			var ball := MeshInstance3D.new()
			var material := StandardMaterial3D.new()
			material.albedo_color = Color(0.8, 0.8, 0.82)
			material.metallic = 1.0
			material.roughness = float(args.roughness) + x * 0.04
			material.anisotropy_enabled = true
			material.anisotropy = 0.6 if y else 0.95
			ball.mesh = SphereMesh.new()
			ball.material_override = material
			ball.position = Vector3((x - 2) * 1.1, 0.55 - y * 1.1, 0)
			add_child(ball)
	_camera.fov = 40
	_camera.look_at_from_position(Vector3(0, 0, 4.4), Vector3.ZERO)
