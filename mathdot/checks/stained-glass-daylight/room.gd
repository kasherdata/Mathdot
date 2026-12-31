extends Node3D
## A room with one stained glass window and one clear skylight, under a sky and a sun. Arguments after "--":
##   elevation=30 azimuth=0      where the sun stands. At azimuth 0 it shines straight in through the window.
##   mode=daylight|before        MathdotStainedGlass with or without follow_daylight
##   mode=receiver rays=16       no node: the surface itself looks back through the glass and colors the real sun
##   correct=1                   rendering/mathdot/correct_area_light_pictures
##   probe=1                     writes the light on white matt surfaces to out/*.f32, or else a picture to out/room.png
##   shadow=1                    the daylight casts shadows
##   blocks=1                    a tall building outside covers the sun, and outside_mask knows about it

const PANE := Vector2(3.0, 4.0)
const PANE_AT := Vector3(-0.4, 3.2, 1.0) # The wall is 0.4 m thick, with the glass at its outer face.
const SKYLIGHT := Vector2(3.0, 3.0)
const SKYLIGHT_AT := Vector3(6.0, 6.3, -1.0)
const SKY := "shader_type sky;
void sky() { COLOR = EYEDIR.y > 0.0 ? mix(vec3(0.75, 0.85, 1.0), vec3(0.25, 0.45, 0.95), EYEDIR.y) : vec3(0.22, 0.2, 0.17); }"

const RECEIVER := "shader_type spatial;
render_mode diffuse_lambert, specular_disabled;
uniform sampler2D glass : source_color, repeat_disable, filter_nearest;
uniform int rays = 16;
varying vec3 world;
void vertex() { world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void light() {
	vec3 through = vec3(1.0);
	if (LIGHT_IS_DIRECTIONAL) {
		vec3 to_sun = normalize((INV_VIEW_MATRIX * vec4(LIGHT, 0.0)).xyz);
		vec3 side = normalize(cross(to_sun, vec3(0.0, 1.0, 0.0)));
		vec3 above = cross(side, to_sun);
		vec3 sum = vec3(0.0);
		for (int i = 0; i < rays; i++) {
			float r = sqrt((float(i) + 0.5) / float(rays)) * tan(radians(0.27));
			vec3 d = to_sun + r * (cos(float(i) * 2.39996) * side + sin(float(i) * 2.39996) * above);
			vec3 hit = world + d * ((-0.4 - world.x) / d.x);
			vec2 uv = vec2(0.5 - (hit.z - 1.0) / 3.0, 0.5 - (hit.y - 3.2) / 4.0);
			sum += d.x < 0.0 && all(greaterThan(uv, vec2(0.0))) && all(lessThan(uv, vec2(1.0))) ? textureLod(glass, uv, 0.0).rgb : vec3(1.0);
		}
		through = sum / float(rays);
	}
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * LIGHT_COLOR * through / PI;
}"

var args := {"rays": "16", "elevation": "30", "azimuth": "0", "mode": "daylight", "correct": "1", "probe": "0", "shadow": "0", "blocks": "0", "fog": "0", "exposure": "1", "out": "room.png", "frames": "160"}


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		args[parts[0]] = parts[1]
	ProjectSettings.set_setting("rendering/mathdot/correct_area_light_pictures", args.correct == "1")
	ProjectSettings.set_setting("rendering/mathdot/projectors_in_volumetric_fog", true)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = Sky.new()
	var material := ShaderMaterial.new()
	material.shader = Shader.new()
	material.shader.code = SKY
	environment.sky.sky_material = material
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR if args.probe == "1" else Environment.TONE_MAPPER_AGX
	environment.tonemap_exposure = float(args.exposure)
	if args.probe != "1":
		environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		environment.ambient_light_color = Color(0.7, 0.75, 0.85)
		environment.ambient_light_energy = 0.03
	if float(args.fog) > 0.0:
		environment.volumetric_fog_enabled = true
		environment.volumetric_fog_density = float(args.fog)
		environment.volumetric_fog_ambient_inject = 0.0
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)

	var e := deg_to_rad(float(args.elevation))
	var a := deg_to_rad(float(args.azimuth))
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.93, 0.82).linear_to_srgb()
	sun.light_energy = 1.6
	sun.light_angular_distance = 0.27
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 30.0
	sun.light_specular = 0.0 if args.probe == "1" else 0.5
	sun.look_at_from_position(Vector3.ZERO, Vector3(cos(e) * cos(a), -sin(e), cos(e) * sin(a)), Vector3.UP if e < 1.5 else Vector3.RIGHT)
	add_child(sun)

	_with_hole(Vector3(-0.2, 3.0, 0), Vector3(0.4, 6, 10.8), Vector3(-0.2, PANE_AT.y, PANE_AT.z), Vector3(0.4, PANE.y, PANE.x), 2, 1)
	_with_hole(Vector3(5, 6.15, 0), Vector3(10.8, 0.3, 10.8), Vector3(SKYLIGHT_AT.x, 6.15, SKYLIGHT_AT.z), Vector3(SKYLIGHT.x, 0.3, SKYLIGHT.y), 0, 2)
	_box(Vector3(5, -0.2, 0), Vector3(10.8, 0.4, 10.8))
	_box(Vector3(10.2, 3, 0), Vector3(0.4, 6, 10.8))
	_box(Vector3(5, 3, 5.2), Vector3(10, 6, 0.4))
	_box(Vector3(5, 3, -5.2), Vector3(10, 6, 0.4))

	var picture := ImageTexture.create_from_image(Image.load_from_file("res://out/glass.png"))
	var look := StandardMaterial3D.new()
	look.albedo_color = Color.BLACK
	look.metallic_specular = 0.0
	look.emission_enabled = true
	look.emission = Color.WHITE
	look.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	look.emission_texture = picture
	var at := Transform3D(Basis(Vector3(0, 0, -1), Vector3.UP, Vector3(1, 0, 0)), PANE_AT)
	if args.probe != "1":
		var pane := MeshInstance3D.new()
		pane.mesh = QuadMesh.new()
		pane.mesh.size = PANE
		pane.transform = at
		pane.material_override = look
		pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(pane)
	var window = ClassDB.instantiate("MathdotStainedGlass")
	window.texture = picture
	window.size = PANE
	window.height_above_floor = PANE_AT.y
	window.transform = at
	var skylight = ClassDB.instantiate("MathdotStainedGlass")
	skylight.size = SKYLIGHT
	skylight.height_above_floor = SKYLIGHT_AT.y
	skylight.transform = Transform3D(Basis(Vector3(1, 0, 0), Vector3(0, 0, 1), Vector3(0, -1, 0)), SKYLIGHT_AT)
	if args.blocks == "1":
		var building := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = Vector3(20, 60, 60)
		building.add_child(shape)
		building.position = Vector3(-80, 30, 0)
		add_child(building)
		window.outside_mask = 1
	if args.mode == "daylight":
		window.glass_material = look
		window.wall_depth = 0.4
		skylight.wall_depth = 0.3
		for node in [window, skylight]:
			node.follow_daylight = true
			node.scattering = 0.3
			node.daylight_range = 40.0
			node.daylight_shadow = args.shadow == "1"
		add_child(skylight)
	if args.mode != "receiver":
		add_child(window)

	if args.probe == "1":
		await _probe(window, skylight)
	else:
		for i in 3:
			_box(Vector3(3.2 + i * 1.6, 0.9, 2.2 - i * 1.7), Vector3(0.35, 1.8, 0.5))
		var ball := MeshInstance3D.new()
		ball.mesh = SphereMesh.new()
		ball.position = Vector3(2.6, 0.5, -1.0)
		ball.material_override = _white(0.75)
		add_child(ball)
		var camera := Camera3D.new()
		camera.fov = 78
		add_child(camera)
		camera.look_at_from_position(Vector3(9.6, 3.0, -4.4), Vector3(1.6, 2.5, 1.2))
		for i in int(args.frames):
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("res://out/" + args.out)
	get_tree().quit()


func _probe(window: Node, skylight: Node) -> void:
	var views := [["r_floor", Transform3D(Basis(Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3.UP), Vector3(5, 0.02, 0)), Vector2(10, 10)],
		["r_figure", Transform3D(Basis(Vector3(0, 0, 1), Vector3.UP, Vector3(-1, 0, 0)), Vector3(3, 1, 1)), Vector2(4, 2)],
		["r_side", Transform3D(Basis(Vector3(1, 0, 0), Vector3.UP, Vector3(0, 0, 1)), Vector3(3.5, 1, -1)), Vector2(4, 2)],
		["r_close", Transform3D(Basis(Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3.UP), Vector3(5, 0.02, 1)), Vector2(2, 2)]]
	for v in views:
		var viewport := SubViewport.new()
		viewport.size = Vector2i(v[2] * (10.0 if v[0] != "r_close" else 100.0))
		viewport.use_hdr_2d = true
		viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(viewport)
		var plane := MeshInstance3D.new()
		plane.mesh = QuadMesh.new()
		plane.mesh.size = v[2]
		plane.material_override = _white(1.0)
		if args.mode == "receiver":
			var receiver := ShaderMaterial.new()
			receiver.shader = Shader.new()
			receiver.shader.code = RECEIVER
			receiver.set_shader_parameter("glass", ImageTexture.create_from_image(Image.load_from_file("res://out/glass.png")))
			receiver.set_shader_parameter("rays", int(args.rays))
			plane.material_override = receiver
		plane.transform = v[1]
		plane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		viewport.add_child(plane)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = v[2].y
		camera.near = 0.001
		camera.far = 0.02
		camera.transform = v[1].translated_local(Vector3(0, 0, 0.01))
		viewport.add_child(camera)
		for i in (int(args.frames) if v[0] == "r_floor" else 6):
			await RenderingServer.frame_post_draw
		var image := viewport.get_texture().get_image()
		image.convert(Image.FORMAT_RGBF)
		var file := FileAccess.open("res://out/%s.f32" % v[0], FileAccess.WRITE)
		file.store_buffer(image.get_data())
		file.close()
		viewport.free()
	if args.mode == "daylight":
		print("glass ", window.get_glass_light(), " skylight ", skylight.get_glass_light())


func _white(albedo: float) -> StandardMaterial3D:
	var white := StandardMaterial3D.new()
	white.albedo_color = Color(albedo, albedo, albedo)
	white.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT
	white.metallic_specular = 0.0 if args.probe == "1" else 0.4
	white.roughness = 1.0 if args.probe == "1" else 0.6
	return white


func _box(at: Vector3, size: Vector3) -> void:
	var box := MeshInstance3D.new()
	box.mesh = BoxMesh.new()
	box.mesh.size = size
	box.position = at
	box.material_override = _white(0.75)
	add_child(box)


## A wall with a hole. u and v are the two axes along the wall.
func _with_hole(at: Vector3, size: Vector3, hole_at: Vector3, hole: Vector3, u: int, v: int) -> void:
	for side in [-1.0, 1.0]:
		var edge: float = at[u] + side * size[u] * 0.5
		var rim: float = hole_at[u] + side * hole[u] * 0.5
		var p := at
		var s := size
		p[u] = (edge + rim) * 0.5
		s[u] = absf(edge - rim)
		_box(p, s)
		edge = at[v] + side * size[v] * 0.5
		rim = hole_at[v] + side * hole[v] * 0.5
		p = at
		s = size
		p[u] = hole_at[u]
		s[u] = hole[u]
		p[v] = (edge + rim) * 0.5
		s[v] = absf(edge - rim)
		_box(p, s)
