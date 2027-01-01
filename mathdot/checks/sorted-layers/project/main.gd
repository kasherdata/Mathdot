extends Node3D
## Glass, smoke, hair and spells that cross each other. layout.json says what stands where.
##   bent=0    leaves out the pane that bends the view
##   only=     groups to draw, joined with +
##   move=1    smoke, spell and camera move; frames= is the time at which the picture is taken, in frames
##   aa=taa, fsr2, off      ss=4 draws the same moment four times as large and shrinks it, as the right answer
##   set:name=value         a project setting, before the first frame
##   out=a.png   linear=1 writes the light itself as out.npy-ready raw floats (out.bin)
##   time=1    prints milliseconds of the graphics card

const CARD := """
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled, %s;
uniform vec3 color;
uniform float alpha;
uniform int kind;
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float a = alpha;
	float r = clamp(1.0 - dot(p, p), 0.0, 1.0);
	if (kind == 1) { a *= r * r * (3.0 - 2.0 * r); }
	if (kind == 2) { float s = fract(UV.x * 5.0) * 2.0 - 1.0; a *= smoothstep(0.75, 0.35, abs(s)) * (1.0 - pow(abs(p.y), 4.0)); }
	if (kind == 3) { a *= r * r; }
	ALBEDO = color * (kind == 2 ? 0.55 + 0.45 * sin(UV.x * 31.0) : 1.0);
	ALPHA = a;
}
"""
const BENT := """
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
uniform sampler2D picture : hint_screen_texture, repeat_disable, filter_linear;
uniform vec3 tint;
uniform float waves;
uniform float strength;
void fragment() {
	vec2 moved = vec2(sin(UV.y * waves * TAU), sin(UV.x * waves * TAU)) * strength;
	ALBEDO = textureLod(picture, SCREEN_UV + moved, 0.0).rgb * tint;
	ALPHA = 1.0;
}
"""
const BALL := """
shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, shadows_disabled;
uniform vec3 color;
uniform float density;
uniform float radius;
varying vec3 local;
varying vec3 eye;
void vertex() { local = VERTEX; eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz; }
void fragment() {
	vec3 way = normalize(local - eye);
	float b = dot(eye, way);
	float h = b * b - dot(eye, eye) + radius * radius;
	if (h <= 0.0) { discard; }
	h = sqrt(h);
	ALBEDO = color;
	ALPHA = 1.0 - exp(-density * 2.0 * h);
	#SPAN
}
"""
const FLOOR := """
shader_type spatial;
render_mode unshaded, fog_disabled;
varying vec3 world;
void vertex() { world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 q = floor(world.xz * 4.0 + 1e-4);
	float c = mod(q.x + q.y, 2.0);
	ALBEDO = mix(vec3(0.10, 0.085, 0.07), vec3(0.42, 0.37, 0.30), c);
}
"""

var args: Dictionary[String, String] = {}
var layout: Dictionary
var frame := 0
var moving: Array[Node3D] = []
var camera: Camera3D
var shaders: Dictionary[String, Shader] = {}
var view: SubViewport
var total := 0.0


func vec(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func shader(code: String) -> Shader:
	if code not in shaders:
		shaders[code] = Shader.new()
		shaders[code].code = code
	return shaders[code]


func quad(at: Vector3, right: Vector3, up: Vector3, code: String, values: Dictionary) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	var mesh := QuadMesh.new()
	mesh.size = Vector2(2, 2)
	var look := ShaderMaterial.new()
	look.shader = shader(code)
	for key: String in values:
		look.set_shader_parameter(key, values[key])
	mesh.material = look
	part.mesh = mesh
	part.transform = Transform3D(Basis(right, up, right.cross(up).normalized()), at)
	view.add_child(part)
	return part


func _enter_tree() -> void:
	for arg: String in OS.get_cmdline_user_args():
		var both: PackedStringArray = arg.split("=", true, 1)
		args[both[0]] = both[1] if both.size() > 1 else "1"
		if arg.begins_with("set:"):
			ProjectSettings.set_setting(both[0].substr(4), str_to_var(both[1]))


func _ready() -> void:
	layout = JSON.parse_string(FileAccess.get_file_as_string("res://layout.json"))
	var size := DisplayServer.window_get_size() * int(args.get("ss", "1"))
	view = SubViewport.new()
	view.size = size
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.use_hdr_2d = args.has("linear")
	match args.get("aa", "off"):
		"taa": view.use_taa = true
		"fsr2": view.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2
		"msaa": view.msaa_3d = Viewport.MSAA_4X
	add_child(view)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.0, 0.0, 0.0)
	world.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR if args.has("linear") else Environment.TONE_MAPPER_AGX
	view.add_child(world)
	camera = Camera3D.new()
	camera.fov = layout["camera"]["fov"]
	view.add_child(camera)
	quad(Vector3.ZERO, Vector3(40, 0, 0), Vector3(0, 0, -40), FLOOR, {})
	var only: PackedStringArray = args["only"].split("+") if args.has("only") else PackedStringArray()
	for card: Dictionary in layout["cards"]:
		if not only.is_empty() and card["group"] not in only:
			continue
		var kind: int = ["flat", "puff", "strand", "glow"].find(card["kind"])
		var part := quad(vec(card["at"]), vec(card["right"]), vec(card["up"]), CARD % ("blend_add" if card["blend"] == "add" else "blend_mix"),
				{"color": vec(card["color"]), "alpha": card["alpha"], "kind": kind})
		if card["group"] in ["smoke", "smoke2", "spell", "hairlight"]:
			part.set_meta("home", part.position)
			moving.append(part)
	if only.is_empty() or "ball" in only:
		var ball: Dictionary = layout["ball"]
		var sphere := SphereMesh.new()
		sphere.radius = float(ball["radius"]) * 1.02
		sphere.height = sphere.radius * 2.0
		sphere.radial_segments = 96
		sphere.rings = 48
		var look := ShaderMaterial.new()
		var span := "LAYER_SPAN = vec2(-b - h, -b + h) * dot(VIEW_MATRIX * vec4(mat3(MODEL_MATRIX) * way, 0.0), vec4(0.0, 0.0, -1.0, 0.0));" if args.has("span") else ""
		look.shader = shader(BALL.replace("#SPAN", span))
		look.set_shader_parameter("color", vec(ball["color"]))
		look.set_shader_parameter("density", ball["density"])
		look.set_shader_parameter("radius", ball["radius"])
		sphere.material = look
		var part := MeshInstance3D.new()
		part.mesh = sphere
		part.position = vec(ball["at"])
		view.add_child(part)
	if args.get("bent", "1") == "1" and (only.is_empty() or "bent" in only):
		var bent: Dictionary = layout["bent"]
		quad(vec(bent["at"]), vec(bent["right"]), vec(bent["up"]), BENT, {"tint": vec(bent["tint"]), "waves": bent["waves"], "strength": bent["strength"]})
	place(0)
	RenderingServer.viewport_set_measure_render_time(view.get_viewport_rid(), args.has("time"))


func place(at: int) -> void:
	var t := at / 60.0 if args.has("move") else 0.0
	camera.look_at_from_position(vec(layout["camera"]["at"]) + Vector3(t * 1.2, 0, 0), vec(layout["camera"]["look"]) + Vector3(t * 1.2, 0, 0))
	for i in moving.size():
		moving[i].position = moving[i].get_meta("home") + Vector3(sin(t * 3.0) * 0.8, 0.25 * (sin(t * 2.3 + 0.2 * i) - sin(0.2 * i)), 0.0)


func _process(_delta: float) -> void:
	frame += 1
	var last := int(args.get("frames", "12"))
	if args.has("ss"):
		place(last) # The right answer: that moment, held still.
	else:
		place(frame)
	if args.has("time") and frame > 8:
		total += RenderingServer.viewport_get_measured_render_time_gpu(view.get_viewport_rid())
	if frame == last:
		await RenderingServer.frame_post_draw
		var picture := view.get_texture().get_image()
		if args.has("linear"):
			picture.convert(Image.FORMAT_RGBF)
			FileAccess.open(args["out"].get_basename() + ".bin", FileAccess.WRITE).store_buffer(picture.get_data())
		else:
			if args.has("ss"):
				picture.convert(Image.FORMAT_RGB8)
			picture.save_png(args["out"])
		if args.has("time"):
			print("ms ", total / (last - 8))
		get_tree().quit()
