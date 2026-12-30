extends Node3D
## Usage: godot --path proj -- cam=hall preset=best frames=90 out=/tmp/x.png [export=/tmp/x.glb]
## More: walk=1.4 puts a person in who arrives there at that speed (0: stands), stroll=1 keeps them walking back and forth,
## lamps=1 nosun=1 nosky=1 is night, pan=6 lets the camera glide there, room=27 thick=0.04 is a closed room that should be dark,
## turn=45 turns everything against the voxels, series=10 saves every sixth frame at the end, switch=60 turns the lamps on that many frames before the end.
const World := preload("res://world.gd")
const CAMS := {
	"yard": [Vector3(4.9, 1.7, 5.6), Vector3(-1.6, 1.5, -5.0), 62.0, 0.55],
	"hall": [Vector3(-5.3, 1.65, -13.6), Vector3(1.6, 1.15, -8.2), 66.0, 1.5],
	"metal": [Vector3(0.55, 1.12, -7.35), Vector3(-0.35, 0.83, -8.62), 40.0, 1.5],
	"plants": [Vector3(-1.2, 1.25, -2.0), Vector3(-3.9, 0.62, -4.0), 46.0, 0.55],
	"face": [Vector3(-4.45, 1.62, -12.55), Vector3(-3.6, 1.6, -11.95), 32.0, 1.8],
	"dark": [Vector3(0.9, 1.6, 0.9), Vector3(-1.5, 1.2, -1.5), 75.0, 1.0],
	"top": [Vector3(3.2, 9.0, 8.4), Vector3(-0.6, 0.6, 1.0), 45.0, 0.55],
	"cloth": [Vector3(0.7, 1.25, -9.0), Vector3(3.2, 0.5, -11.9), 50.0, 1.8],
}
const LAMPS := [[Vector3(-3.0, 2.6, -10.4), 1.2], [Vector3(3.6, 0.9, -12.4), 0.6], [Vector3(0.6, 2.4, -7.6), 1.0]]
var a := {}
func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]
	if a.has("raw"):
		show_raw()
		return
	if a.has("room"): closed_room(float(a.room), float(a.get("thick", "0.1")))
	else: World.build(self)
	if a.has("clay"): # For measuring: one grey, dull material everywhere.
		var clay := StandardMaterial3D.new()
		clay.albedo_color = Color(0.735, 0.735, 0.735) # 0.5 linear
		clay.roughness = 1.0
		clay.metallic_specular = 0.0
		clay.cull_mode = BaseMaterial3D.CULL_DISABLED
		for n: Node in find_children("*", "MeshInstance3D", true, false): (n as MeshInstance3D).material_override = clay
	if a.has("export"):
		if a.has("walk"): place_walker()
		var d := GLTFDocument.new()
		var s := GLTFState.new()
		d.append_from_scene(self, s)
		d.write_to_filesystem(s, a.export)
		get_tree().quit()
		return
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(float(a.get("pitch", "-38")), float(a.get("yaw", "28")), 0)
	sun.light_color = Color(1.0, 0.93, 0.82)
	sun.light_energy = 6.0
	sun.light_angular_distance = 0.53
	sun.shadow_enabled = true
	sun.visible = not a.has("nosun")
	sun.directional_shadow_max_distance = 40.0
	add_child(sun)
	if a.has("lamps"):
		for l: Array in LAMPS:
			var lamp := OmniLight3D.new()
			lamp.position = l[0]
			lamp.light_color = Color(1.0, 0.72, 0.42)
			lamp.light_energy = l[1]
			lamp.omni_range = 25.0
			lamp.omni_attenuation = 2.0
			lamp.shadow_enabled = true
			add_child(lamp)
			lamp.add_to_group("lamps")
			lamp.visible = not a.has("switch")
	var env := Environment.new()
	var sky := Sky.new()
	var sh := Shader.new()
	sh.code = World.SKY_CODE
	var sm := ShaderMaterial.new()
	sm.shader = sh
	sky.sky_material = sm
	if a.has("nosky"):
		for n: String in ["horizon", "zenith", "ground"]: sm.set_shader_parameter(n, Vector3.ZERO)
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	var c: Array = CAMS[a.get("cam", "hall")]
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(a.get("expo", str(c[3])))
	var p: String = a.get("preset", "best")
	var on := p.split("+")
	if on.has("best") or on.has("sdfgi"):
		env.sdfgi_enabled = true
		env.sdfgi_use_occlusion = a.get("occ", "1") == "1"
		env.sdfgi_min_cell_size = float(a.get("cell", "0.1"))
		env.sdfgi_y_scale = int(a.get("yscale", "1")) as Environment.SDFGIYScale
	if on.has("best"):
		env.ssao_enabled = true
		env.ssil_enabled = true
		env.ssr_enabled = true
		sun.shadow_blur = 1.0
		get_viewport().use_taa = true
	if on.has("taa"): get_viewport().use_taa = true
	if on.has("notaa"): get_viewport().use_taa = false
	if on.has("noss"):
		env.ssao_enabled = false
		env.ssil_enabled = false
	env.sdfgi_bounce_feedback = float(a.get("bounce", "1.0")) # Godot's default of 0.5 loses half of the light at each bounce.
	if a.has("linear"): # For measuring: no tonemapping, only this exposure.
		env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		env.tonemap_exposure = float(a.linear)
	if on.has("nossr"): env.ssr_enabled = false
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var cam := Camera3D.new()
	add_child(cam)
	cam.look_at_from_position(c[0], c[1])
	cam.fov = c[2]
	cam.near = 0.05
	cam.current = true
	var figure: Node3D = null
	var speed := float(a.get("walk", "0")) / 60.0 # Meters per frame.
	if a.has("walk"): figure = place_walker()
	var total := int(a.get("frames", "60"))
	if a.has("debug"): get_viewport().debug_draw = int(a.debug) as Viewport.DebugDraw
	var t := Time.get_ticks_msec()
	if a.has("turn"): rotation_degrees = Vector3(0, float(a.turn), 0) # The whole place turns, camera and sun included. The picture should stay the same.
	var goal := figure.position if figure else Vector3.ZERO
	var pan := float(a.get("pan", "0")) / 60.0 # Meters per frame, sideways.
	var cam_goal := cam.position
	for i in total:
		if a.has("switch") and total - i == int(a.switch): get_tree().set_group("lamps", "visible", true)
		cam.position = cam_goal + cam.basis.x * pan * float(i - total + 1)
		if figure:
			var way := speed * float(i - total + 1)
			if a.has("stroll"): way = pingpong(speed * float(i), 3.0) - 1.5 # Back and forth for as long as it runs.
			figure.position = goal + figure.basis.z * way
			pose(figure, 0.35 * sin(way * 4.0))
		await RenderingServer.frame_post_draw
		if a.has("series") and (total - i) % 6 == 0 and total - i <= 6 * int(a.series):
			get_viewport().get_texture().get_image().save_png("%s_%02d.png" % [a.out.trim_suffix(".png"), (total - i) / 6])
	print("ms per frame ", (Time.get_ticks_msec() - t) / float(a.get("frames", "60")))
	get_viewport().get_texture().get_image().save_png(a.get("out", "/tmp/out.png"))
	get_tree().quit()

## Shows a picture of linear light (raw 32 bit floats) with the same exposure and tonemapping as the scenes.
func show_raw() -> void:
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
	env.tonemap_exposure = float(a.get("expo", str(CAMS[a.cam][3])))
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	for i in 3:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a.out)
	get_tree().quit()

func place_walker() -> Node3D:
	var figure := walker()
	add_child(figure)
	var at: Array = {"hall": [Vector3(-3.1, 0, -11.9), 75.0], "yard": [Vector3(1.6, 0, 1.0), 200.0], "top": [Vector3(0.4, 0, 2.2), 30.0], "face": [Vector3(-3.55, 0, -11.9), -112.0]}[a.get("cam", "hall")]
	figure.position = at[0]
	figure.rotation_degrees.y = at[1]
	return figure

## A simple person, for testing how light follows things that move. It isn't in SDFGI, like a character in a game.
func walker() -> Node3D:
	var root := Node3D.new()
	var skin := StandardMaterial3D.new()
	skin.albedo_color = Color(0.80, 0.60, 0.47)
	skin.roughness = 0.5
	var shirt := StandardMaterial3D.new()
	shirt.albedo_color = Color(0.75, 0.74, 0.70)
	shirt.roughness = 0.9
	var dark := StandardMaterial3D.new()
	dark.albedo_color = Color(0.24, 0.20, 0.17)
	dark.roughness = 0.8
	var part := func(parent: Node3D, pos: Vector3, scale: Vector3, m: Material, capsule := false) -> Node3D:
		var mi := MeshInstance3D.new()
		if capsule:
			var c := CapsuleMesh.new()
			c.radius = 0.5
			c.height = 2.0
			mi.mesh = c
		else:
			var s := SphereMesh.new()
			s.radius = 0.5
			s.height = 1.0
			mi.mesh = s
		mi.material_override = m
		mi.position = pos
		mi.scale = scale
		mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		parent.add_child(mi)
		return mi
	part.call(root, Vector3(0, 1.16, 0), Vector3(0.36, 0.34, 0.25), shirt, true)
	part.call(root, Vector3(0, 1.48, 0), Vector3(0.12, 0.10, 0.12), skin, true)
	var head := Vector3(0, 1.66, 0.01)
	part.call(root, head, Vector3(0.17, 0.24, 0.20), skin)
	part.call(root, head + Vector3(0, 0.035, -0.02), Vector3(0.19, 0.22, 0.205), dark) # Hair
	part.call(root, head + Vector3(0, -0.015, 0.10), Vector3(0.028, 0.055, 0.04), skin) # Nose
	part.call(root, head + Vector3(0, -0.075, 0.075), Vector3(0.05, 0.018, 0.03), skin) # Mouth
	part.call(root, head + Vector3(0, -0.10, 0.045), Vector3(0.07, 0.05, 0.07), skin) # Chin
	for side: float in [-1.0, 1.0]:
		part.call(root, head + Vector3(side * 0.035, 0.012, 0.087), Vector3(0.028, 0.018, 0.02), dark) # Eyes
		for limb: Array in [["Arm", Vector3(side * 0.235, 1.42, 0), 0.085, 0.30, shirt], ["Leg", Vector3(side * 0.09, 0.90, 0), 0.13, 0.44, dark]]:
			var joint := Node3D.new()
			joint.position = limb[1]
			joint.name = limb[0] + ("L" if side < 0 else "R")
			root.add_child(joint)
			part.call(joint, Vector3(0, -limb[3] , 0), Vector3(limb[2], limb[3], limb[2]), limb[4], true)
			if limb[0] == "Arm": part.call(joint, Vector3(0, -limb[3] * 2.0 - 0.03, 0), Vector3(0.07, 0.13, 0.09), skin)
			else: part.call(joint, Vector3(0, -limb[3] * 2.0 + 0.02, 0.05), Vector3(0.10, 0.08, 0.25), dark)
	return root

func pose(figure: Node3D, swing: float) -> void:
	for n: String in ["ArmL", "ArmR", "LegL", "LegR"]:
		(figure.get_node(n) as Node3D).rotation.x = swing * (1.0 if n in ["ArmL", "LegR"] else -1.0)

## A white room with no opening, in the sun, turned by some degrees. No light belongs in there.
func closed_room(angle: float, thick: float) -> void:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.9, 0.9, 0.9)
	var root := Node3D.new()
	root.rotation_degrees.y = angle
	add_child(root)
	for b: Array in [[Vector3(0, -0.1, 0), Vector3(30, 0.2, 30)], [Vector3(0, 2.6 + thick / 2, 0), Vector3(4, thick, 4)], [Vector3(-2, 1.3, 0), Vector3(thick, 2.6, 4)], [Vector3(2, 1.3, 0), Vector3(thick, 2.6, 4)], [Vector3(0, 1.3, -2), Vector3(4, 2.6, thick)], [Vector3(0, 1.3, 2), Vector3(4 + thick, 2.6, thick)]]:
		var mi := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = b[1]
		mi.mesh = box
		mi.position = b[0]
		mi.material_override = m
		mi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
		root.add_child(mi)
