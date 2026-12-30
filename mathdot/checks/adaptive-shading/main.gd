extends Node3D
# A wall with a shader that costs much. Its left half is nearly plain, its right half has fine detail.
# Arguments: off | texture | adaptive, then msaa and prepass if wanted. Prints the graphics time and saves a picture.

const CODE := "shader_type spatial; render_mode unshaded;
void fragment() {
	float x = 0.0;
	for (int i = 0; i < 400; i++) { x += sin(x + UV.x * 3.0 + float(i)) * 0.001; }
	vec2 p = UV * vec2(1920.0, 1080.0);
	float detail = step(0.5, UV.x) * (0.25 * sin(p.x * 1.3) * sin(p.y * 1.7));
	ALBEDO = vec3(0.4 + 0.02 * UV.y + detail + x * 0.0001);
}"

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var mode: String = args[0]
	var view := get_viewport()
	if "msaa" in args: view.msaa_3d = Viewport.MSAA_4X
	var cam := Camera3D.new(); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.size = 9.0; cam.position.z = 5.0; add_child(cam)
	var wall := MeshInstance3D.new(); var quad := QuadMesh.new(); quad.size = Vector2(16, 9)
	var mat := ShaderMaterial.new(); mat.shader = Shader.new(); mat.shader.code = CODE; quad.material = mat; wall.mesh = quad; add_child(wall)
	if mode == "texture":
		# Red: rate across, green: rate down. The whole picture at the coarsest rate.
		var img := Image.create(64, 64, false, Image.FORMAT_RGBA8); img.fill(Color(1, 1, 0)); view.vrs_mode = Viewport.VRS_TEXTURE; view.vrs_texture = ImageTexture.create_from_image(img)
	elif mode == "adaptive":
		view.vrs_mode = Viewport.VRS_ADAPTIVE
	RenderingServer.viewport_set_measure_render_time(view.get_viewport_rid(), true)
	for i in 60: await get_tree().process_frame
	var times: Array[float] = []
	for i in 200:
		await get_tree().process_frame
		times.append(RenderingServer.viewport_get_measured_render_time_gpu(view.get_viewport_rid()))
	times.sort()
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_absolute("res://out"); FileAccess.open("res://out/.gdignore", FileAccess.WRITE)
	view.get_texture().get_image().save_png("res://out/%s.png" % "_".join(args))
	print("RESULT %-22s %.3f ms" % [" ".join(args), times[100]])
	get_tree().quit()
