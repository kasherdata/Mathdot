extends Node
## Measures any of the test places from the outside. run.py adds it to the project as an autoload and
## passes its orders in the environment variable TOGETHER. It waits until the picture has settled,
## collects the graphics card's own time stamps, saves a picture and quits.

var orders: Dictionary


func _ready() -> void:
	orders = JSON.parse_string(OS.get_environment("TOGETHER"))
	process_mode = Node.PROCESS_MODE_ALWAYS
	# Real time, not frames: light and exposure need both to settle.
	var start := Time.get_ticks_msec()
	var frames := 0
	while frames < int(orders.warm_frames) or Time.get_ticks_msec() - start < float(orders.warm_seconds) * 1000.0:
		await RenderingServer.frame_post_draw
		frames += 1
	if orders.clip:
		await clip()
	else:
		await measure()
	get_tree().quit()


func measure() -> void:
	var rd := RenderingServer.get_rendering_device()
	var totals: Array[float] = []
	var passes := {}
	var cpu: Array[float] = []
	var last_frame := -1
	var start := Time.get_ticks_usec()
	var count := int(orders.count)
	for i in count:
		await RenderingServer.frame_post_draw
		cpu.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
		if rd.get_captured_timestamps_frame() == last_frame:
			continue
		last_frame = rd.get_captured_timestamps_frame()
		var n := rd.get_captured_timestamps_count()
		if n < 2:
			continue
		totals.append((rd.get_captured_timestamp_gpu_time(n - 1) - rd.get_captured_timestamp_gpu_time(0)) / 1e6)
		for k in n - 1:
			var title := rd.get_captured_timestamp_name(k).trim_prefix("> ").trim_prefix("< ")
			var took := (rd.get_captured_timestamp_gpu_time(k + 1) - rd.get_captured_timestamp_gpu_time(k)) / 1e6
			passes[title] = passes.get(title, 0.0) + took
	var wall := (Time.get_ticks_usec() - start) / 1000.0 / count
	totals.sort()
	cpu.sort()
	for k: String in passes:
		passes[k] = snappedf(passes[k] / maxi(totals.size(), 1), 0.001)
	var image := get_viewport().get_texture().get_image()
	var result := {
		"gpu_ms": snappedf(totals[totals.size() / 2], 0.001) if totals else -1.0,
		"gpu_ms_worst_5_percent": snappedf(totals[int(totals.size() * 0.95)], 0.001) if totals else -1.0,
		"cpu_ms": snappedf(cpu[cpu.size() / 2], 0.001),
		"frame_ms": snappedf(wall, 0.001),
		"passes": passes,
		"size": [image.get_width(), image.get_height()],
		"adapter": RenderingServer.get_video_adapter_name(),
		"driver": RenderingServer.get_current_rendering_driver_name(),
		"video_memory_mb": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 0.1),
	}
	image.save_png(orders.picture + ".png")
	FileAccess.open(orders.report, FileAccess.WRITE).store_string(JSON.stringify(result, "\t"))


## Twelve pictures while the camera moves sideways and turns, on one sheet, to look for trails and flicker.
func clip() -> void:
	var cam := get_viewport().get_camera_3d()
	var sheet: Image
	for i in 96:
		cam.position += cam.basis.x * 0.04
		cam.rotate_y(deg_to_rad(0.25))
		await RenderingServer.frame_post_draw
		if i % 8 == 7:
			var image := get_viewport().get_texture().get_image()
			image.convert(Image.FORMAT_RGB8)
			image.resize(640, 360, Image.INTERPOLATE_LANCZOS)
			if not sheet:
				sheet = Image.create_empty(640 * 3, 360 * 4, false, Image.FORMAT_RGB8)
			var k := i / 8
			sheet.blit_rect(image, Rect2i(0, 0, 640, 360), Vector2i(k % 3 * 640, k / 3 * 360))
	sheet.save_jpg(orders.picture + ".jpg", 0.9)
	FileAccess.open(orders.report, FileAccess.WRITE).store_string("{}")
