extends Node3D
## One place that shows all five features: the harbor of the water check after rain, with a low sun.
## sky=godot or atmo, water=plain or new. ssao=0 turns SSAO off.
## Reflections, bounced light and the final picture are project settings.
## Uses harbor.gd, kit.gd and plain.gd from mathdot/checks/water; run.py puts them next to this file.

const Kit = preload("res://kit.gd")


func _ready() -> void:
	var a := { "sky": "godot", "water": "plain" }
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-14, -118, 0)
	sun.light_energy = 3.0
	sun.shadow_enabled = true
	sun.light_angular_distance = 0.53
	sun.directional_shadow_max_distance = 130.0
	add_child(sun)

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	if a.sky == "atmo":
		var m: Material = ClassDB.instantiate("AtmosphereSkyMaterial")
		env.sky.sky_material = m
	else:
		env.sky.sky_material = ProceduralSkyMaterial.new()
		sun.light_color = Color(1.0, 0.78, 0.58)
		env.fog_enabled = true
		env.fog_density = 0.0005
		env.fog_aerial_perspective = 1.0
		env.fog_sky_affect = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.glow_enabled = true
	env.ssao_enabled = a.get("ssao", "1") == "1" # The detailed bounced light makes these shadows by itself.
	env.sdfgi_enabled = true
	env.ssr_enabled = true
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var harbor: Node3D = load("res://harbor.gd").new()
	add_child(harbor)
	if a.water == "new":
		harbor.new_water(0).set_water_time(20.0)
	else:
		harbor.plain_water()

	# Rain has just stopped: the promenade in front of the houses is wet, with lamps on it.
	var wet := StandardMaterial3D.new()
	wet.albedo_color = Color(0.09, 0.085, 0.08)
	wet.roughness = 0.12
	Kit.box(harbor, wet, Vector3(-32, 1.6, -34.4), Vector3(110, 0.03, 7.2))
	var iron := StandardMaterial3D.new()
	iron.albedo_color = Color(0.05, 0.05, 0.055)
	iron.roughness = 0.5
	var lamp := StandardMaterial3D.new()
	lamp.albedo_color = Color.BLACK
	lamp.emission_enabled = true
	lamp.emission = Color(1.0, 0.6, 0.25)
	lamp.emission_energy_multiplier = 12.0
	for i in 9:
		var p := Vector3(-60 + i * 9.0, 1.6, -31.6)
		Kit.box(harbor, iron, p + Vector3(0, 1.6, 0), Vector3(0.09, 3.2, 0.09))
		Kit.box(harbor, lamp, p + Vector3(0, 3.35, 0), Vector3(0.3, 0.36, 0.3))

	var cam := Camera3D.new()
	cam.fov = 60.0
	cam.near = 0.1
	cam.far = 6000.0
	add_child(cam)
	cam.look_at_from_position(Vector3(-44, 3.4, -35.2), Vector3(-10, 1.7, -27.5))
	cam.make_current()
