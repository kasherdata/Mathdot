extends SceneTree
## A fireball flies through a closed hall. See README.md. Arguments are key=value:
## gi = none, godot (SDFGI, SSAO, SSIL) or detail (detailed bounced light). spell = 1 gives the light the bake mode Instant.
## speed in m/s, stand = a place on the path in m where it rests, ball = 1 draws the fireball itself, cam = hall, side or door.
## lamp = strength of a lamp that stands still, fire = 0 leaves the fireball out, on = frames until it goes out.
## turn = degrees by which the whole hall is turned against SDFGI's grid, at = x,y,z of the fire, shiny = roughness of the floor.
## thin = thickness in m of a wall without a door in place of the far one. Behind it, nothing may light up.
## more = number of further fireballs, spot = 1 for a spot light.
## time = number of frames over which to measure the time on the graphics card, instead of saving pictures.
## out = folder, shots = frames to save ("20,24,28"), warm = frames before the light goes on, pan = degrees per frame of the camera.

const CAMS := {
	"hall": [Vector3(-3.6, 2.3, 1.2), Vector3(5.5, 2.0, -0.6), 74.0],
	"side": [Vector3(3.4, 1.7, 3.7), Vector3(4.6, 2.3, -4.0), 84.0],
	"door": [Vector3(13.6, 2.2, -3.4), Vector3(10.6, 1.6, 1.8), 78.0],
	"top": [Vector3(3.0, 4.2, 3.6), Vector3(4.2, 0.2, -1.5), 84.0],
}
const START := Vector3(-3.0, 1.6, -0.4)
const END := Vector3(9.4, 2.2, 0.5)

var _args := {}


func _initialize() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		_args[kv[0]] = kv[1]
	_go()


func _place(meters: float) -> Vector3:
	var length := START.distance_to(END)
	return START.lerp(END, clampf(meters / length, 0.0, 1.0))


func _go() -> void:
	root.use_hdr_2d = true
	root.positional_shadow_atlas_size = 4096
	root.use_taa = _args.get("taa", "0") == "1"
	var world_node := Node3D.new()
	world_node.rotation_degrees.y = float(_args.get("turn", "0"))
	root.add_child(world_node)
	for b: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://boxes.json")):
		if _args.has("thin") and b.center[0] > 10.0 and b.center[0] < 10.0 + 0.4 and b.size[0] < 0.4:
			if b.center[1] < 2.3 and b.center[2] < 0.0: # One wall without a door, as thin as asked for.
				b.size = [float(_args.thin), 4.5, 8.0]
				b.center = [10.2, 2.25, 0.0]
			else:
				continue
		var mesh := BoxMesh.new()
		mesh.size = Vector3(b.size[0], b.size[1], b.size[2])
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(b.color[0], b.color[1], b.color[2]).linear_to_srgb()
		mat.roughness = 1.0
		mat.metallic_specular = 0.0
		mat.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT
		if _args.has("shiny") and b.center[1] < 0.0:
			mat.roughness = float(_args.shiny)
			mat.metallic_specular = 0.5
		mesh.material = mat
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.position = Vector3(b.center[0], b.center[1], b.center[2])
		node.rotation_degrees.y = b.turn
		node.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC if b.moves else GeometryInstance3D.GI_MODE_STATIC
		world_node.add_child(node)

	var gi: String = _args.get("gi", "detail")
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.BLACK
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	if gi != "none":
		env.sdfgi_enabled = true
		env.sdfgi_use_occlusion = _args.get("occ", "0") == "1"
		env.sdfgi_bounce_feedback = float(_args.get("fb", "1.0"))
		env.sdfgi_min_cell_size = float(_args.get("cell", "0.1"))
		env.sdfgi_y_scale = Environment.SDFGI_Y_SCALE_75_PERCENT
		env.sdfgi_read_sky_light = false
	if gi == "godot":
		env.ssao_enabled = true
		env.ssil_enabled = true
	var world := WorldEnvironment.new()
	world.environment = env
	root.add_child(world)

	var cam := Camera3D.new()
	world_node.add_child(cam)
	var c: Array = CAMS[_args.get("cam", "hall")]
	cam.transform = Transform3D(Basis.looking_at(c[1] - c[0]), c[0])
	cam.fov = c[2]
	cam.near = 0.05
	cam.far = 60.0
	cam.current = true

	if float(_args.get("lamp", "0")) > 0.0: # A lamp that stands still, for the bounced light of every day.
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(8.5, 3.2, -3.0)
		lamp.light_energy = float(_args.lamp)
		lamp.light_color = Color(0.7, 0.8, 1.0)
		lamp.omni_attenuation = 2.0
		lamp.omni_range = 40.0
		lamp.light_specular = 0.0
		lamp.shadow_enabled = true
		world_node.add_child(lamp)

	var fire: Light3D
	if _args.get("spot", "0") == "1":
		var beam := SpotLight3D.new()
		beam.spot_attenuation = 2.0
		beam.spot_range = 40.0
		beam.spot_angle = 35.0
		beam.rotation_degrees = Vector3(20, 200, 0)
		fire = beam
	else:
		var omni := OmniLight3D.new()
		omni.omni_attenuation = 2.0
		omni.omni_range = 40.0 # So that the light falls off as in the path tracer.
		omni.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
		fire = omni
	fire.light_color = Color(1.0, 0.42, 0.12).linear_to_srgb()
	fire.light_energy = float(_args.get("energy", "4"))
	fire.light_specular = 0.0
	fire.shadow_enabled = true
	fire.shadow_bias = 0.03
	fire.visible = false
	if _args.get("spell", "0") == "1":
		fire.set("light_bake_mode", 3)
	world_node.add_child(fire)
	if _args.get("ball", "0") == "1":
		var ball := MeshInstance3D.new()
		var s := SphereMesh.new()
		s.radius = 0.16
		s.height = 0.32
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = Color(1.0, 0.75, 0.4)
		mat.emission_enabled = true
		mat.emission = Color(1.0, 0.5, 0.15)
		mat.emission_energy_multiplier = 6.0
		s.material = mat
		ball.mesh = s
		ball.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		ball.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		fire.add_child(ball)

	fire.position = _place(float(_args.get("stand", "0")))
	if _args.has("at"):
		var at := (_args.at as String).split_floats(",")
		fire.position = Vector3(at[0], at[1], at[2])
		_args.stand = "0"
	for i in int(_args.get("more", "0")):
		var other := fire.duplicate() as Light3D
		other.position = Vector3(-2.0 + 2.5 * i, 1.0 + 0.5 * i, 1.6)
		other.light_color = Color.from_hsv(0.35 + 0.17 * i, 0.9, 1.0)
		other.visible = true
		world_node.add_child(other)
	for i in int(_args.get("warm", "40")):
		await process_frame
	fire.visible = _args.get("fire", "1") == "1"
	var shots: PackedStringArray = _args.get("shots", "20").split(",")
	var last := int(shots[-1])
	var speed := float(_args.get("speed", "20"))
	var out: String = _args.out
	DirAccess.make_dir_recursive_absolute(out)
	if _args.has("time"): # Average time on the graphics card. The light stays where it is.
		var rid := root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(rid, true)
		var sum := 0.0
		for i in 60 + int(_args.time):
			await process_frame
			if i >= 60:
				sum += RenderingServer.viewport_get_measured_render_time_gpu(rid)
		print("done gpu %.3f ms" % (sum / int(_args.time)))
		quit()
		return
	# Frame 1 is the first one with the light. Meters along the path at frame i: (i - 1) * speed / 60.
	var begin := Time.get_ticks_usec()
	for i in range(1, last + 1):
		if not _args.has("stand"):
			fire.position = _place(float(i - 1) * speed / 60.0)
		cam.rotate_y(deg_to_rad(float(_args.get("pan", "0"))))
		if i > int(_args.get("on", "100000")): # The light goes out after this frame.
			fire.visible = false
		await process_frame
		if shots.has(str(i)):
			await RenderingServer.frame_post_draw
			var image := root.get_texture().get_image()
			image.convert(Image.FORMAT_RGBF)
			var f := FileAccess.open("%s/%04d.rgbf" % [out, i], FileAccess.WRITE)
			f.store_buffer(image.get_data())
			f.close()
	print("done ", image_size(), " ms per frame ", (Time.get_ticks_usec() - begin) / 1000.0 / last)
	quit()


func image_size() -> Vector2i:
	return root.get_texture().get_size()
