extends Node3D
## A cobbled yard with a stone wall, seen from above as in an action RPG.
## Everything is made here by script. Usage:
##   godot --path project -- mode=relief out=x.png [cam=game]
## mode: flat = normal maps only, relief = Mathdot's relief, parallax = Godot's
## deep parallax (needs uv=1), real = true geometry with millions of triangles.
## Other keys: uv=1 (plain UVs in place of world triplanar), light=lamp,
## heights=true (the original heights, not those made from the normal map),
## steps=8, frames=24, move=0.02 (camera), seconds=6 (print GPU time),
## film=folder (save the last 30 frames), cache=folder (keep the stone pictures).

const CAMS := {
	"game": [Vector3(7.2, 9.9, 7.2), Vector3(0.0, 0.4, 0.0), 40.0],
	"near": [Vector3(2.6, 2.9, 2.6), Vector3(-0.3, 0.3, -0.4), 40.0],
	"eye": [Vector3(2.2, 0.9, 3.4), Vector3(-0.8, 0.5, -1.4), 50.0],
}
const SIZE := 1024
const DEPTH := 0.05 # Meters.
const FLOOR_METERS := 4.0
const WALL_METERS := 3.0

var a := {}


func value(key: String, fallback: String) -> String:
	return a.get(key, fallback)


## The height of rounded stones with joints between them, and each stone's shade.
func cobble(u: float, v: float, across: int) -> Vector2:
	var p := Vector2(u, v) * across
	var cell := p.floor()
	var nearest := 9.0
	var second := 9.0
	var shade := 0.0
	var tilt := 0.0
	for y in range(-1, 2):
		for x in range(-1, 2):
			var c := cell + Vector2(x, y)
			var h := hash(Vector2i(posmod(int(c.x), across), posmod(int(c.y), across)))
			var spot := c + Vector2(0.2 + 0.6 * float(h % 997) / 997.0, 0.2 + 0.6 * float((h >> 10) % 991) / 991.0)
			var d := p.distance_to(spot)
			if d < nearest:
				second = nearest
				nearest = d
				shade = float((h >> 5) % 101) / 101.0
				tilt = (p - spot).dot(Vector2(shade - 0.5, 0.5 - shade)) * 0.5
			elif d < second:
				second = d
	return Vector2(clampf(smoothstep(0.03, 0.3, second - nearest) * (0.7 + 0.3 * shade + tilt), 0.0, 1.0), shade)


## Returns [albedo, normal, height] images.
func stone(across: int, meters: float, color: Color) -> Array[Image]:
	var file := "%s/stone-%d.dat" % [value("cache", "user:/"), across]
	if FileAccess.file_exists(file):
		return FileAccess.open(file, FileAccess.READ).get_var(true)
	var noise := FastNoiseLite.new()
	noise.seed = 5
	noise.frequency = 0.02
	noise.fractal_octaves = 5
	var grain := noise.get_seamless_image(SIZE, SIZE)
	var heights := PackedFloat32Array()
	heights.resize(SIZE * SIZE)
	var albedo := Image.create(SIZE, SIZE, false, Image.FORMAT_RGB8)
	for y in SIZE:
		for x in SIZE:
			var s := cobble(float(x) / SIZE, float(y) / SIZE, across)
			var g := grain.get_pixel(x, y).r
			heights[y * SIZE + x] = clampf(s.x * 0.92 + g * 0.08, 0.0, 1.0)
			var light := 0.6 + 0.3 * s.y + 0.35 * (g - 0.5)
			albedo.set_pixel(x, y, Color(color.r * light, color.g * light, color.b * light))
	var normal := Image.create(SIZE, SIZE, false, Image.FORMAT_RGB8)
	var k := DEPTH / meters * SIZE * 0.5
	for y in SIZE:
		for x in SIZE:
			var dx := (heights[y * SIZE + (x + 1) % SIZE] - heights[y * SIZE + posmod(x - 1, SIZE)]) * k
			var dy := (heights[((y + 1) % SIZE) * SIZE + x] - heights[posmod(y - 1, SIZE) * SIZE + x]) * k
			var n := Vector3(-dx, dy, 1.0).normalized()
			normal.set_pixel(x, y, Color(n.x * 0.5 + 0.5, n.y * 0.5 + 0.5, n.z * 0.5 + 0.5))
	var height := Image.create_from_data(SIZE, SIZE, false, Image.FORMAT_RF, heights.to_byte_array())
	var maps: Array[Image] = [albedo, normal, height]
	FileAccess.open(file, FileAccess.WRITE).store_var(maps, true)
	return maps


func material(maps: Array[Image], meters: float) -> StandardMaterial3D:
	var mode := value("mode", "relief")
	var height := maps[2]
	var depth := DEPTH
	if mode == "relief" and value("heights", "made") == "made":
		var made: Dictionary = ClassDB.class_call_static("MathdotTexture", "height_from_normal", maps[1])
		height = made.image
		depth = made.depth * meters
		print("Depth from the normal map: %.4f m, really %.4f m" % [depth, DEPTH])
	for i in 2:
		if not maps[i].has_mipmaps():
			maps[i].generate_mipmaps(i == 1)
	if not height.has_mipmaps():
		height.generate_mipmaps()
	var m := StandardMaterial3D.new()
	m.albedo_texture = ImageTexture.create_from_image(maps[0])
	m.roughness = 0.8
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.uv1_scale = Vector3.ONE / meters
	if mode == "real":
		return m # The mesh has the normals.
	m.normal_enabled = true
	m.normal_texture = ImageTexture.create_from_image(maps[1])
	if value("uv", "0") == "0":
		m.uv1_triplanar = true
		m.uv1_world_triplanar = true
	if mode == "relief":
		m.heightmap_enabled = true
		m.heightmap_texture = ImageTexture.create_from_image(height)
		m.set("heightmap_relief", true)
		m.set("heightmap_relief_depth", depth)
		m.set("heightmap_relief_steps", int(value("steps", "8")))
		m.set("heightmap_relief_shade", float(value("shade", "0.25")))
	elif mode == "parallax":
		m.heightmap_enabled = true
		m.heightmap_deep_parallax = true
		m.heightmap_scale = DEPTH / meters * 100.0
		m.heightmap_texture = ImageTexture.create_from_image(height)
	return m


## A flat piece of wall or floor: `right` and `up` in meters. For mode=real it
## is a fine grid pushed in by the heights.
func sheet(corner: Vector3, right: Vector3, up: Vector3, m: Material, height: Image, meters: float) -> void:
	var n := right.cross(up).normalized()
	var real := value("mode", "relief") == "real"
	var cols := int(right.length() * 100.0) if real else 1
	var rows := int(up.length() * 100.0) if real else 1
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var tangents := PackedFloat32Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	var ax := right.normalized()
	var ay := up.normalized()
	var data := height.get_data().to_float32_array()
	var at := func(uv: Vector2) -> float:
		return data[posmod(int(uv.y / meters * SIZE), SIZE) * SIZE + posmod(int(uv.x / meters * SIZE), SIZE)]
	for r in rows + 1:
		for c in cols + 1:
			var p := corner + right * (float(c) / cols) + up * (float(r) / rows)
			# The same place on the texture as world triplanar mapping gives.
			var uv := Vector2(p.x, p.z) if absf(n.y) > 0.5 else (Vector2(p.x, -p.y) if absf(n.z) > 0.5 else Vector2(-p.z, -p.y))
			var normal := n
			if real:
				var e := 0.006
				var hx: float = (at.call(uv + Vector2(e, 0)) - at.call(uv - Vector2(e, 0))) / (2.0 * e) * DEPTH
				var hy: float = (at.call(uv + Vector2(0, e)) - at.call(uv - Vector2(0, e))) / (2.0 * e) * DEPTH
				normal = (n - ax * hx + ay * hy).normalized()
				p -= n * (1.0 - at.call(uv)) * DEPTH
			points.append(p)
			normals.append(normal)
			tangents.append_array([ax.x, ax.y, ax.z, 1.0])
			uvs.append(uv)
	for r in rows:
		for c in cols:
			var i := r * (cols + 1) + c
			index.append_array([i, i + cols + 1, i + 1, i + 1, i + cols + 1, i + cols + 2])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	add_child(mi)


func thing(mesh: Mesh, color: Color, at: Vector3) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.7
	mi.material_override = m
	mi.position = at
	add_child(mi)


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]
	var floor_maps := stone(11, FLOOR_METERS, Color(0.62, 0.57, 0.50))
	var wall_maps := stone(7, WALL_METERS, Color(0.66, 0.60, 0.50))
	var floor_material := material(floor_maps, FLOOR_METERS)
	var wall_material := material(wall_maps, WALL_METERS)
	sheet(Vector3(-5.1, 0, 6), Vector3(11.1, 0, 0), Vector3(0, 0, -11.1), floor_material, floor_maps[2], FLOOR_METERS)
	sheet(Vector3(-5.1, -0.1, -5), Vector3(11.1, 0, 0), Vector3(0, 3.1, 0), wall_material, wall_maps[2], WALL_METERS)
	sheet(Vector3(-5, -0.1, 6), Vector3(0, 0, -11.1), Vector3(0, 3.1, 0), wall_material, wall_maps[2], WALL_METERS)
	# A pillar with relief on two sides, a barrel, and somebody.
	sheet(Vector3(1.0, 0, -0.8), Vector3(0.9, 0, 0), Vector3(0, 1.6, 0), wall_material, wall_maps[2], WALL_METERS)
	sheet(Vector3(1.9, 0, -0.8), Vector3(0, 0, -0.9), Vector3(0, 1.6, 0), wall_material, wall_maps[2], WALL_METERS)
	sheet(Vector3(1.0, 1.6, -0.8), Vector3(0.9, 0, 0), Vector3(0, 0, -0.9), wall_material, wall_maps[2], WALL_METERS)
	var barrel := CylinderMesh.new()
	barrel.top_radius = 0.3
	barrel.bottom_radius = 0.27
	barrel.height = 0.95
	thing(barrel, Color(0.32, 0.18, 0.09), Vector3(-1.6, 0.47, -0.6))
	thing(barrel, Color(0.32, 0.18, 0.09), Vector3(-2.1, 0.47, -1.2))
	var body := CapsuleMesh.new()
	body.radius = 0.22
	body.height = 1.75
	thing(body, Color(0.5, 0.07, 0.06), Vector3(-0.3, 0.87, 0.5))

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.35, 0.45, 0.6)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.72, 1.0)
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.ssao_radius = 0.8
	env.ssao_intensity = 3.0
	if value("light", "sun") == "sun":
		env.ambient_light_energy = 0.35
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(float(value("sun", "-40")), -60, 0)
		sun.light_color = Color(1.0, 0.93, 0.8)
		sun.light_energy = 2.6
		sun.shadow_enabled = true
		sun.light_angular_distance = 0.5
		sun.directional_shadow_max_distance = 30.0
		add_child(sun)
	else:
		env.ambient_light_energy = 0.12
		for at: Vector3 in [Vector3(-4.3, 1.9, -1.5), Vector3(2.8, 1.4, -4.2), Vector3(0.6, 1.2, 1.6)]:
			var lamp := OmniLight3D.new()
			lamp.position = at
			lamp.light_color = Color(1.0, 0.74, 0.48)
			lamp.light_energy = 2.5
			lamp.omni_range = 8.0
			add_child(lamp)
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)

	var c: Array = CAMS[value("cam", "game")]
	var cam := Camera3D.new()
	add_child(cam)
	cam.look_at_from_position(c[0] + c[1], c[1])
	cam.fov = c[2]
	cam.current = true
	get_viewport().use_taa = value("taa", "1") == "1"
	if a.has("debug"):
		get_viewport().debug_draw = int(a.debug) as Viewport.DebugDraw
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
	print("GPU ms per frame: %.3f (middle of %d frames), mode %s" % [times[times.size() / 2] if times else 0.0, times.size(), value("mode", "relief")])
