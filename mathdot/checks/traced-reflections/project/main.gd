extends Node3D
## Places for looking at reflections. Builds on the helpers and textures of the look test.
## Usage: godot --path proj -- cam=palace_eye frames=48 out=/tmp/x.png [ssr=0] [sdfgi=0] [move=0.02] [info=/tmp/x.json export=/tmp/x.glb]
const World := preload("res://world.gd")

## Place, eye, target, field of view, exposure.
const CAMS := {
	"palace_eye": ["palace", Vector3(-1.6, 1.55, 2.6), Vector3(0.6, 0.75, -8.0), 58.0, 1.6],
	"palace_game": ["palace", Vector3(-0.3, 6.6, 1.6), Vector3(-0.3, 0.0, -4.6), 58.0, 1.6],
	"palace_balls": ["palace", Vector3(-0.2, 1.25, -1.2), Vector3(0.9, 0.55, -4.6), 42.0, 1.6],
	"street_eye": ["street", Vector3(-0.8, 1.6, 6.0), Vector3(0.5, 0.7, -6.0), 58.0, 2.2],
	"street_game": ["street", Vector3(0.8, 9.0, 6.0), Vector3(0.0, 0.0, -1.6), 40.0, 2.2],
}

const SUN_ANGLE := Vector3(-0.61, -1.22, 0.0)
const SUN_COLOR := Color(1.0, 0.90, 0.74)
const SUN_ENERGY := 8.0
## Horizon, zenith, ground.
const DAY_SKY := [[0.675, 0.765, 0.9], [0.162, 0.324, 0.72], [0.27, 0.243, 0.216]]
const NIGHT_SKY := [[0.020, 0.024, 0.045], [0.006, 0.009, 0.022], [0.010, 0.010, 0.012]]

var a := {}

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

func boxes(list: Array, m: Material, title: String) -> void:
	var st := World.new_st()
	for b: Array in list:
		World.box(st, b[0], b[1])
	World.add(self, st, m, title)

func palace() -> void:
	var wall := World.mat(Color(1.0, 0.95, 0.86), "plaster_c.png", "plaster_n.png", "", 0.4, 0.92)
	var stone := World.mat(Color(0.98, 0.62, 0.48), "plaster_c.png", "plaster_n.png", "", 0.5, 0.6)
	var gold := plain(Color(1.0, 0.72, 0.30), 0.28, 1.0)
	# West wall with tall openings for the sun, east wall closed.
	var west: Array = [[Vector3(-7, 0, -18), Vector3(-6.5, 1.0, 5)], [Vector3(-7, 5.4, -18), Vector3(-6.5, 7, 5)]]
	for i in 8:
		var z := -18.0 + i * 3.0
		west.append([Vector3(-7, 1.0, z), Vector3(-6.5, 5.4, z + 0.9)])
	west.append([Vector3(6.5, 0, -18), Vector3(7, 7, 5)])
	west.append([Vector3(-7, 0, -18.5), Vector3(7, 7, -18)])
	west.append([Vector3(-7, 0, 5), Vector3(7, 7, 5.5)])
	west.append([Vector3(-7, 7, -18.5), Vector3(7, 7.5, 5.5)])
	boxes(west, wall, "Walls")
	var floor_mat := World.mat(Color(0.30, 0.34, 0.33), "tile_c.png", "", "", 0.25, 0.12)
	boxes([[Vector3(-7, -0.5, -18.5), Vector3(7, 0, 5.5)]], floor_mat, "Floor")
	# Pillars in two rows, with gold rings.
	var shafts: Array = []
	var rings: Array = []
	for i in 5:
		for side: float in [-3.8, 3.8]:
			var c := Vector3(side, 0, -15.0 + i * 4.0)
			shafts.append([c + Vector3(-0.35, 0.3, -0.35), c + Vector3(0.35, 6.3, 0.35)])
			rings.append([c + Vector3(-0.5, 0, -0.5), c + Vector3(0.5, 0.3, 0.5)])
			rings.append([c + Vector3(-0.42, 2.2, -0.42), c + Vector3(0.42, 2.4, 0.42)])
			rings.append([c + Vector3(-0.55, 6.3, -0.55), c + Vector3(0.55, 7, 0.55)])
	boxes(shafts, stone, "Pillars")
	boxes(rings, gold, "Rings")
	# Banners between the pillars, high up: a camera from above never shows them.
	var colors := [Color(0.65, 0.04, 0.03), Color(0.03, 0.22, 0.55), Color(0.70, 0.36, 0.02), Color(0.03, 0.40, 0.22)]
	for i in 4:
		var z := -13.0 + i * 4.0
		World.cloth(self, Vector3(3.8, 5.9, z - 1.1), Vector3(3.8, 5.9, z + 1.1), 3.4, colors[i], 3, 0.08, "BannerE%d" % i)
		World.cloth(self, Vector3(-3.8, 5.9, z - 1.1), Vector3(-3.8, 5.9, z + 1.1), 3.4, colors[3 - i], 3, 0.08, "BannerW%d" % i)
	# Dais with a gold seat, and lanterns.
	boxes([[Vector3(-2.2, 0, -17.6), Vector3(2.2, 0.35, -14.6)], [Vector3(-1.5, 0.35, -17.4), Vector3(1.5, 0.7, -15.4)]], stone, "Dais")
	boxes([[Vector3(-0.6, 0.7, -16.9), Vector3(0.6, 1.2, -15.9)], [Vector3(-0.6, 1.2, -17.0), Vector3(0.6, 2.8, -16.7)]], gold, "Seat")
	var lamps: Array = []
	for i in 4:
		lamps.append([Vector3(-0.22, 4.4, -13.2 + i * 4.0), Vector3(0.22, 5.0, -12.8 + i * 4.0)])
	boxes(lamps, plain(Color(1.0, 0.62, 0.25), 0.9, 0.0, 9.0), "Lanterns")
	# Row of balls, from mirror to matte.
	for i in 5:
		World.sphere(self, Vector3(-0.9 + i * 0.9, 0.38, -4.6), 0.38, Color(0.95, 0.93, 0.88), 1.0, [0.02, 0.2, 0.4, 0.55, 0.7][i])

func street() -> void:
	var plaster := World.mat(Color(0.75, 0.68, 0.62), "plaster_c.png", "plaster_n.png", "", 0.4, 0.92)
	var dark := World.mat(Color(0.20, 0.12, 0.08), "", "plaster_n.png", "", 0.7, 0.7)
	var ground := World.mat(Color(0.42, 0.42, 0.45), "tile_c.png", "", "", 8.0, 0.30)
	var g := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(24, 24)
	plane.material = ground
	g.mesh = plane
	g.gi_mode = GeometryInstance3D.GI_MODE_STATIC
	g.name = "Ground"
	add_child(g)
	# Flat puddles, a hair above the stones.
	var wet := plain(Color(0.05, 0.055, 0.06), 0.03)
	for p: Array in [[-1.4, 1.5, 1.7, 1.0], [1.3, -0.6, 1.3, 0.8], [-0.4, -3.6, 1.9, 1.1], [1.9, 3.4, 1.0, 0.7], [0.4, -7.5, 2.0, 1.0]]:
		var mi := MeshInstance3D.new()
		var disc := CylinderMesh.new()
		disc.top_radius = 1.0
		disc.bottom_radius = 1.0
		disc.height = 0.004
		disc.material = wet
		mi.mesh = disc
		mi.position = Vector3(p[0], 0.003, p[1])
		mi.scale = Vector3(p[2], 1, p[3])
		mi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
		mi.name = "Puddle"
		add_child(mi)
	# Houses on both sides and at the end.
	boxes([[Vector3(-8, 0, -12), Vector3(-3.4, 7, 10)], [Vector3(3.4, 0, -12), Vector3(8, 6.2, 10)], [Vector3(-8, 0, -14), Vector3(8, 8, -12)]], plaster, "Houses")
	var beams: Array = []
	var signs := [[], [], []]
	for i in 6:
		var z := -11.0 + i * 3.6
		beams.append([Vector3(-3.4, 0, z - 0.1), Vector3(-3.25, 7, z + 0.1)])
		beams.append([Vector3(3.25, 0, z - 0.1), Vector3(3.4, 6.2, z + 0.1)])
		beams.append([Vector3(-3.4, 2.9, z - 0.1), Vector3(-2.7, 3.05, z + 3.5)])
		beams.append([Vector3(2.7, 2.9, z - 0.1), Vector3(3.4, 3.05, z + 3.5)])
		signs[i % 3].append([Vector3(-3.4, 1.0, z + 0.8), Vector3(-3.36, 2.3, z + 2.6)])
		signs[(i + 1) % 3].append([Vector3(3.36, 3.5, z + 0.9), Vector3(3.4, 5.0, z + 2.4)])
	boxes(beams, dark, "Beams")
	boxes(signs[0], plain(Color(1.0, 0.55, 0.18), 0.9, 0.0, 5.0), "WindowsWarm")
	boxes(signs[1], plain(Color(0.10, 0.65, 1.0), 0.9, 0.0, 4.0), "SignsBlue")
	boxes(signs[2], plain(Color(1.0, 0.10, 0.28), 0.9, 0.0, 4.0), "SignsRed")
	boxes([[Vector3(-1.1, 0, -5.6), Vector3(-0.3, 0.8, -4.8)], [Vector3(-0.2, 0, -5.9), Vector3(0.4, 0.6, -5.2)]], dark, "Crates")
	World.sphere(self, Vector3(1.3, 0.5, -3.4), 0.5, Color(0.95, 0.75, 0.45), 1.0, 0.25)

func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]
	var c: Array = CAMS[a.get("cam", "palace_eye")]
	var night: bool = c[0] == "street"
	if night: street()
	else: palace()

	if a.has("export"):
		var d := GLTFDocument.new()
		var s := GLTFState.new()
		d.append_from_scene(self, s)
		d.write_to_filesystem(s, a.export)
		var dir := Basis.from_euler(SUN_ANGLE) * Vector3.FORWARD
		var info := { "sun": [dir.x, dir.y, dir.z], "sun_energy": 0.0 if night else SUN_ENERGY, "sun_color": [SUN_COLOR.r, SUN_COLOR.g, SUN_COLOR.b], "sky": NIGHT_SKY if night else DAY_SKY, "cams": {} }
		for n: String in CAMS:
			var k: Array = CAMS[n]
			info.cams[n] = [[k[1].x, k[1].y, k[1].z], [k[2].x, k[2].y, k[2].z], k[3]]
		FileAccess.open(a.info, FileAccess.WRITE).store_string(JSON.stringify(info))
		get_tree().quit()
		return
	if a.has("raw"):
		show_raw(c[4])
		return

	var env := Environment.new()
	var sun := DirectionalLight3D.new()
	sun.rotation = SUN_ANGLE
	sun.light_color = SUN_COLOR
	sun.light_energy = SUN_ENERGY
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 50.0
	sun.visible = not night
	add_child(sun)

	var sky := Sky.new()
	var sh := Shader.new()
	sh.code = World.SKY_CODE
	var sm := ShaderMaterial.new()
	sm.shader = sh
	sky.sky_material = sm
	for i in 3:
		var v: Array = (NIGHT_SKY if night else DAY_SKY)[i]
		sm.set_shader_parameter(["horizon", "zenith", "ground"][i], Vector3(v[0], v[1], v[2]))
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = c[4] * float(a.get("exposure", "1"))
	env.ssao_enabled = true
	env.sdfgi_enabled = a.get("sdfgi", "1") == "1"
	env.sdfgi_use_occlusion = a.get("occlusion", "0") == "1"
	env.sdfgi_bounce_feedback = 1.0
	env.sdfgi_min_cell_size = float(a.get("cell", "0.1"))
	env.ssr_enabled = a.get("ssr", "1") == "1"
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var cam := Camera3D.new()
	add_child(cam)
	cam.look_at_from_position(c[1], c[2])
	cam.fov = c[3]
	cam.near = 0.05
	cam.current = true
	get_viewport().use_taa = a.get("taa", "1") == "1"

	var frames := int(a.get("frames", "48"))
	var move := float(a.get("move", "0")) # Meters per frame to the side, to test what lags behind.
	if move != 0.0:
		cam.position -= cam.basis.x * move * frames
	var t := Time.get_ticks_msec()
	for i in frames:
		if move != 0.0:
			cam.position += cam.basis.x * move
		await RenderingServer.frame_post_draw
	print("ms per frame ", (Time.get_ticks_msec() - t) / float(frames))
	get_viewport().get_texture().get_image().save_png(a.get("out", "/tmp/out.png"))
	get_tree().quit()

## Shows a picture of linear light (raw 32 bit floats) with the same exposure and tonemapping as the scenes.
func show_raw(exposure: float) -> void:
	var size := get_window().size
	var img := Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBF, FileAccess.get_file_as_bytes(a.raw))
	var sh := Shader.new()
	sh.code = "shader_type spatial; render_mode unshaded, cull_disabled, depth_test_disabled, fog_disabled; uniform sampler2D t : filter_nearest; void vertex() { POSITION = vec4(VERTEX.xy * 2.0, 0.5, 1.0); } void fragment() { ALBEDO = texture(t, SCREEN_UV).rgb; }"
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("t", ImageTexture.create_from_image(img))
	var mi := MeshInstance3D.new()
	mi.mesh = QuadMesh.new()
	mi.material_override = m
	mi.extra_cull_margin = 1000.0
	mi.position.z = -1.0
	add_child(mi)
	add_child(Camera3D.new())
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = exposure * float(a.get("exposure", "1"))
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	for i in 3:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a.out)
	get_tree().quit()
