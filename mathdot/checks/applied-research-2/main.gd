extends Node3D
## Scenes for the second batch. Arguments after "--":
##   case=fog|lut|luttrue|bent|taa|taatrue|tiling|height|triplanar|grass|cloth|dome   what to show
##   mode=mathdot|godot|plain   which method the shader cases use
##   out=picture.png frames=12  save a picture after that many frames and quit
##   time=600                   instead, measure that many frames and print the graphics time
##   write=folder               save the shader pieces there and quit

var args := {"case": "fog", "mode": "mathdot", "out": "", "frames": "12", "time": "0", "write": ""}
var _camera := Camera3D.new()
var _frame := 0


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
	call("_build_" + args.case.trim_suffix("true"))
	if int(args.time) > 0:
		_measure(int(args.time))
	else:
		for i in int(args.frames):
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(args.out)
		get_tree().quit()


func _process(_delta: float) -> void:
	_frame += 1
	if args.case.begins_with("taa"):
		_camera.rotation.y = -0.12 * _frame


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


func _build_fog() -> void:
	var environment := _world()
	environment.fog_enabled = true
	environment.fog_density = 0.02
	environment.fog_height = 3.0
	environment.fog_height_density = 0.35
	_camera.position = Vector3(0, 4, 12)
	_box(Vector3(200, 1, 200), Vector3(0, -0.5, -80), Color(0.5, 0.45, 0.35))
	for i in 30:
		_box(Vector3(1.5, 9, 1.5), Vector3(-14 + (i % 6) * 5.5, 3, -i * 3), Color.from_hsv(i / 30.0, 0.5, 0.8))


## All colors, with a neutral table of 17 steps (off, on) or without a table (luttrue).
func _build_lut() -> void:
	var environment := _world(false)
	environment.adjustment_enabled = true
	if args.case == "lut":
		var slices: Array[Image] = []
		for b in 17:
			var slice := Image.create_empty(17, 17, false, Image.FORMAT_RGBAF)
			for g in 17:
				for r in 17:
					slice.set_pixel(r, g, Color(r / 16.0, g / 16.0, b / 16.0))
			slices.append(slice)
		var table := ImageTexture3D.new()
		table.create(Image.FORMAT_RGBAF, 17, 17, 17, false, slices)
		environment.adjustment_color_correction = table
	_screen(_shader("shader_type spatial; render_mode unshaded;
void fragment() { vec3 c = vec3(UV, floor(UV.x * 8.0) / 7.0); ALBEDO = mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }"))


## Shiny balls with dents, whose bent normals point out of the dents.
func _build_bent() -> void:
	var environment := _world(false)
	var sky := Sky.new()
	var look := ProceduralSkyMaterial.new()
	look.sky_top_color = Color(0.1, 0.25, 0.7)
	look.sky_horizon_color = Color(1.0, 0.85, 0.6)
	look.ground_bottom_color = Color(0.1, 0.07, 0.05)
	sky.sky_material = look
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	_camera.position = Vector3(0, 0, 6)
	var bent := Image.create_empty(256, 256, false, Image.FORMAT_RGBA8)
	var open := Image.create_empty(256, 256, false, Image.FORMAT_L8)
	for y in 256:
		for x in 256:
			var in_dent := Vector2(fposmod(x / 32.0, 1.0) - 0.5, fposmod(y / 32.0, 1.0) - 0.5)
			var depth := clampf(1.0 - in_dent.length() * 2.2, 0.0, 1.0)
			var lean := -in_dent * depth * 1.6
			bent.set_pixel(x, y, Color(0.5 + 0.5 * lean.x, 0.5 - 0.5 * lean.y, 1.0))
			open.set_pixel(x, y, Color.from_hsv(0, 0, 1.0 - 0.75 * depth))
	bent.generate_mipmaps()
	open.generate_mipmaps()
	for i in 6:
		var material := _plain(Color(0.9, 0.85, 0.75), 0.1 + i * 0.15)
		material.metallic = 1.0
		material.ao_enabled = true
		material.ao_texture = ImageTexture.create_from_image(open)
		material.normal_enabled = true
		material.bent_normal_enabled = true
		material.bent_normal_texture = ImageTexture.create_from_image(bent)
		var ball := SphereMesh.new()
		ball.radius = 1.0
		ball.height = 2.0
		_add(ball, material, Vector3(-2.3 + (i % 3) * 2.3, 1.15 - (i / 3) * 2.3, 0))


## The camera turns past bright and dark walls. taatrue shows the same frame without TAA.
func _build_taa() -> void:
	_world(false)
	get_viewport().use_taa = args.case == "taa"
	_camera.fov = 60.0
	for i in 40:
		var angle := TAU * i / 40.0
		var material := _plain(Color.BLACK)
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.albedo_color = Color(0.9, 0.8, 0.6) if i % 2 == 0 else Color(0.03, 0.04, 0.06)
		var wall := QuadMesh.new()
		wall.size = Vector2(1.6, 20)
		var instance := _add(wall, material, Vector3(sin(angle) * 10.0, 0, cos(angle) * 10.0))
		instance.rotation.y = angle + PI


## Smooth random pebbles that tile.
func _pebbles() -> ImageTexture:
	var noise := FastNoiseLite.new()
	noise.seed = 5
	noise.frequency = 0.02
	noise.noise_type = FastNoiseLite.TYPE_CELLULAR
	noise.fractal_octaves = 3
	var image := noise.get_seamless_image(512, 512)
	image.convert(Image.FORMAT_RGBA8)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## A tiled texture from above, 8 by 4.5 repeats. godot repeats it; plain mixes patches without keeping the contrast.
func _build_tiling() -> void:
	_world(false)
	var how: String = {
		"godot": "texture(tex, uv).rgb",
		"mathdot": "mathdot_tiling_sample(tex, mathdot_tiling(uv)).rgb",
		"plain": "plain_mix(tex, mathdot_tiling(uv))",
	}[args.mode]
	var material := _shader('shader_type spatial; render_mode unshaded;
#include "random_tiling"
uniform sampler2D tex : filter_linear_mipmap, repeat_enable;
vec3 plain_mix(sampler2D t, MathdotTiling a) {
	return textureGrad(t, a.uv_a, a.ddx, a.ddy).rgb * a.weights.x + textureGrad(t, a.uv_b, a.ddx, a.ddy).rgb * a.weights.y + textureGrad(t, a.uv_c, a.ddx, a.ddy).rgb * a.weights.z;
}
void fragment() { vec2 uv = UV * vec2(8.0, 4.5); vec3 c = %s; ALBEDO = mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }' % how)
	material.set_shader_parameter("tex", _pebbles())
	_screen(material)


## Shows the angle between the blended normal and that of the blended surface, 255 for 45 degrees.
func _build_height() -> void:
	_world(false)
	var normal: String = {
		"mathdot": "vec2 slope = mathdot_height_blend(stone(uv), sand(uv), mask(uv), softness, slope_stone(uv), slope_sand(uv), mathdot_slope_of(mask(uv), uv), amount);",
		"godot": "amount = 1.0 / (1.0 + exp(-(log(mask(uv) / (1.0 - mask(uv))) + (sand(uv) - stone(uv)) / softness))); vec2 slope = mix(slope_stone(uv), slope_sand(uv), amount);",
	}[args.mode]
	_screen(_shader('shader_type spatial; render_mode unshaded;
#include "height_blend"
const float softness = 0.02;
const float e = 0.002;
float stone(vec2 p) { return 0.10 * sin(p.x * 9.0) * cos(p.y * 7.0); }
float sand(vec2 p) { return 0.02 * sin(p.x * 30.0 + p.y * 12.0) + 0.05; }
float mask(vec2 p) { return 0.5 + 0.45 * sin(p.x * 2.0 + sin(p.y * 2.5)); }
vec2 slope_stone(vec2 p) { return vec2(0.9 * cos(p.x * 9.0) * cos(p.y * 7.0), -0.7 * sin(p.x * 9.0) * sin(p.y * 7.0)); }
vec2 slope_sand(vec2 p) { return cos(p.x * 30.0 + p.y * 12.0) * vec2(0.6, 0.24); }
float surface(vec2 p) {
	float w = mask(p);
	return softness * log((1.0 - w) * exp(stone(p) / softness) + w * exp(sand(p) / softness));
}
void fragment() {
	vec2 uv = UV * vec2(4.0, 2.25);
	float amount;
	%s
	vec2 truth = vec2(surface(uv + vec2(e, 0.0)) - surface(uv - vec2(e, 0.0)), surface(uv + vec2(0.0, e)) - surface(uv - vec2(0.0, e))) / (2.0 * e);
	float wrong = acos(clamp(dot(normalize(vec3(-slope, 1.0)), normalize(vec3(-truth, 1.0))), -1.0, 1.0));
	ALBEDO = vec3(pow(wrong / (PI / 4.0), 2.2));
}' % normal))


## A ball with bumps from three sides. Shows the angle to the normal of the real bumpy surface, 255 for 45 degrees.
func _build_triplanar() -> void:
	_world(false)
	var bumps := Image.create_empty(512, 512, false, Image.FORMAT_RGBAF)
	for y in 512:
		for x in 512:
			var u := TAU * (x + 0.5) / 512.0
			var v := TAU * (y + 0.5) / 512.0
			var slope := Vector2(0.5 * cos(u) + 0.3 * cos(u + 2.0 * v), 0.6 * cos(u + 2.0 * v))
			var n := Vector3(-slope.x, slope.y, 1.0).normalized()
			bumps.set_pixel(x, y, Color(n.x * 0.5 + 0.5, n.y * 0.5 + 0.5, 1.0))
	var normal: String = {
		"mathdot": "vec3 bumpy = mathdot_triplanar_normal(tex, at * 2.0, n, 4.0, 1.0);",
		"godot": "vec3 map = mathdot_triplanar_sample(tex, at * 2.0, n, 4.0).xyz; vec2 xy = map.xy * 2.0 - 1.0;
	vec3 t = normalize(vec3(abs(n.y) + abs(n.z), 0.0, -abs(n.x))); vec3 b = normalize(vec3(0.0, abs(n.x) + abs(n.z), -abs(n.y)));
	vec3 bumpy = normalize(t * xy.x + b * xy.y + n * sqrt(max(0.0, 1.0 - dot(xy, xy))));",
	}[args.mode]
	var material := _shader('shader_type spatial; render_mode unshaded;
#include "triplanar_normal"
uniform sampler2D tex : filter_linear, repeat_enable;
varying vec3 at;
varying vec3 facing;
float height(vec2 p) { p *= TAU; return (0.5 * sin(p.x) + 0.3 * sin(p.x + 2.0 * p.y)) / TAU / 2.0; }
float bump(vec3 p, vec3 w) { p *= vec3(2.0, -2.0, 2.0); return height(p.zy * vec2(-1.0, 1.0)) * w.x + height(p.xz) * w.y + height(p.xy) * w.z; }
void vertex() { at = VERTEX; facing = NORMAL; }
void fragment() {
	vec3 n = normalize(facing);
	vec3 w = mathdot_triplanar_weights(n, 4.0);
	const vec2 e = vec2(0.001, 0.0);
	vec3 g = vec3(bump(at + e.xyy, w) - bump(at - e.xyy, w), bump(at + e.yxy, w) - bump(at - e.yxy, w), bump(at + e.yyx, w) - bump(at - e.yyx, w)) / 0.002;
	vec3 truth = normalize(n - (g - n * dot(g, n)));
	%s
	ALBEDO = vec3(pow(acos(clamp(dot(bumpy, truth), -1.0, 1.0)) / (PI / 4.0), 2.2));
}' % normal)
	material.set_shader_parameter("tex", ImageTexture.create_from_image(bumps))
	_camera.position.z = 2.2
	_camera.fov = 60.0
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 256
	ball.rings = 128
	_add(ball, material)


## Round stalks in the wind. Shows the angle between the normal and the real surface, 255 for 45 degrees.
func _build_grass() -> void:
	_world(false)
	var bend: String = {
		"mathdot": "mathdot_bend(VERTEX, NORMAL, TANGENT, 2.0, wind);",
		"godot": "VERTEX.xz += wind * VERTEX.y * VERTEX.y * 0.35;",
	}[args.mode]
	var material := _shader('shader_type spatial; render_mode unshaded, cull_disabled;
#include "bending_grass"
instance uniform vec2 wind;
varying vec3 facing;
void vertex() { VERTEX.y += 1.0; %s facing = (MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz; }
void fragment() {
	vec3 real = normalize(cross(dFdy(VERTEX), dFdx(VERTEX)));
	ALBEDO = vec3(pow(acos(clamp(abs(dot(real, normalize(facing))), 0.0, 1.0)) / (PI / 4.0), 2.2));
}' % bend)
	_camera.position = Vector3(0, 1.0, 3.4)
	for i in 7:
		var stalk := CylinderMesh.new()
		stalk.top_radius = 0.1
		stalk.bottom_radius = 0.1
		stalk.height = 2.0
		stalk.rings = 200
		stalk.radial_segments = 256
		stalk.cap_top = false
		stalk.cap_bottom = false
		var instance := _add(stalk, material, Vector3(-2.4 + i * 0.7, 0, 0))
		instance.set_instance_shader_parameter("wind", Vector2.from_angle(i * 0.9) * (0.2 + i * 0.16))


func _build_cloth() -> void:
	_world(false)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-35, 130, 0)
	add_child(light)
	_camera.position.z = 4.0
	var sheen := "SPECULAR_LIGHT += mathdot_sheen(NORMAL, LIGHT, VIEW, 0.35) * vec3(0.5, 0.25, 0.3) * ATTENUATION * LIGHT_COLOR;" if args.mode == "mathdot" else ""
	var knot := TorusMesh.new()
	knot.inner_radius = 0.55
	knot.outer_radius = 1.35
	knot.rings = 128
	knot.ring_segments = 64
	var instance := _add(knot, _shader('shader_type spatial;
#include "cloth_sheen"
void fragment() { ALBEDO = vec3(0.35, 0.03, 0.06); ROUGHNESS = 1.0; SPECULAR = 0.0; }
void light() {
	DIFFUSE_LIGHT += clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
	%s
}' % sheen))
	instance.rotation_degrees.x = 55


## Half spheres seen from below the edge, and a tapered tube.
func _build_dome() -> void:
	_world()
	_camera.position = Vector3(0, -0.6, 5)
	_camera.rotation_degrees.x = 8
	for i in 2:
		var dome := SphereMesh.new()
		dome.is_hemisphere = true
		dome.radius = 1.0
		dome.height = 1.0
		dome.rings = 8 + i
		_add(dome, _plain(Color(0.85, 0.85, 0.85), 0.4), Vector3(-2.2 + i * 2.3, 0, 0))
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0.05), 0, 0.95, Curve.TANGENT_FREE, Curve.TANGENT_FREE)
	curve.add_point(Vector2(1, 1.0), 0.95, 0, Curve.TANGENT_FREE, Curve.TANGENT_FREE)
	var tube := TubeTrailMesh.new()
	tube.radius = 0.9
	tube.radial_steps = 32
	tube.sections = 4
	tube.section_length = 0.35
	tube.curve = curve
	_add(tube, _plain(Color(0.85, 0.85, 0.85), 0.4), Vector3(2.4, 0.2, 0))
