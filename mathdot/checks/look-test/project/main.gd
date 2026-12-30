extends Node3D
## Usage: godot --path proj -- cam=hall preset=best frames=90 out=/tmp/x.png [export=/tmp/x.glb]
const World := preload("res://world.gd")
const CAMS := {
	"yard": [Vector3(4.9, 1.7, 5.6), Vector3(-1.6, 1.5, -5.0), 62.0, 0.55],
	"hall": [Vector3(-5.3, 1.65, -13.6), Vector3(1.6, 1.15, -8.2), 66.0, 1.5],
	"metal": [Vector3(0.55, 1.12, -7.35), Vector3(-0.35, 0.83, -8.62), 40.0, 1.5],
	"plants": [Vector3(-1.2, 1.25, -2.0), Vector3(-3.9, 0.62, -4.0), 46.0, 0.55],
	"cloth": [Vector3(0.7, 1.25, -9.0), Vector3(3.2, 0.5, -11.9), 50.0, 1.8],
}
var a := {}
func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]
	if a.has("raw"):
		show_raw()
		return
	World.build(self)
	if a.has("clay"): # For measuring: one grey, dull material everywhere.
		var clay := StandardMaterial3D.new()
		clay.albedo_color = Color(0.735, 0.735, 0.735) # 0.5 linear
		clay.roughness = 1.0
		clay.metallic_specular = 0.0
		for n: Node in find_children("*", "MeshInstance3D", true, false): (n as MeshInstance3D).material_override = clay
	if a.has("export"):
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
	env.tonemap_exposure = c[3]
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
	if a.has("debug"): get_viewport().debug_draw = int(a.debug) as Viewport.DebugDraw
	var t := Time.get_ticks_msec()
	for i in int(a.get("frames", "60")):
		await RenderingServer.frame_post_draw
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
	env.tonemap_exposure = CAMS[a.cam][3]
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	for i in 3:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a.out)
	get_tree().quit()
