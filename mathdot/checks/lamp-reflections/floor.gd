extends SceneTree
# A polished, uneven floor under eight glowing balls, seen from the camera of a game that looks down.
# godot --path . -s floor.gd -- [glints] [plain] [out=picture.png] [frames=300]
#   glints: the floor uses the shader piece glinting_floor.   plain: lamps without a size.
# The switch rendering/mathdot/correct_lamp_size_reflections is set in project.godot. Prints the graphics card's time.


func _initialize() -> void:
	run()


func run() -> void:
	var args := {}
	for a in OS.get_cmdline_user_args():
		var parts := a.split("=")
		args[parts[0]] = parts[1] if parts.size() > 1 else "1"
	var noise := FastNoiseLite.new()
	noise.frequency = 0.03
	var picture := noise.get_seamless_image(1024, 1024)
	picture.bump_map_to_normal_map(6.0)
	picture.generate_mipmaps(true)
	var bumps := ImageTexture.create_from_image(picture)

	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(40, 40)
	floor_mesh.mesh = plane
	if args.has("glints"):
		var shader := Shader.new()
		shader.code = """shader_type spatial;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
varying mat4 glint_slopes;
varying vec3 glint_range;
varying mat3 glint_frame;
""" + MathdotShaders.get_include("glinting_floor").code + """
void fragment() {
	vec2 uv = UV * 8.0;
	glint_slopes = mathdot_glint_slopes(bumps, uv, vec2(textureSize(bumps, 0)), 1.0);
	glint_range = mathdot_glint_range(glint_slopes);
	glint_frame = mat3(TANGENT, BINORMAL, NORMAL);
	ALBEDO = vec3(0.25);
	ROUGHNESS = 0.12;
	NORMAL_MAP = texture(bumps, uv).rgb;
}
void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * max(dot(NORMAL, LIGHT), 0.0) / PI;
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT * mathdot_glints(glint_slopes, glint_range, glint_frame, LIGHT, VIEW, ROUGHNESS, LIGHT_DISC, vec3(0.04));
}
"""
		var material := ShaderMaterial.new()
		material.shader = shader
		material.set_shader_parameter("bumps", bumps)
		floor_mesh.material_override = material
	else:
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(0.25, 0.25, 0.25).linear_to_srgb()
		material.roughness = 0.12
		material.normal_enabled = true
		material.normal_texture = bumps
		material.uv1_scale = Vector3(8, 8, 8)
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		floor_mesh.material_override = material
	root.add_child(floor_mesh)

	for i in 8:
		var radius := 0.08 if i < 4 else 0.3
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(-4.5 + 3.0 * (i % 4), 1.2, -1.5 + 3.5 * (i / 4))
		lamp.light_color = Color(1, 0.7, 0.4) if i % 2 else Color(0.4, 0.8, 1)
		lamp.light_energy = 1.5
		lamp.omni_range = 12
		lamp.omni_attenuation = 2
		lamp.light_size = 0.0 if args.has("plain") else radius
		root.add_child(lamp)
		var ball := MeshInstance3D.new()
		var sphere := SphereMesh.new()
		sphere.radius = radius
		sphere.height = 2 * radius
		ball.mesh = sphere
		var glow := StandardMaterial3D.new()
		glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		glow.albedo_color = lamp.light_color
		glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA # Keeps it out of screen-space reflections.
		ball.material_override = glow
		lamp.add_child(ball)

	var camera := Camera3D.new()
	camera.fov = 40
	root.add_child(camera)
	await process_frame
	camera.look_at_from_position(Vector3(0, 9.2, 11), Vector3(0, 0, 0.5))
	var frames := int(args.get("frames", "300"))
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var times: Array[float] = []
	for i in frames:
		await process_frame
		if i >= frames / 3:
			times.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
	times.sort()
	print("graphics card, median: %.3f ms" % times[times.size() / 2])
	if args.has("out"):
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(args.out)
	quit()
