extends Node3D
## Usage: godot --path project -- cam=vista sky=atmo sun=35 out=/tmp/x.png [frames=40] [any material setting=value]
## sky: godot (ProceduralSkyMaterial), physical (PhysicalSkyMaterial), both with Godot's fog, or atmo (Mathdot's).

const Valley := preload("res://valley.gd")
const CAMS := {
	"vista": [Vector3(-3.0, 2.2, 17.0), Vector3(3.0, 9.0, -60.0), 62.0],
	"hill": [Vector3(-190.0, 46.0, 150.0), Vector3(30.0, -10.0, -220.0), 58.0],
	"game": [Vector3(13.0, 21.0, 19.0), Vector3(0.0, 0.0, 0.0), 45.0],
	"far": [Vector3(420.0, 330.0, 520.0), Vector3(-100.0, 0.0, -500.0), 55.0],
	"close": [Vector3(3.9, 1.75, 3.6), Vector3(2.25, 1.5, 0.6), 42.0],
	"up": [Vector3(0.0, 2.0, 0.0), Vector3(30.0, 32.0, -60.0), 75.0],
}
var a := {}

func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]
	if not a.has("empty"): Valley.build(self)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-float(a.get("sun", "35")), float(a.get("turn", "50")), 0)
	sun.light_energy = float(a.get("energy", "3"))
	sun.shadow_enabled = true
	sun.light_angular_distance = 0.53
	sun.directional_shadow_max_distance = 420.0
	add_child(sun)

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(a.get("exposure", "1"))
	env.sky = Sky.new()
	if a.has("linear"): # Plain numbers, as 32 bit floats.
		get_viewport().use_hdr_2d = true
		get_viewport().use_taa = false
		env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var kind: String = a.get("sky", "godot")
	if kind == "atmo":
		var m: Material = ClassDB.instantiate("AtmosphereSkyMaterial")
		for k: String in a:
			if k in m:
				var v: Variant = m.get(k)
				m.set(k, str_to_var(a[k]) if v is Color or v is Vector2 else (a[k] == "true" if v is bool else float(a[k])))
		env.sky.sky_material = m
	else:
		var e := deg_to_rad(float(a.get("sun", "35")))
		if kind == "physical":
			env.sky.sky_material = PhysicalSkyMaterial.new()
		else:
			env.sky.sky_material = ProceduralSkyMaterial.new()
			# What a careful person sets by hand: a warmer light when the sun is low.
			sun.light_color = Color(1.0, 0.55, 0.3).lerp(Color(1.0, 0.96, 0.9), smoothstep(0.02, 0.5, e))
		if not a.has("nofog"):
			env.fog_enabled = true
			env.fog_density = float(a.get("fog", "0.00005"))
			env.fog_aerial_perspective = 1.0
			env.fog_sky_affect = 0.0
	if a.has("sdfgi"): env.sdfgi_enabled = true
	if a.has("probe"):
		var probe := ReflectionProbe.new()
		probe.size = Vector3(40, 20, 40)
		probe.position.y = 4.0
		probe.update_mode = ReflectionProbe.UPDATE_ALWAYS
		add_child(probe)
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var c: Array = CAMS[a.get("cam", "vista")]
	var cam := Camera3D.new()
	add_child(cam)
	var from: Vector3 = c[0]
	var to: Vector3 = c[1]
	var base := 0.0 if a.has("empty") else Valley.height(from.x, from.z)
	cam.look_at_from_position(from + Vector3.UP * base, to + Vector3.UP * base)
	cam.fov = c[2]
	cam.near = 0.1
	cam.far = 40000.0
	cam.current = true
	var t := Time.get_ticks_msec()
	var n := int(a.get("frames", "40"))
	for i in n:
		if a.has("spin"): cam.rotate_y(deg_to_rad(float(a.spin)))
		await RenderingServer.frame_post_draw
	print("ms per frame ", (Time.get_ticks_msec() - t) / float(n))
	var img := get_viewport().get_texture().get_image()
	if a.has("linear"):
		img.convert(Image.FORMAT_RGBF)
		FileAccess.open(a.out, FileAccess.WRITE).store_buffer(img.get_data())
	else:
		img.save_png(a.get("out", "/tmp/out.png"))
	get_tree().quit()
