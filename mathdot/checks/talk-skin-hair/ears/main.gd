extends Node3D
## A head and a hand made by script, to see how light spreads inside skin. Usage:
##   godot --path project -- mode=new out=x.png [cam=face]
## mode: none = hard surface, godot = Godot's skin, new = Mathdot's skin (the
## script shot.sh turns on the project setting).
## Other keys: cam=face, talk or game, strength=1, through=0 (no light
## through ears and fingers), light=side or back, plain=1
## (one color, no picture), frames=24, move=0.002 (camera), seconds=6 (print GPU
## time), film=folder (save the last 30 frames), export=x.glb (for the path tracer).

const CAMS := {
	"face": [Vector3(0.16, 0.02, 0.62), Vector3(0.0, -0.01, 0.02), 25.0],
	"talk": [Vector3(0.7, 0.35, 2.2), Vector3(0.0, -0.08, 0.0), 25.0],
	"game": [Vector3(5.0, 9.0, 9.0), Vector3(0.0, -0.1, 0.0), 40.0],
}

var a := {}


func value(key: String, fallback: String) -> String:
	return a.get(key, fallback)


func egg(p: Vector3, c: Vector3, r: Vector3) -> float:
	var q := (p - c) / r
	var k := q.length()
	return k * (k - 1.0) / maxf((q / r).length(), 0.0001)


func rod(p: Vector3, from: Vector3, to: Vector3, r0: float, r1: float) -> float:
	var ab := to - from
	var t := clampf((p - from).dot(ab) / ab.length_squared(), 0.0, 1.0)
	return p.distance_to(from + ab * t) - lerpf(r0, r1, t)


func blend(x: float, y: float, k: float) -> float:
	var h := maxf(k - absf(x - y), 0.0) / k
	return minf(x, y) - h * h * k * 0.25


## The distance to the surface of the head, in meters.
func head(p: Vector3) -> float:
	var q := Vector3(absf(p.x), p.y, p.z)
	var d := egg(q, Vector3(0, 0.03, -0.012), Vector3(0.077, 0.1, 0.094))
	d = blend(d, egg(q, Vector3(0, -0.055, 0.022), Vector3(0.054, 0.052, 0.058)), 0.03)
	d = blend(d, egg(q, Vector3(0, -0.15, -0.02), Vector3(0.053, 0.09, 0.053)), 0.03)
	d = blend(d, egg(q, Vector3(0.02, 0.03, 0.068), Vector3(0.036, 0.01, 0.016)), 0.018)
	d = blend(d, egg(q, Vector3(0.036, -0.02, 0.056), Vector3(0.024, 0.022, 0.022)), 0.02)
	d = blend(d, egg(q, Vector3(0, -0.092, 0.066), Vector3(0.018, 0.014, 0.014)), 0.02)
	d = -blend(-d, egg(q, Vector3(0.031, 0.007, 0.094), Vector3(0.017, 0.012, 0.02)), 0.014)
	d = blend(d, egg(q, Vector3(0.031, 0.007, 0.0685), Vector3(0.0135, 0.0115, 0.0125)), 0.004)
	d = blend(d, rod(q, Vector3(0, 0.02, 0.08), Vector3(0, -0.019, 0.1), 0.007, 0.012), 0.02)
	d = blend(d, egg(q, Vector3(0.0125, -0.023, 0.094), Vector3(0.0075, 0.007, 0.009)), 0.007)
	d = blend(d, egg(q, Vector3(0, -0.049, 0.084), Vector3(0.024, 0.0058, 0.01)), 0.007)
	d = blend(d, egg(q, Vector3(0, -0.061, 0.082), Vector3(0.02, 0.0068, 0.011)), 0.007)
	d = -blend(-d, egg(q, Vector3(0, -0.0552, 0.098), Vector3(0.024, 0.0012, 0.01)), 0.003)
	return d


func ear(p: Vector3) -> float:
	var d := egg(p, Vector3.ZERO, Vector3(0.0055, 0.032, 0.02))
	d = -blend(-d, egg(p, Vector3(0.006, 0.004, 0.003), Vector3(0.0055, 0.018, 0.01)), 0.004)
	return blend(d, rod(p, Vector3(0.001, 0.03, 0.0), Vector3(0.001, 0.0, -0.019), 0.0035, 0.003), 0.004)


func finger(p: Vector3) -> float:
	var d := rod(p, Vector3(0, -0.035, 0), Vector3(0, 0.035, 0.002), 0.0085, 0.007)
	return blend(d, egg(p, Vector3(0, 0.0, 0), Vector3(0.0092, 0.007, 0.0092)), 0.006)


## A closed mesh around the origin: from inside, go out in each direction until
## the surface. Good enough for a head, an ear or a finger.
func shell(distance: Callable, rows: int, reach: float, material: Material, at: Transform3D) -> void:
	var cols := rows * 2
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for y in rows + 1:
		for x in cols + 1:
			var v := float(y) / rows
			var u := float(x) / cols
			var d := Vector3(sin(v * PI) * sin(u * TAU), cos(v * PI), sin(v * PI) * cos(u * TAU))
			var low := 0.0
			var high := reach
			for i in 18:
				var middle := (low + high) * 0.5
				if distance.call(d * middle) < 0.0:
					low = middle
				else:
					high = middle
			var p := d * low
			var e := 0.0006
			var n := Vector3(distance.call(p + Vector3(e, 0, 0)) - distance.call(p - Vector3(e, 0, 0)), distance.call(p + Vector3(0, e, 0)) - distance.call(p - Vector3(0, e, 0)), distance.call(p + Vector3(0, 0, e)) - distance.call(p - Vector3(0, 0, e))).normalized()
			points.append(p)
			normals.append(n)
			uvs.append(Vector2(u, v))
	for y in rows:
		for x in cols:
			var i := y * (cols + 1) + x
			index.append_array([i, i + 1, i + cols + 1, i + 1, i + cols + 2, i + cols + 1])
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
	mi.transform = at
	add_child(mi)


## Skin with blotches and freckles, darker lips and brows.
func skin_picture() -> Image:
	var file := "%s/skin.png" % value("cache", "user:/")
	if FileAccess.file_exists(file):
		return Image.load_from_file(file)
	var noise := FastNoiseLite.new()
	noise.seed = 4
	noise.frequency = 0.012
	noise.fractal_octaves = 5
	var image := Image.create(2048, 1024, false, Image.FORMAT_RGB8)
	for y in 1024:
		for x in 2048:
			var d := Vector3(sin(y / 1024.0 * PI) * sin(x / 2048.0 * TAU), cos(y / 1024.0 * PI), sin(y / 1024.0 * PI) * cos(x / 2048.0 * TAU))
			var n := noise.get_noise_3dv(d * 200.0)
			var spots := smoothstep(0.42, 0.5, noise.get_noise_3dv(d * 900.0 + Vector3(50, 0, 0)))
			var c := Color(0.72, 0.5, 0.39).lerp(Color(0.68, 0.42, 0.33), clampf(0.5 + n, 0.0, 1.0)).lerp(Color(0.45, 0.27, 0.19), spots * 0.6)
			image.set_pixel(x, y, c)
	image.save_png(file)
	return image


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]
	var m := StandardMaterial3D.new()
	m.resource_name = "skin"
	m.albedo_color = Color(0.7, 0.46, 0.36)
	if value("plain", "0") == "0":
		m.albedo_color = Color.WHITE
		var image := skin_picture()
		image.generate_mipmaps()
		m.albedo_texture = ImageTexture.create_from_image(image)
	m.roughness = 0.45
	m.metallic_specular = 0.5
	if value("mode", "new") != "none":
		m.subsurf_scatter_enabled = true
		m.subsurf_scatter_skin_mode = true
		m.subsurf_scatter_strength = float(value("strength", "1"))
		if value("through", "1") == "1":
			m.subsurf_scatter_transmittance_enabled = true
			m.subsurf_scatter_transmittance_depth = float(value("depth", "0.00825")) # The profile then is in millimeters.
	shell(head, 180, 0.25, m, Transform3D.IDENTITY)
	for s in [-1.0, 1.0]:
		shell(ear, 40, 0.05, m, Transform3D(Basis(Vector3.UP, s * 0.35 + (0.0 if s > 0.0 else PI)), Vector3(s * 0.081, 0.0, -0.012)))
	for i in 4:
		shell(finger, 40, 0.06, m, Transform3D(Basis(Vector3.BACK, 0.35 - i * 0.05), Vector3(-0.085 + i * 0.019, -0.085 + 0.004 * i, 0.1 - 0.004 * i)))

	if a.has("export"):
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_scene(self, state)
		doc.write_to_filesystem(state, a.export)
		get_tree().quit()
		return

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.25, 0.28, 0.33)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.25, 0.28, 0.33)
	env.ambient_light_energy = 1.0
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.ssao_enabled = true
	env.ssao_radius = 0.05
	env.ssao_intensity = 2.0
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-25, 65 if value("light", "side") == "side" else 150, 0)
	sun.light_energy = 2.2
	sun.shadow_enabled = true
	sun.shadow_bias = 0.01
	sun.shadow_normal_bias = 0.3
	sun.light_angular_distance = 0.5
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 1.2 if value("cam", "face") == "face" else 20.0
	if value("lamp","sun")=="sun": add_child(sun)
	else:
		var l: Light3D = SpotLight3D.new() if a.lamp=="spot" else OmniLight3D.new()
		l.transform=sun.transform; l.position=sun.basis.z*1.2; l.light_energy=2.2*1.44; l.shadow_enabled=true; l.shadow_bias=.01; l.shadow_normal_bias=.3
		if a.lamp=="spot": l.spot_range=8.0; l.spot_attenuation=2.0; l.spot_angle=20.0
		else: l.omni_range=8.0; l.omni_attenuation=2.0
		add_child(l); get_viewport().positional_shadow_atlas_size=8192; get_viewport().positional_shadow_atlas_16_bits=false; get_viewport().set_positional_shadow_atlas_quadrant_subdiv(0,Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1)

	var c: Array = CAMS[value("cam", "face")]
	var cam := Camera3D.new()
	cam.near = 0.05
	cam.far = 60.0
	add_child(cam)
	cam.look_at_from_position(c[0], c[1])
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
