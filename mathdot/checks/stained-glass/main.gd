extends Node3D
## A hall with a row of stained glass windows. Arguments after "--":
##   mode=white|godot|node|exact   sun through empty windows, one ordinary spot light for each window,
##                                 one MathdotStainedGlass for all, or a floor that looks back through the glass
##   windows=5                     how many windows the wall has
##   fog=0.03                      how dense the haze is
##   fogcolor=1                    turns on rendering/mathdot/projectors_in_volumetric_fog
##   haze=4                        fog_energy of the node
##   elevation=35 azimuth=20       where the sun stands, in degrees; azimuth is measured from straight into the room
##   bounce=1                      SDFGI
##   glow=1                        the glass itself glows, which SDFGI turns into colored bounced light
##   resolution=512                of the picture that the node projects
##   plain=1                       every window is one light blue, and in mode=white the sun is, which has to look the same
##   rows=1                        how many equal halls are drawn behind each other, for timing
##   out=picture.png               save a picture and quit
##   time=600                      instead, measure that many frames and print the graphics time

const PANE := Vector2(1.4, 3.6)
const SPACING := 2.6
const MIDDLE := 3.4 # Height of the windows' middle above the floor.
const PLAIN := Color(0.3, 0.5, 0.95)
const SHADER := "shader_type spatial;
uniform vec4 color : source_color = vec4(0.8);
uniform sampler2D glass : source_color, filter_nearest, repeat_disable;
uniform bool look_back = false;
uniform vec2 pane = vec2(1.4, 3.6);
uniform float spacing = 2.6;
uniform float middle = 3.4;
uniform float first = 0.0;
uniform int windows = 5;
uniform float sun_radius = 0.0;
varying vec3 world;
void vertex() { world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() { ALBEDO = color.rgb; ROUGHNESS = 0.7; }
void light() {
	vec3 through = vec3(1.0);
	if (look_back && LIGHT_IS_DIRECTIONAL) {
		vec3 to_sun = normalize((INV_VIEW_MATRIX * vec4(LIGHT, 0.0)).xyz);
		vec3 side = normalize(cross(to_sun, vec3(0.0, 1.0, 0.0)));
		vec3 above = cross(side, to_sun);
		through = vec3(0.0);
		for (int i = 0; i < 64; i++) {
			float r = sqrt((float(i) + 0.5) / 64.0) * sun_radius;
			float a = float(i) * 2.39996;
			vec3 ray = to_sun + (side * cos(a) + above * sin(a)) * r;
			vec3 hit = world - ray * (world.x / ray.x);
			float column = clamp(round((hit.z - first) / spacing), 0.0, float(windows - 1));
			vec2 uv = vec2(0.5 - (hit.z - first - column * spacing) / pane.x, 0.5 - (hit.y - middle) / pane.y);
			if (all(greaterThan(uv, vec2(0.0))) && all(lessThan(uv, vec2(1.0)))) { through += textureLod(glass, uv, 0.0).rgb / 64.0; }
		}
	}
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * LIGHT_COLOR * through / PI;
}"

var args := {"mode": "node", "windows": "5", "fog": "0", "fogcolor": "0", "elevation": "35", "azimuth": "20", "bounce": "0", "rows": "1", "size": "0.5", "view": "hall", "out": "", "time": "0", "plain": "0", "glow": "0", "resolution": "512", "haze": "1"}
var _camera := Camera3D.new()
var _shader := Shader.new()
var _glass: ImageTexture
var _count := 5


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		if parts.size() == 2:
			args[parts[0]] = parts[1]
	ProjectSettings.set_setting("rendering/mathdot/projectors_in_volumetric_fog", args.fogcolor == "1")
	_count = int(args.windows)
	_shader.code = SHADER
	_glass = ImageTexture.create_from_image(_draw_glass())
	add_child(_camera)
	_camera.look_at_from_position(Vector3(8.6, 3.4, 6.6), Vector3(1.6, 1.4, -1.0))
	_camera.fov = 70
	if args.view == "floor":
		_camera.look_at_from_position(Vector3(5.5, 2.2, 3.4), Vector3(4.4, 0.0, 1.0))
	_sky()
	for i in int(args.rows):
		_hall(Vector3(0, 0, -i * 40.0))
	if int(args.time) > 0:
		_measure(int(args.time))
		return
	for i in (40 if args.fog != "0" or args.bounce != "0" else 4):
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


func _direction() -> Vector3:
	var e := deg_to_rad(float(args.elevation))
	var a := deg_to_rad(float(args.azimuth))
	return Vector3(cos(e) * cos(a), -sin(e), cos(e) * sin(a))


func _sky() -> void:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.6, 0.7, 0.85)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.6, 0.65, 0.8)
	environment.ambient_light_energy = 0.12
	environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	if float(args.fog) > 0.0:
		environment.volumetric_fog_enabled = true
		environment.volumetric_fog_density = float(args.fog)
		environment.volumetric_fog_anisotropy = 0.3
		environment.volumetric_fog_length = 24.0
		environment.volumetric_fog_ambient_inject = 0.0
	if args.bounce == "1":
		environment.sdfgi_enabled = true
		environment.sdfgi_use_occlusion = true
		environment.ambient_light_energy = 0.0
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.look_at_from_position(Vector3.ZERO, _direction())
	sun.light_energy = 1.6
	sun.light_color = Color(1.0, 0.95, 0.85)
	if args.plain == "1" and args.mode == "white":
		sun.light_color = (sun.light_color.srgb_to_linear() * PLAIN.srgb_to_linear()).linear_to_srgb()
	sun.light_angular_distance = float(args.size)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40.0
	add_child(sun)


func _hall(at: Vector3) -> void:
	var hall := Node3D.new()
	hall.position = at
	add_child(hall)
	var length := _count * SPACING + 2.0
	var top := MIDDLE + PANE.y * 0.5
	var bottom := MIDDLE - PANE.y * 0.5
	_box(hall, Vector3(5, -0.25, 0), Vector3(11, 0.5, length + 1), Color(0.72, 0.68, 0.62)) # Floor.
	_box(hall, Vector3(5, 7.25, 0), Vector3(11, 0.5, length + 1), Color(0.7, 0.7, 0.7)) # Ceiling.
	_box(hall, Vector3(5, 3.5, -length * 0.5 - 0.25), Vector3(11, 7, 0.5), Color(0.75, 0.72, 0.68))
	_box(hall, Vector3(5, 3.5, length * 0.5 + 0.25), Vector3(11, 7, 0.5), Color(0.75, 0.72, 0.68))
	_box(hall, Vector3(10.25, 3.5, 0), Vector3(0.5, 7, length), Color(0.75, 0.72, 0.68))
	# The wall with the windows.
	_box(hall, Vector3(-0.15, bottom * 0.5, 0), Vector3(0.3, bottom, length), Color(0.75, 0.72, 0.68))
	_box(hall, Vector3(-0.15, (top + 7.0) * 0.5, 0), Vector3(0.3, 7.0 - top, length), Color(0.75, 0.72, 0.68))
	var first := -(_count - 1) * 0.5 * SPACING
	for i in _count + 1:
		var from := -length * 0.5 if i == 0 else first + (i - 1) * SPACING + PANE.x * 0.5
		var to := length * 0.5 if i == _count else first + i * SPACING - PANE.x * 0.5
		_box(hall, Vector3(-0.15, MIDDLE, (from + to) * 0.5), Vector3(0.3, PANE.y, to - from), Color(0.75, 0.72, 0.68))
	# Things that stand in the light.
	for i in 2:
		_box(hall, Vector3(3.2, 1.0, -1.8 + 3.4 * i), Vector3(0.3, 2.0, 0.3), Color(0.8, 0.78, 0.74))
	var ball := MeshInstance3D.new()
	ball.mesh = SphereMesh.new()
	ball.position = Vector3(5.2, 0.5, -0.4)
	ball.material_override = _material(Color(0.85, 0.85, 0.85))
	hall.add_child(ball)

	var glass := Transform3D(Basis(Vector3(0, 0, -1), Vector3.UP, Vector3(1, 0, 0)), Vector3(0, MIDDLE, 0))
	for i in _count:
		var pane := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = PANE
		pane.mesh = quad
		pane.transform = glass.translated(Vector3(0.0, 0, first + i * SPACING))
		pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var look := StandardMaterial3D.new()
		look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		look.albedo_texture = _glass
		if float(args.glow) > 0.0:
			look.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
			look.albedo_color = Color.BLACK
			look.emission_enabled = true
			look.emission_texture = _glass
			look.emission_energy_multiplier = float(args.glow)
		pane.material_override = look
		if args.mode == "white":
			pane.free()
			continue
		hall.add_child(pane)
		if args.mode == "godot":
			_ordinary_spot(hall, pane.transform)
	if args.mode == "node":
		var node = ClassDB.instantiate("MathdotStainedGlass")
		node.texture = _glass
		node.size = PANE
		node.columns = _count
		node.fog_energy = float(args.haze)
		node.resolution = int(args.resolution)
		node.spacing = SPACING
		node.height_above_floor = MIDDLE
		node.transform = glass
		hall.add_child(node)


## What an artist does without the node: a spot light outside, turned like the sun, that projects the glass.
func _ordinary_spot(hall: Node3D, pane: Transform3D) -> void:
	var blocker := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = PANE
	blocker.mesh = quad
	blocker.transform = pane
	blocker.layers = 1 << 19
	blocker.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	var both := StandardMaterial3D.new()
	both.cull_mode = BaseMaterial3D.CULL_DISABLED
	blocker.material_override = both
	hall.add_child(blocker)
	var spot := SpotLight3D.new()
	hall.add_child(spot)
	spot.look_at_from_position(pane.origin - _direction() * 15.0, pane.origin)
	spot.spot_range = 40.0
	spot.spot_attenuation = 0.0
	spot.spot_angle = rad_to_deg(atan(2.0 / 15.0))
	spot.spot_angle_attenuation = 0.01
	spot.light_energy = 1.9
	spot.light_color = Color(1.0, 0.95, 0.85)
	spot.shadow_enabled = true
	spot.shadow_caster_mask = ~(1 << 19)
	# The glass, with its proportions, in a square.
	var image := Image.create_empty(512, 512, false, Image.FORMAT_RGB8)
	var panes := _glass.get_image()
	panes.resize(int(512 * PANE.x / 4.0), int(512 * PANE.y / 4.0))
	image.blit_rect(panes, Rect2i(Vector2i.ZERO, panes.get_size()), (Vector2i(512, 512) - panes.get_size()) / 2)
	spot.light_projector = ImageTexture.create_from_image(image)


func _material(color: Color) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = _shader
	material.set_shader_parameter("color", color)
	material.set_shader_parameter("glass", _glass)
	material.set_shader_parameter("look_back", args.mode == "exact")
	material.set_shader_parameter("windows", _count)
	material.set_shader_parameter("first", -(_count - 1) * 0.5 * SPACING)
	material.set_shader_parameter("sun_radius", tan(deg_to_rad(float(args.size))))
	return material


func _box(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> void:
	var box := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	box.mesh = mesh
	box.position = at
	box.material_override = _material(color)
	parent.add_child(box)


## An invented window: a rose, diamonds, and a border, with lead between the pieces.
func _draw_glass() -> Image:
	var w := 210
	var h := 540
	if args.plain == "1":
		var one := Image.create_empty(w, h, false, Image.FORMAT_RGB8)
		one.fill(PLAIN)
		return one
	var image := Image.create_empty(w, h, false, Image.FORMAT_RGB8)
	var colors := [Color(0.85, 0.08, 0.08), Color(0.08, 0.2, 0.85), Color(0.95, 0.62, 0.08), Color(0.06, 0.55, 0.22), Color(0.5, 0.1, 0.65)]
	for y in h:
		for x in w:
			var color: Color
			var lead := false
			var p := Vector2(x - w * 0.5, y - 130.0)
			var r := p.length()
			if x < 16 or x >= w - 16 or y < 16 or y >= h - 16:
				var k := (x if y < 16 or y >= h - 16 else y) / 30
				color = colors[2 if k % 2 == 0 else 0]
				lead = (x if y < 16 or y >= h - 16 else y) % 30 < 4
			elif absf(r - 80.0) < 3.0 or absf(r - 28.0) < 3.0 or x < 20 or x >= w - 20 or y < 20 or y >= h - 20:
				lead = true
			elif r < 28.0:
				color = colors[2]
			elif r < 80.0:
				var a := fposmod(p.angle() / TAU * 8.0, 8.0)
				color = colors[int(a) % 2]
				lead = absf(a - round(a)) * r * TAU / 8.0 < 2.5
			else:
				var q := Vector2(x + y * 0.6, x - y * 0.6) / 44.0
				var c := Vector2i(q.floor())
				color = colors[posmod(c.x * 2 + c.y * 3, 5)]
				lead = minf(q.x - c.x, q.y - c.y) < 0.09
			image.set_pixel(x, y, Color(0.01, 0.01, 0.01) if lead else color)
	return image
