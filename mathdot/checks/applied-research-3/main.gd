extends Node3D
## Scenes for the third batch. Arguments after "--":
##   case=decal|decaltrue|flow|flowtrue|empty|emptytrue|coat|coattrue|film|leaf|relief|wet|eye   what to show
##   turn=30 thickness=2        for the leaf
##   mode=mathdot|godot|plain   which method the shader cases use
##   out=picture.png frames=12  save a picture after that many frames and quit
##   time=600                   instead, measure that many frames and print the graphics time
##   write=folder               save the shader pieces there and quit

var args := {"case": "decal", "mode": "mathdot", "out": "", "frames": "12", "time": "0", "write": "", "turn": "0", "thickness": "1", "below": "0.02"}
var _camera := Camera3D.new()


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		if parts.size() == 2:
			args[parts[0]] = parts[1]
	if args.write != "":
		for piece in MathdotShaders.get_pieces():
			ResourceSaver.save(MathdotShaders.get_include(piece.name), args.write.path_join(piece.name + ".gdshaderinc"))
		get_tree().quit()
		return
	add_child(_camera)
	call("_build_" + args.case.trim_suffix("true").trim_suffix("_time"))
	if int(args.time) > 0:
		_measure(int(args.time))
	else:
		for i in int(args.frames):
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(args.out)
		get_tree().quit()


func _measure(count: int) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	for i in 200:
		await RenderingServer.frame_post_draw
	var times: Array[float] = []
	for i in count:
		await RenderingServer.frame_post_draw
		times.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
	times.sort()
	print("gpu_ms median %.4f case %s" % [times[count / 2], args.case])
	get_tree().quit()


func _world(sun := true) -> Environment:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.45, 0.6, 0.8)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.5, 0.55, 0.65)
	environment.ambient_light_energy = 0.4
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	if sun:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = Vector3(-42, -50, 0)
		light.shadow_enabled = true
		add_child(light)
	return environment


func _add(mesh: Mesh, material: Material, at := Vector3.ZERO) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = material
	instance.position = at
	add_child(instance)
	return instance


func _plain(color: Color, rough := 0.7) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = rough
	return material


func _box(size: Vector3, at: Vector3, color: Color) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	_add(mesh, _plain(color), at)


## A shader material. #include "piece" lines are filled in from MathdotShaders.
func _shader(code: String) -> ShaderMaterial:
	for piece in MathdotShaders.get_pieces():
		code = code.replace('#include "%s"' % piece.name, MathdotShaders.get_include(piece.name).code)
	var shader := Shader.new()
	shader.code = code
	var material := ShaderMaterial.new()
	material.shader = shader
	return material


## A quad that fills the view.
func _screen(material: Material, size := 1.0) -> void:
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.size = size
	_camera.position.z = 5.0
	var quad := QuadMesh.new()
	quad.size = Vector2(size * 16.0 / 9.0, size)
	_add(quad, material)


## Decals with fine black and white stripes on grey ground, seen from afar. decaltrue shows their average light instead.
func _build_decal() -> void:
	_world(false).ambient_light_energy = 1.0
	_camera.position = Vector3(0, 24, 0)
	_camera.rotation.x = -PI / 2
	_box(Vector3(60, 1, 60), Vector3(0, -0.5, 0), Color(0.3, 0.3, 0.3))
	for i in 3:
		var image := Image.create_empty(512, 512, false, Image.FORMAT_RGBA8)
		for y in 512:
			for x in 512:
				var on: bool = (x / 4) % 2 == 0 if i == 0 else (x / 4 + y / 4) % 2 == 0 if i == 1 else (x / 4) % 4 == 0
				image.set_pixel(x, y, Color.WHITE if on else Color.BLACK)
		if args.case == "decaltrue":
			var light: float = [0.5, 0.5, 0.25][i]
			image.fill(Color(light, light, light).linear_to_srgb())
		var decal := Decal.new()
		decal.size = Vector3(3, 2, 3)
		decal.position = Vector3(-5 + i * 5, 0, 0)
		decal.texture_albedo = ImageTexture.create_from_image(image)
		add_child(decal)


## Brushed metal with negative anisotropy. Its flow map turns the grain by 60 degrees; flowtrue turns the mesh's tangents.
func _build_flow() -> void:
	var environment := _world()
	environment.ambient_light_energy = 0.1
	_camera.position = Vector3(0, 0, 3.2)
	var truth: bool = args.case.ends_with("true")
	var empty: bool = args.case.begins_with("empty") # A flow map without a direction; emptytrue has none at all.
	var material := _plain(Color(0.8, 0.75, 0.7), 0.35)
	material.metallic = 0.9
	material.anisotropy_enabled = true
	material.anisotropy = 0.8 if empty else -0.8
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 128
	ball.rings = 64
	var arrays := ball.get_mesh_arrays()
	if truth and not empty:
		var tangents: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		for i in normals.size():
			var t := Vector3(tangents[i * 4], tangents[i * 4 + 1], tangents[i * 4 + 2])
			var b := normals[i].cross(t) * tangents[i * 4 + 3]
			t = (t * cos(PI / 3) + b * sin(PI / 3)).normalized()
			tangents[i * 4] = t.x
			tangents[i * 4 + 1] = t.y
			tangents[i * 4 + 2] = t.z
		arrays[Mesh.ARRAY_TANGENT] = tangents
	elif not truth:
		var flow := Image.create_empty(4, 4, false, Image.FORMAT_RGBAF)
		flow.fill(Color(0.5 + 0.5 * cos(PI / 3), 0.5 + 0.5 * sin(PI / 3), 0.0, 1.0))
		if empty:
			flow.fill(Color(0.5, 0.5, 0.0, 1.0))
		material.anisotropy_flowmap = ImageTexture.create_from_image(flow)
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_add(mesh, material)


func _build_empty() -> void:
	_build_flow()


## A coated ball in a colored room with a reflection probe and no sky. coattrue has a black sky that only
## turns on the sky's reflections.
func _build_coat() -> void:
	var environment := _world(false)
	environment.background_color = Color.BLACK
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	if args.case == "coattrue":
		var black := ProceduralSkyMaterial.new()
		black.sky_energy_multiplier = 0.0
		black.ground_energy_multiplier = 0.0
		environment.sky = Sky.new()
		environment.sky.sky_material = black
		environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	_camera.position = Vector3(0, 0, 3.4)
	for i in 6:
		var side := Vector3.ZERO
		side[i / 2] = 1.0 if i % 2 == 0 else -1.0
		var glow := _plain(Color.BLACK)
		glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		glow.albedo_color = Color.from_hsv(i / 6.0, 0.7, 0.9)
		var wall := BoxMesh.new()
		wall.size = Vector3(8, 8, 8) - side.abs() * 7.8
		_add(wall, glow, side * 4.0)
	var probe := ReflectionProbe.new()
	probe.size = Vector3(8.4, 8.4, 8.4)
	probe.box_projection = true
	probe.interior = true
	add_child(probe)
	var paint := _plain(Color(0.25, 0.02, 0.02), 0.9)
	paint.clearcoat_enabled = true
	paint.clearcoat = 1.0
	paint.clearcoat_roughness = 0.1
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	_add(ball, paint).layers = 1


## Thickness from 0 to 1,500 nanometers across, the angle from edge-on to head-on upward.
func _build_film() -> void:
	_world(false)
	_screen(_shader("shader_type spatial; render_mode unshaded;
#include \"thin_film\"
void fragment() { ALBEDO = mathdot_thin_film(UV.x * 1500.0, 1.4, vec3(%s), 1.0 - UV.y, 0.0); }" % args.below))


## A leaf that fills the view, white light from behind or in front. mode=godot shows BACKLIGHT.
func _build_leaf() -> void:
	_world(false).ambient_light_energy = 0.0
	var light := DirectionalLight3D.new()
	light.rotation_degrees.x = float(args.turn)
	light.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(light)
	if args.mode == "godot":
		var usual := _plain(Color(0.161, 0.198, 0.098).linear_to_srgb(), 1.0) # What the leaf reflects.
		usual.cull_mode = BaseMaterial3D.CULL_DISABLED
		usual.metallic_specular = 0.0
		usual.backlight_enabled = true
		usual.backlight = Color.WHITE # As much as it can.
		_screen(usual)
		return
	_screen(_shader("shader_type spatial; render_mode cull_disabled;
#include \"backlit_leaf\"
varying vec3 glow;
void fragment() {
	vec3 front;
	glow = mathdot_leaf(vec3(0.2, 0.3, 0.1), vec3(0.45, 0.6, 0.15), %s, front);
	ALBEDO = front;
}
void light() { DIFFUSE_LIGHT += mathdot_leaf_light(NORMAL, LIGHT, glow) * ATTENUATION * LIGHT_COLOR; }" % args.thickness))


## Bumps seen at a slant. Shows how far the found point is from the exact one, 255 for a tenth of the texture.
func _build_relief() -> void:
	_world(false)
	var noise := FastNoiseLite.new()
	noise.seed = 3
	noise.frequency = 0.05
	var heights := noise.get_seamless_image(64, 64)
	heights.convert(Image.FORMAT_RF)
	for i in 5: # Thin ridges.
		for y in 64:
			heights.set_pixel(5 + i * 12, y, Color(1, 1, 1))
	var how: String = {
		"mathdot": "vec3 hit = mathdot_relief(tex, uv, eye, 0.3); vec2 found = hit.xy;",
		"godot": "float layer = 1.0 / 32.0; vec2 delta = slide * layer; vec2 found = uv; float d = 1.0 - textureLod(tex, found, 0.0).r; float now = 0.0;
	while (now < d) { found -= delta; d = 1.0 - textureLod(tex, found, 0.0).r; now += layer; }
	vec2 before = found + delta; float after_d = d - now; float before_d = (1.0 - textureLod(tex, before, 0.0).r) - now + layer; float w = after_d / (after_d - before_d); found = before * w + found * (1.0 - w);",
	}[args.mode]
	var material := _shader('shader_type spatial; render_mode unshaded;
#include "deep_relief"
uniform sampler2D tex : filter_linear, repeat_enable;
float bilinear(vec2 uv) {
	vec2 p = uv * 64.0 - 0.5; ivec2 c = ivec2(floor(p)); vec2 f = p - vec2(c); ivec2 s = ivec2(64);
	return mix(mix(mathdot_relief_texel(tex, c, s, 0), mathdot_relief_texel(tex, c + ivec2(1, 0), s, 0), f.x), mix(mathdot_relief_texel(tex, c + ivec2(0, 1), s, 0), mathdot_relief_texel(tex, c + ivec2(1, 1), s, 0), f.x), f.y);
}
void fragment() {
	vec2 uv = UV * vec2(2.0, 1.125);
	vec3 eye = normalize(vec3(0.7, 0.35, 0.6));
	vec2 slide = eye.xy / eye.z * 0.3;
	%s
	float t = 0.0;
	for (int i = 0; i < %s && bilinear(uv - slide * t) < 1.0 - t; i++) { t += 1.0 / 8000.0; }
	ALBEDO = vec3(pow(min(length(found - (uv - slide * t)) * 10.0, 1.0), 2.2));
}' % [how, "1" if args.case == "relief_time" else "8000"])
	material.set_shader_parameter("tex", ImageTexture.create_from_image(heights))
	_screen(material)


func _ground_heights() -> Image:
	var noise := FastNoiseLite.new()
	noise.seed = 8
	noise.frequency = 0.008
	noise.fractal_octaves = 6
	noise.fractal_gain = 0.4
	var image := noise.get_seamless_image(512, 512)
	image.convert(Image.FORMAT_L8)
	return image


## Ground after rain. mode=godot shows it dry.
func _build_wet() -> void:
	var environment := _world()
	var sky := Sky.new()
	sky.sky_material = ProceduralSkyMaterial.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.ambient_light_energy = 1.0
	environment.ssr_enabled = true
	_camera.position = Vector3(0, 0.9, 4)
	_camera.rotation.x = -0.2
	var heights := _ground_heights()
	heights.generate_mipmaps()
	var bumps := heights.duplicate()
	bumps.convert(Image.FORMAT_RGBA8)
	bumps.bump_map_to_normal_map(12.0)
	bumps.generate_mipmaps()
	var material := _shader('shader_type spatial;
#include "wet_ground"
uniform sampler2D heights : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bumps_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
void fragment() {
	vec2 uv = UV * 3.0;
	float h = texture(heights, uv).r;
	vec3 color = mix(vec3(0.16, 0.10, 0.06), vec3(0.42, 0.33, 0.23), h);
	vec3 bumps = texture(bumps_map, uv).xyz;
	float rough = 0.9;
	float shine = 0.5;
	mathdot_wet(color, rough, shine, bumps, h, %s, 0.05, vec3(3.0, 5.0, 8.0));
	ALBEDO = color; ROUGHNESS = rough; SPECULAR = shine; NORMAL_MAP = bumps;
}' % ("0.45, 1.0" if args.mode == "mathdot" else "-1.0, 0.0"))
	material.set_shader_parameter("heights", ImageTexture.create_from_image(heights))
	material.set_shader_parameter("bumps_map", ImageTexture.create_from_image(bumps))
	var ground := PlaneMesh.new()
	ground.size = Vector2(16, 16)
	_add(ground, material)
	_box(Vector3(1, 2.5, 1), Vector3(-1.5, 1.2, -2.5), Color(0.6, 0.3, 0.2))


## An eye from the front and from the side. mode=godot paints the iris on the surface.
func _build_eye() -> void:
	_world()
	_camera.position = Vector3(0, 0, 9)
	_camera.fov = 30.0
	for i in 3:
		var material := _shader('shader_type spatial;
#include "eye_iris"
varying vec3 place;
varying vec3 outward;
void vertex() { place = VERTEX; outward = NORMAL; }
void fragment() {
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	vec2 iris = %s;
	float r = length(iris);
	ALBEDO = vec3(0.85, 0.82, 0.8);
	if (r < 1.0 && place.z > 0.0) { ALBEDO = r < 0.4 ? vec3(0.005) : mix(vec3(0.05, 0.2, 0.3), vec3(0.3, 0.5, 0.4), 0.5 + 0.5 * sin(atan(iris.y, iris.x) * 40.0)) * (1.2 - r * r); }
	ROUGHNESS = 0.05;
}' % ("mathdot_iris(place, normalize(outward), normalize(eye - place), 0.0088 / 0.012, 0.5)" if args.mode == "mathdot" else "place.xy / 0.5"))
		var ball := SphereMesh.new()
		ball.radius = 1.0
		ball.height = 2.0
		ball.radial_segments = 128
		ball.rings = 64
		_add(ball, material, Vector3(-2.1 + i * 2.1, 0, 0)).rotation.y = i * 0.6
