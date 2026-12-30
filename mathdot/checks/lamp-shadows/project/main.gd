extends Node3D
## A dungeon room lit only by lamps, seen from above as in an action RPG.
## Everything is made here by script. Usage:
##   godot --path project -- mode=maps out=x.png [cam=game] [frames=40] [size=1280x720]
## mode: none = lamps without shadows, maps = a shadow map for every lamp (what
## it should look like), new = Mathdot's lamp shadows.
## Other keys: lamps=24 (how many), move=0.02 (camera, meters per frame),
## walk=0.03 (people, meters per frame), seconds=6 (measure and print GPU time),
## film=folder (save the last 60 frames), solo=1 (two lamps), all=1 (all 20),
## spot=1 (spot lights), fog=0.06 (fog that the lamps light up).

## Eye relative to the place looked at, that place, field of view.
const CAMS := {
	"game": [Vector3(7.2, 9.9, 7.2), Vector3(0.0, 0.6, 0.0), 40.0],
	"close": [Vector3(4.3, 5.4, 4.3), Vector3(-0.6, 0.8, 0.4), 40.0],
	"eye": [Vector3(3.6, 1.0, 5.2), Vector3(-1.0, 0.9, -0.6), 55.0],
}

var a := {}
var people: Array[Node3D] = []
var lights: Array[Light3D] = []


func value(key: String, fallback: String) -> String:
	return a.get(key, fallback)


# --- Textures ---

## Stones of different heights with joints between them: x, y = the stone's
## number, returned as [height 0..1, stone's shade 0..1].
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
			var wrapped := Vector2i(posmod(int(c.x), across), posmod(int(c.y), across))
			var h := hash(wrapped)
			var spot := c + Vector2(0.2 + 0.6 * float(h % 997) / 997.0, 0.2 + 0.6 * float((h >> 10) % 991) / 991.0)
			var d := p.distance_to(spot)
			if d < nearest:
				second = nearest
				nearest = d
				shade = float((h >> 5) % 101) / 101.0
				tilt = (p - spot).dot(Vector2(shade - 0.5, 0.5 - shade)) * 0.6
			elif d < second:
				second = d
	var edge := second - nearest
	var top := 0.55 + 0.35 * shade + tilt
	return Vector2(clampf(smoothstep(0.02, 0.22, edge) * top, 0.0, 1.0), shade)


func stone_material(across: int, meters: float, color: Color) -> StandardMaterial3D:
	var size := 512
	var noise := FastNoiseLite.new()
	noise.seed = 5
	noise.frequency = 0.03
	noise.fractal_octaves = 5
	var grain := noise.get_seamless_image(size, size)
	var heights := PackedFloat32Array()
	heights.resize(size * size)
	var albedo := Image.create(size, size, false, Image.FORMAT_RGB8)
	for y in size:
		for x in size:
			var stone := cobble(float(x) / size, float(y) / size, across)
			var g := grain.get_pixel(x, y).r
			heights[y * size + x] = stone.x * 0.9 + g * 0.1
			var light := (0.55 + 0.35 * stone.y + 0.35 * (g - 0.5)) * lerpf(0.45, 1.0, clampf(stone.x * 2.5, 0.0, 1.0))
			albedo.set_pixel(x, y, Color(color.r * light, color.g * light, color.b * (light * 0.96 + 0.02)))
	var normal := Image.create(size, size, false, Image.FORMAT_RGB8)
	var depth := 0.03 / meters * size # Three centimeters deep.
	for y in size:
		for x in size:
			var dx := (heights[y * size + (x + 1) % size] - heights[y * size + posmod(x - 1, size)]) * 0.5 * depth
			var dy := (heights[((y + 1) % size) * size + x] - heights[posmod(y - 1, size) * size + x]) * 0.5 * depth
			var n := Vector3(-dx, dy, 1.0).normalized()
			normal.set_pixel(x, y, Color(n.x * 0.5 + 0.5, n.y * 0.5 + 0.5, n.z * 0.5 + 0.5))
	albedo.generate_mipmaps()
	normal.generate_mipmaps(true)
	var m := StandardMaterial3D.new()
	m.albedo_texture = ImageTexture.create_from_image(albedo)
	m.normal_enabled = true
	m.normal_texture = ImageTexture.create_from_image(normal)
	m.roughness = 0.75
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE / meters
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m


func plain(color: Color, rough: float, metal := 0.0, glow := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	m.metallic = metal
	if glow > 0.0:
		m.emission_enabled = true
		m.emission = color
		m.emission_energy_multiplier = glow
	return m


# --- Things ---

func add(mesh: Mesh, m: Material, at: Vector3, parent: Node3D = self, turn := Vector3.ZERO, shadow := true) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.position = at
	mi.rotation = turn
	if not shadow:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


func box(size: Vector3, m: Material, at: Vector3, parent: Node3D = self, turn := 0.0) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return add(mesh, m, at, parent, Vector3(0, turn, 0))


func round_thing(top: float, bottom: float, height: float, m: Material, at: Vector3, parent: Node3D = self) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = top
	mesh.bottom_radius = bottom
	mesh.height = height
	return add(mesh, m, at, parent)


func limb(from: Vector3, to: Vector3, thick: float, m: Material, parent: Node3D) -> void:
	var mesh := CapsuleMesh.new()
	mesh.radius = thick
	mesh.height = from.distance_to(to) + thick * 2.0
	var mi := add(mesh, m, (from + to) * 0.5, parent)
	var up := (to - from).normalized()
	var side := up.cross(Vector3.FORWARD if absf(up.z) < 0.9 else Vector3.RIGHT).normalized()
	mi.basis = Basis(side, up, side.cross(up))


func person(at: Vector3, turn: float, cloth: Color, skin: Color) -> void:
	var body := Node3D.new()
	body.position = at
	body.rotation.y = turn
	add_child(body)
	var c := plain(cloth, 0.85)
	var s := plain(skin, 0.6)
	var metal := plain(Color(0.7, 0.7, 0.75), 0.35, 1.0)
	limb(Vector3(-0.1, 0.08, 0.12), Vector3(-0.1, 0.85, 0), 0.075, c, body)
	limb(Vector3(0.1, 0.08, -0.15), Vector3(0.1, 0.85, 0), 0.075, c, body)
	limb(Vector3(0, 0.95, 0), Vector3(0, 1.38, 0), 0.17, c, body)
	limb(Vector3(-0.22, 1.42, 0), Vector3(-0.38, 1.02, 0.15), 0.05, s, body)
	limb(Vector3(0.22, 1.42, 0), Vector3(0.45, 1.15, 0.3), 0.05, s, body)
	limb(Vector3(0.45, 0.75, 0.32), Vector3(0.47, 1.9, 0.3), 0.018, metal, body)
	var head := SphereMesh.new()
	head.radius = 0.115
	head.height = 0.26
	add(head, s, Vector3(0, 1.72, 0.02), body)
	people.append(body)


func lamp(at: Vector3, color: Color, energy: float, reach: float) -> void:
	var light: Light3D = OmniLight3D.new() if not a.has("spot") else SpotLight3D.new()
	light.position = at
	light.light_color = color
	light.light_energy = energy
	if light is SpotLight3D:
		light.rotation = Vector3(-1.2, at.x * 0.9, 0.0)
		light.spot_range = reach
		light.spot_attenuation = 1.0
		light.spot_angle = 55.0
		light.light_energy = energy * 2.0
	else:
		light.omni_range = reach
		light.omni_attenuation = 1.0
	light.light_specular = 0.4
	light.shadow_enabled = a.get("mode", "none") == "maps"
	light.shadow_blur = 1.5
	light.shadow_bias = 0.05
	light.shadow_normal_bias = 1.5
	add_child(light)
	lights.append(light)


func room() -> void:
	var flags := stone_material(9, 4.0, Color(0.62, 0.56, 0.48))
	var bricks := stone_material(7, 3.0, Color(0.55, 0.50, 0.46))
	var wood := plain(Color(0.30, 0.17, 0.08), 0.8)
	var iron := plain(Color(0.18, 0.17, 0.17), 0.45, 0.8)
	var clay := plain(Color(0.55, 0.26, 0.14), 0.7)
	var flame := plain(Color(1.0, 0.62, 0.25), 0.9, 0.0, 6.0)
	box(Vector3(24, 0.4, 24), flags, Vector3(0, -0.2, 0))
	# The far walls, with pilasters. The near ones are left out, as games do.
	box(Vector3(24, 4, 0.6), bricks, Vector3(0, 2, -6.3))
	box(Vector3(0.6, 4, 24), bricks, Vector3(-6.3, 2, 0))
	for i in 5:
		box(Vector3(0.7, 4, 0.35), bricks, Vector3(-4.4 + i * 3.2, 2, -5.85))
		box(Vector3(0.35, 4, 0.7), bricks, Vector3(-5.85, 2, -4.4 + i * 3.2))
	# A wall that ends inside the room, and four pillars.
	box(Vector3(0.5, 2.6, 3.0), bricks, Vector3(3.6, 1.3, -4.5))
	for p: Vector2 in [Vector2(-2.6, -2.6), Vector2(2.2, -2.0), Vector2(-2.6, 2.8), Vector2(2.6, 2.6)]:
		round_thing(0.28, 0.30, 3.0, bricks, Vector3(p.x, 1.5, p.y))
		box(Vector3(0.8, 0.25, 0.8), bricks, Vector3(p.x, 0.125, p.y))
	# Furniture.
	box(Vector3(1.7, 0.08, 0.9), wood, Vector3(-0.2, 0.78, -3.6))
	for x: float in [-0.95, 0.55]:
		for z: float in [-3.95, -3.25]:
			box(Vector3(0.09, 0.76, 0.09), wood, Vector3(x, 0.38, z))
	box(Vector3(1.6, 0.06, 0.32), wood, Vector3(-0.2, 0.45, -2.75))
	for x: float in [-0.85, 0.45]:
		box(Vector3(0.06, 0.44, 0.28), wood, Vector3(x, 0.22, -2.75))
	round_thing(0.06, 0.10, 0.22, clay, Vector3(0.1, 0.93, -3.5))
	round_thing(0.12, 0.09, 0.06, clay, Vector3(-0.5, 0.85, -3.7))
	for b: Array in [[-4.6, -0.6, 0.3], [-4.1, -1.4, 0.0], [-4.9, -1.6, 0.0], [4.2, 0.4, 0.0], [4.9, 1.0, 0.0]]:
		round_thing(0.30, 0.27, 0.95, wood, Vector3(b[0], 0.475, b[1]))
		round_thing(0.312, 0.305, 0.07, iron, Vector3(b[0], 0.72, b[1]))
		round_thing(0.30, 0.295, 0.07, iron, Vector3(b[0], 0.24, b[1]))
	box(Vector3(0.8, 0.8, 0.8), wood, Vector3(-4.6, 0.4, 1.3), self, 0.3)
	box(Vector3(0.6, 0.6, 0.6), wood, Vector3(-4.5, 1.1, 1.3), self, 0.9)
	box(Vector3(0.7, 0.7, 0.7), wood, Vector3(4.3, 0.35, 3.6), self, 0.5)
	for i in 14:
		var h := hash(i * 77)
		var stone := box(Vector3(0.10 + 0.02 * (h % 5), 0.08, 0.12), bricks, Vector3(-5 + float(h % 1000) / 100.0, 0.04, -5 + float((h >> 8) % 1000) / 100.0), self, h % 7)
		stone.rotation.x = 0.2
	# People.
	person(Vector3(0.0, 0, 0.4), 0.6, Color(0.45, 0.05, 0.05), Color(0.55, 0.33, 0.22))
	person(Vector3(1.5, 0, -0.5), -1.2, Color(0.08, 0.16, 0.30), Color(0.35, 0.20, 0.13))
	person(Vector3(-1.4, 0, 1.7), 2.4, Color(0.25, 0.30, 0.10), Color(0.62, 0.40, 0.28))
	person(Vector3(-3.4, 0, 0.6), 1.3, Color(0.38, 0.30, 0.18), Color(0.45, 0.28, 0.18))

	# Lamps: on the walls, three braziers, and one magic light.
	var spots: Array = []
	for i in 8:
		spots.append([Vector3(-5.4 + i * 1.6, 2.6, -5.35), Color(1.0, 0.82, 0.60), 1.0, 8.0])
		spots.append([Vector3(-5.35, 2.6, -4.6 + i * 1.6), Color(1.0, 0.82, 0.60), 1.0, 8.0])
	var braziers := [Vector3(-1.2, 0, -1.2), Vector3(4.6, 0, -0.9), Vector3(0.9, 0, 3.6)]
	var picks: Array = []
	var wanted := int(value("lamps", "24"))
	if not a.has("all"):
		picks = [spots[1], spots[4], spots[7], spots[10], spots[3], spots[13], spots[12]]
	else:
		picks = spots
	for b: Vector3 in braziers:
		round_thing(0.26, 0.12, 0.2, iron, b + Vector3(0, 0.85, 0))
		round_thing(0.04, 0.14, 0.8, iron, b + Vector3(0, 0.38, 0))
		picks.append([b + Vector3(0, 1.3, 0), Color(1.0, 0.70, 0.42), 2.2, 9.0])
	picks.append([Vector3(2.6, 1.5, 1.2), Color(0.25, 0.55, 1.0), 2.0, 6.0])
	if a.has("solo"):
		picks = [picks[-2], picks[-1]]
	for i in mini(wanted, picks.size()):
		var p: Array = picks[i]
		lamp(p[0], p[1], p[2], p[3])
		var ball := SphereMesh.new()
		ball.radius = 0.07
		ball.height = 0.16
		add(ball, flame if p[1].r > 0.5 else plain(p[1], 0.9, 0.0, 6.0), p[0], self, Vector3.ZERO, false)


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]
	room()

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02, 0.018, 0.016)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.5, 0.58, 0.8)
	env.ambient_light_energy = 0.12
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.ssao_radius = 0.8
	env.ssao_intensity = 3.0
	env.glow_enabled = true
	env.glow_intensity = 0.6
	if a.has("fog"):
		env.volumetric_fog_enabled = true
		env.volumetric_fog_density = float(a.fog)
		env.volumetric_fog_length = 24.0
		env.volumetric_fog_ambient_inject = 0.0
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

	var frames := int(value("frames", "40"))
	var move := float(value("move", "0"))
	var walk := float(value("walk", "0"))
	cam.position -= cam.basis.x * move * frames
	for p in people:
		p.position -= p.basis.z * walk * frames
	var film := value("film", "")
	for i in frames:
		cam.position += cam.basis.x * move
		for p in people:
			p.position += p.basis.z * walk
		await RenderingServer.frame_post_draw
		if film != "" and i >= frames - 60:
			get_viewport().get_texture().get_image().save_png("%s/%03d.png" % [film, i])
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
	var start := end - int(seconds * 1000.0)
	var from: Array[Vector3] = []
	for p in people:
		from.append(p.position)
	while Time.get_ticks_msec() < end:
		# People move, as in a game: shadow maps are only drawn again when something does.
		for i in people.size():
			people[i].position = from[i] + people[i].basis.z * sin(Time.get_ticks_msec() * 0.002 + i) * 0.4
		await RenderingServer.frame_post_draw
		if Time.get_ticks_msec() > start:
			times.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
	times.sort()
	print("GPU ms per frame: %.3f (middle of %d frames), %d lamps, mode %s" % [times[times.size() / 2] if times else 0.0, times.size(), lights.size(), value("mode", "none")])
