extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	if DisplayServer.get_name().to_lower() == "headless":
		printerr("GPU_SMOKE_FAILED: headless")
		quit(1)
		return
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	var material = scene.get_node("Pattern").material
	material.set_shader_parameter("animate", false)
	for i in range(16):
		await process_frame
		await RenderingServer.frame_post_draw
	var img = root.get_texture().get_image()
	if img == null or img.is_empty():
		printerr("GPU_SMOKE_FAILED: no pixels")
		quit(1)
		return
	var lo: float = 1.0
	var hi: float = 0.0
	for y in range(32, img.get_height(), 16):
		for x in range(16, img.get_width(), 16):
			var pix: Color = img.get_pixel(x,y)
			lo = minf(lo,pix.r)
			hi = maxf(hi,pix.r)
	if hi - lo < 0.02 or img.save_png("res://screen.png") != OK:
		printerr("GPU_SMOKE_FAILED: invalid capture")
		quit(1)
		return
	print("GPU_SMOKE_RESULT=", JSON.stringify({"adapter":RenderingServer.get_video_adapter_name(),"vendor":RenderingServer.get_video_adapter_vendor(),"api":RenderingServer.get_video_adapter_api_version(),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"rendered_frames":16,"size":[img.get_width(),img.get_height()],"red_min":lo,"red_max":hi}))
	quit(0)

