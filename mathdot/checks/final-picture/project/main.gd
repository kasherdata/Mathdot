extends Node3D
# Builds the test scenes, sets one look, waits, saves a picture and quits.
# godot --path . -- scene=hall look=default out=/tmp/a.png frames=40 cam=0
# scene: hall, night, toon, toon_dusk
# look:  default (a new Environment), lit (Godot's better light, plain picture),
#        agx, aces, filmic (lit, plus that tone curve and glow), agx_auto, aces_auto (plus auto exposure)
# fp.look=1 turns on Mathdot's film look, fp.look=2 the painted one; also fp.glow, fp.metering,
# fp.local_exposure and fp.grading. env.NAME=VALUE sets any Environment property, for example
# env.mathdot_look=2 (film, for this Environment only). levels=1 and switch=1 run checks.

var args := {}
var cam := Camera3D.new()
var env := Environment.new()
var rng := RandomNumberGenerator.new()

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var p := a.split("=", true, 1)
		args[p[0]] = p[1] if p.size() > 1 else "1"
	rng.seed = 7
	add_child(cam)
	cam.current = true
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	call("_scene_" + str(args.get("scene", "hall")))
	_look(str(args.get("look", "default")))
	for a: String in args:
		if a.begins_with("env."):
			env.set(a.substr(4), str_to_var(args[a]))
		elif a.begins_with("fp."):
			ProjectSettings.set_setting("rendering/mathdot/final_picture/" + a.substr(3), str_to_var(args[a]))
	var frames := int(args.get("frames", "30"))
	for i in frames:
		await RenderingServer.frame_post_draw
	if args.has("switch"):
		await _switching()
	if args.has("levels"):
		await _levels(we)
	get_viewport().get_texture().get_image().save_png(str(args.get("out", "/tmp/out.png")))
	get_tree().quit()

# switch=1: turns looks, sizes, scaling and smoothing on and off while running, ends on "off"
# and shows whether a see-through viewport keeps its transparency.
func _switching() -> void:
	var before := get_viewport().get_texture().get_image()
	var small := SubViewport.new()
	small.size = Vector2i(200, 120)
	small.transparent_bg = true
	small.own_world_3d = true
	small.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var c := Camera3D.new()
	c.environment = Environment.new()
	c.position.z = 3.0
	small.add_child(c)
	var ball := MeshInstance3D.new()
	ball.mesh = SphereMesh.new()
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_color = Color(0.2, 0.5, 0.7)
	ball.material_override = paint
	small.add_child(ball)
	add_child(small)
	var v := get_viewport()
	for step: Array in [[1, 1.0, 0, 0], [2, 1.0, 0, 0], [1, 0.6, 0, 0], [1, 0.6, 1, 1], [2, 1.0, 2, 0], [1, 0.7, 0, 2], [0, 1.0, 0, 0]]:
		ProjectSettings.set_setting("rendering/mathdot/final_picture/look", step[0])
		v.scaling_3d_scale = step[1]
		v.screen_space_aa = step[2]
		v.scaling_3d_mode = step[3]
		small.size = Vector2i(200 + 30 * step[0], 120)
		for i in 3:
			await RenderingServer.frame_post_draw
		var img := v.get_texture().get_image()
		var s := small.get_texture().get_image()
		print("SWITCH ", step, " middle ", img.get_pixel(640, 360).to_html(false), " corner alpha ", snappedf(s.get_pixel(2, 2).a, 0.01), " ball ", s.get_pixel(s.get_width() / 2, 60).to_html())
	var after := v.get_texture().get_image()
	print("SWITCH back to off, same as before: ", before.get_data() == after.get_data())

# levels=1: a look set in one level's Environment wins over the project's, survives saving,
# and the exposure is right in the first picture after another level's Environment comes on.
func _levels(we: WorldEnvironment) -> void:
	const LOOK := "rendering/mathdot/final_picture/look"
	ProjectSettings.set_setting(LOOK, 0)
	env.set("mathdot_look", 0)
	var off := await _picture(3)
	env.set("mathdot_look", 2)
	var film := await _picture(60)
	print("LEVELS film in the Environment changes the picture: ", film != off)
	ProjectSettings.set_setting(LOOK, 1)
	env.set("mathdot_look", 0)
	print("LEVELS same as film in the project: ", await _picture(60) == film)
	env.set("mathdot_look", 1)
	print("LEVELS off in the Environment wins: ", await _picture(3) == off)
	ProjectSettings.set_setting(LOOK, 0)
	env.set("mathdot_look", 2)
	env.set("mathdot_look_metering", 0.5)
	env.set("mathdot_look_warmth", 0.25)
	var here := await _picture(60)
	ResourceSaver.save(env, "user://level.tres")
	var again: Environment = ResourceLoader.load("user://level.tres", "", ResourceLoader.CACHE_MODE_IGNORE)
	print("LEVELS saved and loaded: ", again.get("mathdot_look"), " ", again.get("mathdot_look_metering"), " ", again.get("mathdot_look_warmth"))
	var elsewhere := Environment.new()
	elsewhere.background_mode = Environment.BG_COLOR
	elsewhere.background_color = Color.BLACK
	elsewhere.set("mathdot_look", 2)
	we.environment = elsewhere
	var there := await _picture(30)
	we.environment = again
	var first := await _picture(1)
	print("LEVELS the other level looks different: ", there != here, ", exposure right in the first picture back: ", _difference(first, here) < 2.0, " (", snappedf(_difference(first, here), 0.01), " of 255)")

func _picture(wait: int) -> PackedByteArray:
	for i in wait:
		await RenderingServer.frame_post_draw
	return get_viewport().get_texture().get_image().get_data()

func _difference(a: PackedByteArray, b: PackedByteArray) -> float:
	var sum := 0
	for i in range(0, a.size(), 97):
		sum += absi(a[i] - b[i])
	return sum / (a.size() / 97.0)

# ---- materials -------------------------------------------------------------

func _noise(freq: float, normal := 0.0, oct := 5, inv := false) -> NoiseTexture2D:
	var n := FastNoiseLite.new()
	n.seed = rng.randi() % 1000
	n.frequency = freq
	n.fractal_octaves = oct
	var t := NoiseTexture2D.new()
	t.width = 512
	t.height = 512
	t.seamless = true
	t.generate_mipmaps = true
	t.invert = inv
	t.noise = n
	if normal > 0.0:
		t.as_normal_map = true
		t.bump_strength = normal
	return t

func _ramp(t: NoiseTexture2D, a: Color, b: Color) -> NoiseTexture2D:
	var g := Gradient.new()
	g.colors = PackedColorArray([a, b])
	t.color_ramp = g
	return t

func _mat(a: Color, b: Color, rough: float, metal := 0.0, freq := 0.012, bump := 3.0, scale := 0.5) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = _ramp(_noise(freq), a, b)
	m.roughness = rough
	m.metallic = metal
	m.normal_enabled = bump > 0.0
	if bump > 0.0:
		m.normal_texture = _noise(freq * 2.0, bump)
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE * scale
	return m

func _emit(c: Color, energy: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color.BLACK
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = energy
	return m

func _add(mesh: Mesh, mat: Material, pos: Vector3, rot := Vector3.ZERO, sc := Vector3.ONE) -> MeshInstance3D:
	var i := MeshInstance3D.new()
	i.mesh = mesh
	i.material_override = mat
	i.position = pos
	i.rotation_degrees = rot
	i.scale = sc
	i.gi_mode = GeometryInstance3D.GI_MODE_STATIC
	add_child(i)
	return i

func _box(size: Vector3, mat: Material, pos: Vector3, rot := Vector3.ZERO) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size
	return _add(b, mat, pos, rot)

func _cyl(r0: float, r1: float, h: float, mat: Material, pos: Vector3) -> MeshInstance3D:
	var c := CylinderMesh.new()
	c.bottom_radius = r0
	c.top_radius = r1
	c.height = h
	return _add(c, mat, pos)

func _ball(r: float, mat: Material, pos: Vector3, h := -1.0) -> MeshInstance3D:
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2.0 if h < 0.0 else h
	return _add(s, mat, pos)

func _omni(c: Color, e: float, r: float, pos: Vector3, shadow := true) -> void:
	var l := OmniLight3D.new()
	l.light_color = c
	l.light_energy = e
	l.omni_range = r
	l.position = pos
	l.shadow_enabled = shadow
	l.light_size = 0.05
	add_child(l)

func _sun(c: Color, e: float, rot: Vector3) -> void:
	var s := DirectionalLight3D.new()
	s.light_color = c
	s.light_energy = e
	s.rotation_degrees = rot
	s.shadow_enabled = true
	s.light_angular_distance = 0.5
	s.directional_shadow_max_distance = 60.0
	add_child(s)

func _sky(top: Color, hor: Color, e: float) -> void:
	var m := ProceduralSkyMaterial.new()
	m.sky_top_color = top
	m.sky_horizon_color = hor
	m.ground_horizon_color = hor.darkened(0.3)
	m.ground_bottom_color = Color(0.16, 0.13, 0.1)
	m.sky_energy_multiplier = e
	var s := Sky.new()
	s.sky_material = m
	env.background_mode = Environment.BG_SKY
	env.sky = s

func _view(from: Vector3, to: Vector3, fov: float) -> void:
	cam.position = from
	cam.look_at(to)
	cam.fov = fov

# ---- scenes ----------------------------------------------------------------

# A long hall: bright garden outside, sun on the floor, dark aisle on the right.
func _scene_hall() -> void:
	_sky(Color(0.25, 0.45, 0.85), Color(0.75, 0.82, 0.9), 1.0)
	_sun(Color(1.0, 0.93, 0.8), 6.0, Vector3(-38, -112, 0))
	var stone := _mat(Color(0.42, 0.36, 0.3), Color(0.62, 0.55, 0.46), 0.8)
	var plaster := _mat(Color(0.62, 0.52, 0.4), Color(0.74, 0.65, 0.52), 0.9, 0.0, 0.006, 1.5)
	var tile := _mat(Color(0.3, 0.2, 0.15), Color(0.42, 0.3, 0.22), 0.35, 0.0, 0.01, 0.8)
	var wood := _mat(Color(0.16, 0.08, 0.04), Color(0.3, 0.16, 0.08), 0.6, 0.0, 0.02, 2.0)
	var gold := _mat(Color(0.95, 0.68, 0.3), Color(1.0, 0.8, 0.45), 0.28, 1.0, 0.03, 0.6, 2.0)
	var cloth := _mat(Color(0.45, 0.03, 0.04), Color(0.6, 0.06, 0.05), 0.95, 0.0, 0.05, 2.0, 2.0)
	var blue := _mat(Color(0.03, 0.12, 0.35), Color(0.05, 0.2, 0.5), 0.9, 0.0, 0.05, 2.0, 2.0)
	var leaf := _mat(Color(0.08, 0.2, 0.04), Color(0.25, 0.4, 0.1), 0.9, 0.0, 0.04, 6.0, 1.0)
	_box(Vector3(14, 0.4, 30), tile, Vector3(0, -0.2, 0))
	_box(Vector3(14, 0.4, 30), wood, Vector3(0, 6.2, 0))
	_box(Vector3(14, 7, 0.4), plaster, Vector3(0, 3, -15))
	_box(Vector3(14, 7, 0.4), plaster, Vector3(0, 3, 15))
	_box(Vector3(0.4, 7, 30), plaster, Vector3(7, 3, 0))
	# window wall on the left
	_box(Vector3(0.6, 1.0, 30), stone, Vector3(-7, 0.5, 0))
	_box(Vector3(0.6, 1.6, 30), stone, Vector3(-7, 5.4, 0))
	for i in 6:
		_box(Vector3(0.6, 4.0, 2.4), stone, Vector3(-7, 2.8, -13.8 + i * 5.5))
	for i in 7:
		_box(Vector3(13.4, 0.35, 0.35), wood, Vector3(0, 5.85, -13 + i * 4.3))
	# columns and the dark aisle
	for i in 6:
		var z := -12.5 + i * 5.0
		_cyl(0.42, 0.36, 4.6, stone, Vector3(3.2, 2.6, z))
		_box(Vector3(1.1, 0.35, 1.1), stone, Vector3(3.2, 0.17, z))
		_box(Vector3(1.0, 0.3, 1.0), stone, Vector3(3.2, 4.95, z))
		_box(Vector3(0.1, 2.6, 1.5), cloth if i % 2 == 0 else blue, Vector3(6.75, 3.0, z + 2.5))
	_box(Vector3(0.5, 0.9, 30), stone, Vector3(3.2, 5.5, 0))
	# runner, table, vases, statues in the shade
	_box(Vector3(2.2, 0.03, 26), cloth, Vector3(-0.8, 0.015, 0))
	_box(Vector3(1.4, 0.1, 3.4), wood, Vector3(1.4, 0.95, 5.2))
	for x: float in [-0.6, 0.6]:
		for z: float in [-1.5, 1.5]:
			_box(Vector3(0.12, 0.9, 0.12), wood, Vector3(1.4 + x, 0.45, 5.2 + z))
	_ball(0.2, gold, Vector3(1.35, 1.2, 5.9))
	_cyl(0.09, 0.17, 0.35, gold, Vector3(1.5, 1.17, 5.2))
	_ball(0.14, _mat(Color(0.5, 0.02, 0.02), Color(0.6, 0.05, 0.03), 0.3), Vector3(1.2, 1.14, 4.7))
	_ball(0.13, _mat(Color(0.75, 0.4, 0.02), Color(0.8, 0.5, 0.05), 0.4), Vector3(1.5, 1.13, 4.45))
	for i in 5:
		var z := -10.0 + i * 5.0
		_cyl(0.4, 0.34, 0.9, stone, Vector3(5.6, 0.45, z))
		_cyl(0.16, 0.26, 0.7, gold, Vector3(5.6, 1.25, z))
		_ball(0.17, gold, Vector3(5.6, 1.78, z))
	# lamps in the aisle
	for i in 3:
		var p := Vector3(4.8, 2.7, -7.5 + i * 5.0)
		_ball(0.07, _emit(Color(1.0, 0.55, 0.2), 30.0), p)
		_omni(Color(1.0, 0.6, 0.28), 1.2, 5.0, p)
	# garden
	_box(Vector3(40, 0.2, 60), leaf, Vector3(-28, -0.6, 0))
	for i in 9:
		_ball(rng.randf_range(1.0, 2.2), leaf, Vector3(rng.randf_range(-20, -12), rng.randf_range(0.5, 2.5), -16 + i * 4.0))
	match int(args.get("cam", "0")):
		0: _view(Vector3(-0.2, 1.7, 11.5), Vector3(0.0, 2.1, 0.0), 65)
		1: _view(Vector3(5.2, 1.6, 9.0), Vector3(-6.0, 2.0, -4.0), 62)
		2: _view(Vector3(2.35, 1.5, 7.1), Vector3(1.2, 1.05, 5.0), 40)

# Night street: many small bright lamps, windows, wet ground.
func _scene_night() -> void:
	_sky(Color(0.01, 0.015, 0.04), Color(0.03, 0.035, 0.07), 0.5)
	_sun(Color(0.5, 0.65, 1.0), 0.12, Vector3(-50, 40, 0))
	var stone := _mat(Color(0.25, 0.22, 0.2), Color(0.42, 0.38, 0.33), 0.75)
	var wet := _mat(Color(0.1, 0.1, 0.11), Color(0.2, 0.19, 0.18), 0.22, 0.0, 0.01, 1.0)
	var wall := _mat(Color(0.35, 0.28, 0.22), Color(0.5, 0.42, 0.33), 0.9, 0.0, 0.006, 2.0)
	var wood := _mat(Color(0.1, 0.05, 0.03), Color(0.2, 0.11, 0.06), 0.7)
	var red := _mat(Color(0.4, 0.04, 0.03), Color(0.55, 0.08, 0.05), 0.9)
	_box(Vector3(60, 0.2, 80), wet, Vector3(0, -0.1, -20))
	for side: float in [-1.0, 1.0]:
		for i in 7:
			var h := rng.randf_range(4.5, 8.0)
			var z := 6.0 - i * 6.2
			_box(Vector3(5, h, 5.8), wall if i % 2 == 0 else stone, Vector3(side * 7.0, h * 0.5, z))
			_box(Vector3(5.6, 0.3, 6.3), wood, Vector3(side * 7.0, h, z))
			for w in 2:
				for f in int(h / 2.6):
					var p := Vector3(side * 4.48, 1.7 + f * 2.5, z - 1.4 + w * 2.8)
					_box(Vector3(0.14, 1.4, 1.1), wood, p)
					if rng.randf() < 0.55:
						_box(Vector3(0.18, 1.1, 0.8), _emit(Color(1.0, 0.62, 0.28), rng.randf_range(2.0, 6.0)), p)
			_box(Vector3(1.4, 0.08, 3.0), red, Vector3(side * 3.9, 2.95, z), Vector3(0, 0, side * -16.0))
	for i in 12:
		var x := (-1.0 if i % 2 == 0 else 1.0) * 2.6
		var p := Vector3(x, 2.5, 4.0 - i * 3.4)
		var c := Color(1.0, 0.5, 0.18) if i % 3 != 1 else Color(0.35, 0.75, 1.0)
		_cyl(0.04, 0.04, 2.5, wood, Vector3(x, 1.25, p.z))
		_ball(0.11, _emit(c, 60.0), p)
		_omni(c, 2.2, 7.0, p + Vector3(0, 0.05, 0), i < 6)
	match int(args.get("cam", "0")):
		0: _view(Vector3(0.6, 1.7, 9.0), Vector3(-0.3, 2.2, -6.0), 60)
		1: _view(Vector3(-1.2, 1.5, 5.6), Vector3(-2.9, 2.2, 0.0), 45)

# Painted toon scene: flat colors that must come out as they were painted.
func _toon(c: Color, glow := 0.0) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://toon.gdshader")
	m.set_shader_parameter("paint", c)
	m.set_shader_parameter("glow", glow)
	if glow == 0.0:
		var k := ShaderMaterial.new()
		k.shader = load("res://ink.gdshader")
		m.next_pass = k
	return m

func _hero(p: Vector3, coat: Color, hair: Color, skin: Color, turn := 0.0) -> void:
	var was := get_child_count()
	_cyl(0.42, 0.2, 0.85, _toon(coat), Vector3(0, 0.72, 0))
	_ball(0.23, _toon(coat), Vector3(0, 1.17, 0), 0.4)
	_cyl(0.1, 0.09, 0.42, _toon(Color(0.25, 0.14, 0.1)), Vector3(-0.14, 0.2, 0))
	_cyl(0.1, 0.09, 0.42, _toon(Color(0.25, 0.14, 0.1)), Vector3(0.14, 0.2, 0))
	_ball(0.27, _toon(skin), Vector3(0, 1.6, 0), 0.56)
	_ball(0.3, _toon(hair), Vector3(0, 1.7, -0.07), 0.54)
	for a in 7:
		var s := _cyl(0.1, 0.0, 0.3, _toon(hair), Vector3(sin(a * 0.9) * 0.24, 1.9 + cos(a * 1.7) * 0.05, -0.05 + cos(a * 0.9) * 0.18))
		s.rotation = Vector3(cos(a * 0.9) * 0.8, 0, -sin(a * 0.9) * 0.8)
	for x: float in [-0.1, 0.1]:
		_ball(0.045, _toon(Color(0.12, 0.2, 0.55)), Vector3(x, 1.6, 0.25), 0.12)
		_ball(0.016, _toon(Color(1, 1, 1), 0.6), Vector3(x + 0.015, 1.63, 0.29))
	for x: float in [-1.0, 1.0]:
		var arm := _cyl(0.08, 0.07, 0.55, _toon(coat.darkened(0.15)), Vector3(x * 0.34, 0.98, 0.05))
		arm.rotation_degrees = Vector3(-15, 0, x * 22)
		_ball(0.085, _toon(skin), Vector3(x * 0.45, 0.72, 0.12))
	_cyl(0.25, 0.25, 0.08, _toon(Color(0.95, 0.72, 0.2)), Vector3(0, 0.82, 0))
	var holder := Node3D.new()
	add_child(holder)
	var kids := get_children().slice(was, get_child_count() - 1)
	for k in kids:
		k.reparent(holder, false)
	holder.position = p
	holder.rotation_degrees.y = turn

func _scene_toon() -> void:
	_sky(Color(0.2, 0.5, 0.95), Color(0.68, 0.87, 1.0), 1.0)
	_sun(Color(1.0, 0.97, 0.9), 1.0, Vector3(-42, -35, 0))
	_box(Vector3(60, 0.2, 60), _toon(Color(0.45, 0.75, 0.3)), Vector3(0, -0.1, -10))
	_box(Vector3(3, 0.22, 60), _toon(Color(0.93, 0.8, 0.55)), Vector3(0, -0.09, -10))
	for i in 10:
		var x := (-1.0 if i % 2 == 0 else 1.0) * rng.randf_range(4.0, 9.0)
		var z := -4.0 - i * 2.2
		if x < 0.0 and z > -10.0:
			continue
		_cyl(0.25, 0.18, 1.6, _toon(Color(0.5, 0.3, 0.2)), Vector3(x, 0.8, z))
		_ball(1.3, _toon(Color(0.2, 0.6, 0.35)), Vector3(x, 2.3, z), 2.2)
		_ball(0.9, _toon(Color(0.3, 0.72, 0.35)), Vector3(x + 0.6, 3.1, z + 0.2), 1.5)
	_box(Vector3(5, 3.2, 4), _toon(Color(0.98, 0.9, 0.78)), Vector3(-5.5, 1.6, -5.0))
	var roof := PrismMesh.new()
	roof.size = Vector3(5.8, 2.0, 4.8)
	_add(roof, _toon(Color(0.9, 0.3, 0.22)), Vector3(-5.5, 4.2, -5.0))
	_box(Vector3(1, 1.8, 0.1), _toon(Color(0.45, 0.25, 0.15)), Vector3(-5.0, 0.9, -2.97))
	_box(Vector3(0.9, 0.9, 0.1), _toon(Color(1.0, 0.85, 0.45), 1.5), Vector3(-6.6, 1.8, -2.97))
	_hero(Vector3(-0.85, 0, 1.2), Color(0.2, 0.35, 0.85), Color(0.95, 0.75, 0.3), Color(1.0, 0.8, 0.66), 14)
	_hero(Vector3(0.55, 0, 0.7), Color(0.85, 0.18, 0.25), Color(0.25, 0.13, 0.12), Color(0.72, 0.48, 0.34), -12)
	_hero(Vector3(2.0, 0, 0.0), Color(0.55, 0.3, 0.75), Color(0.2, 0.75, 0.75), Color(0.96, 0.75, 0.6), -25)
	# a spell and a crystal
	_ball(0.16, _toon(Color(0.3, 0.8, 1.0), 6.0), Vector3(1.05, 1.35, 1.2))
	_ball(0.12, _toon(Color(1.0, 0.45, 0.15), 8.0), Vector3(-1.75, 1.5, 0.9))
	match int(args.get("cam", "0")):
		0: _view(Vector3(0.1, 1.6, 5.6), Vector3(0.0, 1.35, 0.0), 50)
		1: _view(Vector3(-0.7, 1.75, 2.9), Vector3(-0.72, 1.5, 0.9), 40)

# Same toon scene at dusk, in shade, so the metering has something to do.
func _scene_toon_dusk() -> void:
	_scene_toon()
	for c in get_children():
		if c is DirectionalLight3D:
			c.light_color = Color(1.0, 0.6, 0.45)
			c.light_energy = 0.35
	_sky(Color(0.15, 0.13, 0.4), Color(0.95, 0.5, 0.35), 0.6)

# ---- looks -----------------------------------------------------------------

func _look(l: String) -> void:
	if l == "default":
		return # what a new Godot Environment gives
	# Everything Godot already has that costs little, switched on.
	env.ssao_enabled = true
	env.ssil_enabled = true
	env.sdfgi_enabled = args.get("scene", "hall") == "hall"
	env.sdfgi_use_occlusion = args.has("occlusion") # the software driver gets it wrong
	env.sdfgi_min_cell_size = 0.2
	if str(args.get("scene", "hall")).begins_with("toon"):
		env.ssao_enabled = false
		env.ssil_enabled = false
	if l == "lit":
		return # better light, picture stage untouched
	env.glow_enabled = true
	if l == "agx" or l == "agx_auto":
		env.tonemap_mode = Environment.TONE_MAPPER_AGX
	elif l == "aces" or l == "aces_auto":
		env.tonemap_mode = Environment.TONE_MAPPER_ACES
		env.tonemap_white = 6.0
	elif l == "filmic":
		env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		env.tonemap_white = 6.0
	if l.ends_with("_auto"):
		var ca := CameraAttributesPractical.new()
		ca.auto_exposure_enabled = true
		ca.auto_exposure_speed = 20.0
		cam.attributes = ca
