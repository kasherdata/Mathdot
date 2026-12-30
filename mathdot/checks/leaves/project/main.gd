extends Node3D
## A few trees, bushes and grass, seen from above as in an action RPG.
## Everything is made here by script. Usage:
##   godot --path project -- mode=new out=x.png [cam=game]
## mode: plain = no light through leaves, backlight = Godot's backlight,
## sss = Godot's backlight and transmittance, new = Mathdot's leaves.
## Other keys: sun=back or front, light=lamp, depth=0.4, thick=1 (leaves as thin closed shells),
## frames=24, move=0.02 (camera), seconds=6 (print GPU time), film=folder
## (save the last 30 frames), export=x.glb (for the path tracer).

const CAMS := {
	"game": [Vector3(7.2, 9.9, 7.2), Vector3(0.0, 1.6, 0.0), 40.0],
	"near": [Vector3(2.8, 2.6, 2.8), Vector3(1.6, 0.6, 1.6), 45.0],
}
const SKY := Color(0.62, 0.72, 0.88)

var a := {}
var rng := RandomNumberGenerator.new()
var points: PackedVector3Array
var normals: PackedVector3Array
var uvs: PackedVector2Array
var index: PackedInt32Array


func value(key: String, fallback: String) -> String:
	return a.get(key, fallback)


## A bent leaf that starts at `at` and grows along `along`; `up` is its top side.
func leaf(at: Vector3, along: Vector3, up: Vector3, length: float, width: float, droop: float) -> void:
	along = along.normalized()
	var side := along.cross(up).normalized()
	up = side.cross(along).normalized()
	var layers := 2 if value("thick", "0") == "1" else 1
	for layer in layers:
		var first := points.size()
		var out := up if layer == 0 else -up
		for i in 5:
			var t := i / 4.0
			var w := width * 0.5 * sin(PI * clampf(0.08 + t * 0.92, 0.0, 1.0)) * (1.25 - 0.5 * t)
			var bend := droop * t * t
			var middle := at + along * length * t * (1.0 - 0.3 * droop * t) - Vector3.UP * length * bend * 0.5
			var slope := (along - Vector3.UP * droop * t).normalized()
			var face := side.cross(slope).normalized() * (1.0 if layer == 0 else -1.0)
			var lift := out * 0.006 * (layers - 1)
			for s in [-1.0, 0.0, 1.0]:
				points.append(middle + side * w * s + face * absf(s) * w * 0.25 * (1.0 if layer == 0 else -1.0) + lift)
				normals.append((face - side * s * 0.25 * (1.0 if layer == 0 else -1.0)).normalized())
				uvs.append(Vector2(0.75 + 0.22 * s, 0.03 + 0.94 * t))
		for i in 4:
			for s in 2:
				var q := first + i * 3 + s
				if layer == 0:
					index.append_array([q, q + 3, q + 1, q + 1, q + 3, q + 4])
				else:
					index.append_array([q, q + 1, q + 3, q + 1, q + 4, q + 3])


func stick(from: Vector3, to: Vector3, r0: float, r1: float) -> void:
	var along := (to - from).normalized()
	var x := along.cross(Vector3(0.31, 0.2, 0.93)).normalized()
	var z := along.cross(x)
	var first := points.size()
	for i in 2:
		for k in 9:
			var angle := TAU * k / 8.0
			var n := x * cos(angle) + z * sin(angle)
			points.append((from if i == 0 else to) + n * (r0 if i == 0 else r1))
			normals.append(n)
			uvs.append(Vector2(0.02 + 0.46 * k / 8.0, i * from.distance_to(to)))
	for k in 8:
		var q := first + k
		index.append_array([q, q + 9, q + 1, q + 1, q + 9, q + 10])


func finish(name_: String, material: Material) -> void:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, material)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.name = name_
	add_child(mi)
	points = PackedVector3Array()
	normals = PackedVector3Array()
	uvs = PackedVector2Array()
	index = PackedInt32Array()


func tree(at: Vector3, height: float, radius: float, leaves: int) -> void:
	stick(at, at + Vector3(0.1, height * 0.6, 0.0), 0.17, 0.1)
	var top := at + Vector3(0.1, height * 0.6, 0.0)
	var centers: Array[Vector3] = []
	for i in 9:
		var angle := i * 2.4
		var c := top + Vector3(cos(angle) * radius * 0.62, height * (0.02 + 0.3 * rng.randf()), sin(angle) * radius * 0.62)
		if i == 8:
			c = top + Vector3(0, height * 0.32, 0)
		stick(top - Vector3(0, 0.3, 0), c, 0.06, 0.02)
		centers.append(c)
	for i in leaves:
		var c := centers[i % centers.size()]
		var d := Vector3(rng.randfn(), rng.randfn() * 0.7 + 0.25, rng.randfn()).normalized()
		var p := c + d * radius * 0.5 * pow(rng.randf(), 0.4)
		leaf(p, d + Vector3(rng.randf() - 0.5, -0.5, rng.randf() - 0.5), Vector3.UP + d * 0.5, 0.24 + 0.1 * rng.randf(), 0.13, 0.5)


func bush(at: Vector3, size: float, leaves: int) -> void:
	for i in leaves:
		var angle := i * 2.4 + rng.randf() * 0.4
		var rise := 0.45 + 0.9 * float(i) / leaves
		var d := Vector3(cos(angle), rise, sin(angle)).normalized()
		var p := at + d * size * (0.55 + 0.35 * rng.randf())
		stick(at, p, 0.018, 0.01)
		leaf(p, Vector3(d.x, 0.15, d.z), Vector3.UP + d * 0.4, size * 0.75, size * 0.55, 0.7)


func grass(at: Vector3, count: int, spread: float) -> void:
	for i in count:
		var p := at + Vector3(rng.randfn() * spread, 0, rng.randfn() * spread)
		var d := Vector3(rng.randfn() * 0.4, 1.0, rng.randfn() * 0.4)
		leaf(p, d, Vector3(rng.randfn(), 0.1, rng.randfn()), 0.3 + 0.25 * rng.randf(), 0.022, 0.6)


## Bark on the left half and leaf on the right, as on a model with one picture.
func make_pictures() -> Array[Image]:
	var noise := FastNoiseLite.new()
	noise.seed = 3
	noise.frequency = 0.04
	var color := Image.create(512, 512, false, Image.FORMAT_RGB8)
	var light := Image.create(512, 512, false, Image.FORMAT_RGB8)
	for y in 512:
		for x in 512:
			var n := noise.get_noise_2d(x * (4.0 if x < 256 else 1.0), y) * 0.5 + 0.5
			if x < 256:
				color.set_pixel(x, y, Color(0.36, 0.27, 0.19) * (0.7 + 0.5 * n))
				light.set_pixel(x, y, Color.BLACK)
			else:
				var u := absf(x - 384.0) / 128.0
				var v := y / 512.0
				var vein := maxf(1.0 - u * 22.0, 0.7 * maxf(1.0 - absf(fposmod(v * 9.0 - u * 2.2, 1.0) - 0.5) * 16.0, 0.0))
				vein = clampf(vein, 0.0, 1.0)
				# What comes back from a leaf, and what goes through: more yellow, less at the veins.
				var c := Color(0.30, 0.44, 0.16).lerp(Color(0.5, 0.58, 0.3), vein * 0.5) * (0.8 + 0.4 * n)
				var t := Color(0.34, 0.46, 0.09) * (0.85 + 0.3 * n) * (1.0 - 0.55 * vein)
				color.set_pixel(x, y, c)
				light.set_pixel(x, y, t)
	return [color, light]


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]
	rng.seed = 7
	var mode := value("mode", "new")
	var pictures := make_pictures()
	if a.has("light"):
		pictures[1].save_png(a.light)
	var m := StandardMaterial3D.new()
	m.resource_name = "plant"
	pictures[0].generate_mipmaps()
	m.albedo_texture = ImageTexture.create_from_image(pictures[0])
	m.roughness = 0.55
	m.cull_mode = BaseMaterial3D.CULL_DISABLED if value("thick", "0") == "0" else BaseMaterial3D.CULL_BACK
	if mode == "backlight" or mode == "sss":
		# BACKLIGHT is multiplied by the color, so it holds light / color.
		var ratio := Image.create(512, 512, false, Image.FORMAT_RGB8)
		for y in 512:
			for x in range(256, 512):
				var c := pictures[0].get_pixel(x, y).srgb_to_linear()
				var t := pictures[1].get_pixel(x, y).srgb_to_linear()
				ratio.set_pixel(x, y, Color(minf(t.r / c.r, 1.0), minf(t.g / c.g, 1.0), minf(t.b / c.b, 1.0)).linear_to_srgb())
		ratio.generate_mipmaps()
		m.backlight_enabled = true
		m.backlight = Color.BLACK
		m.backlight_texture = ImageTexture.create_from_image(ratio)
	if mode == "sss":
		m.subsurf_scatter_enabled = true
		m.subsurf_scatter_strength = 0.05
		m.subsurf_scatter_transmittance_enabled = true
		m.subsurf_scatter_transmittance_color = Color(1, 1, 1, float(value("amount", "1")))
		m.subsurf_scatter_transmittance_depth = float(value("depth", "4"))
	if mode == "new":
		m.set("leaves_enabled", true)
		m.set("leaves_depth", float(value("depth", "0.4")))

	tree(Vector3(-1.6, 0, -1.2), 5.2, 1.9, 1500)
	finish("tree", m)
	tree(Vector3(2.4, 0, -3.0), 4.2, 1.5, 1100)
	finish("tree2", m)
	for p: Vector3 in [Vector3(1.6, 0, 1.6), Vector3(0.4, 0, 2.7), Vector3(-2.7, 0, 2.0), Vector3(3.6, 0, 0.2)]:
		bush(p, 0.85, 22)
		finish("bush", m)
	for i in 14:
		grass(Vector3(rng.randf_range(-4.0, 4.5), 0, rng.randf_range(-4.0, 4.5)), 60, 0.3)
	finish("grass", m)

	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(40, 40)
	ground.mesh = plane
	var soil := StandardMaterial3D.new()
	soil.resource_name = "soil"
	soil.albedo_color = Color(0.45, 0.38, 0.29)
	soil.roughness = 1.0
	plane.material = soil
	add_child(ground)

	if a.has("export"):
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_scene(self, state)
		doc.write_to_filesystem(state, a.export)
		get_tree().quit()
		return

	var env := Environment.new()
	# The same sky as the path tracer, and below it the light that the sunlit ground sends back.
	var soil_light := soil.albedo_color.srgb_to_linear() * (Color(1.0, 0.94, 0.84).srgb_to_linear() * 3.0 * sin(deg_to_rad(42.0)) + SKY.srgb_to_linear() * 0.55)
	var sky_shader := Shader.new()
	sky_shader.code = "shader_type sky; uniform vec3 up; uniform vec3 down; void sky() { COLOR = EYEDIR.y > 0.0 ? up : down; }"
	var sky_material := ShaderMaterial.new()
	sky_material.shader = sky_shader
	var up := SKY.srgb_to_linear() * 0.55
	sky_material.set_shader_parameter("up", Vector3(up.r, up.g, up.b))
	sky_material.set_shader_parameter("down", Vector3(soil_light.r, soil_light.g, soil_light.b))
	env.sky = Sky.new()
	env.sky.sky_material = sky_material
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.ssao_enabled = true
	env.ssao_radius = float(value("ao", "0.7"))
	env.ssao_intensity = float(value("aoi", "4.0"))
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -148 if value("sun", "back") == "back" else 20, 0)
	sun.light_color = Color(1.0, 0.94, 0.84)
	sun.light_energy = 3.0
	sun.shadow_enabled = true
	sun.light_angular_distance = 0.5
	sun.directional_shadow_max_distance = 40.0
	if value("light", "sun") == "sun":
		add_child(sun)
	else:
		sun.free()
		env.background_energy_multiplier = 0.1
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(-0.6, 1.3, 0.4)
		lamp.light_color = Color(1.0, 0.78, 0.5)
		lamp.light_energy = 5.0
		lamp.omni_range = 7.0
		lamp.shadow_enabled = true
		add_child(lamp)

	var c: Array = CAMS[value("cam", "game")]
	var cam := Camera3D.new()
	add_child(cam)
	cam.look_at_from_position(c[0] + c[1], c[1])
	cam.fov = c[2]
	cam.current = true
	get_viewport().use_taa = value("taa", "1") == "1"
	var frames := int(value("frames", "24"))
	var move := float(value("move", "0"))
	cam.position -= cam.basis.x * move * frames
	for i in frames:
		cam.position += cam.basis.x * move
		await RenderingServer.frame_post_draw
		if a.has("film") and i >= frames - 30:
			get_viewport().get_texture().get_image().save_png("%s/%03d.png" % [a.film, i])
	if a.has("out"):
		get_viewport().get_texture().get_image().save_png(a.out)
	if a.has("seconds"):
		await measure(float(a.seconds))
	get_tree().quit()


## Prints the middle GPU time of a frame.
func measure(seconds: float) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var times: Array[float] = []
	var end := Time.get_ticks_msec() + int((seconds + 2.0) * 1000.0)
	while Time.get_ticks_msec() < end:
		await RenderingServer.frame_post_draw
		if Time.get_ticks_msec() > end - int(seconds * 1000.0):
			times.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
	times.sort()
	print("GPU ms per frame: %.3f (middle of %d frames), mode %s" % [times[times.size() / 2] if times else 0.0, times.size(), value("mode", "new")])
