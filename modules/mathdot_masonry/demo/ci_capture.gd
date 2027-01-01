extends SceneTree
## CI-only real renderer capture. A missing frame or renderer is fatal.
var target := Vector3(0, 1, -1.5)
func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	if RenderingServer.get_current_rendering_method() != "forward_plus":
		push_error("Forward+ required")
		quit(2)
		return
	var out := OS.get_environment("DOTS_ARTIFACT_DIR")
	if out.is_empty():
		push_error("DOTS_ARTIFACT_DIR is required")
		quit(2)
		return
	DirAccess.make_dir_recursive_absolute(out)
	var demo := (load("res://demo.tscn") as PackedScene).instantiate()
	root.add_child(demo)
	await process_frame
	var camera := root.get_camera_3d()
	if camera == null:
		push_error("No active demo camera")
		quit(2)
		return
	var args := OS.get_cmdline_user_args()
	var tag := ("ordinary" if "--flat" in args else "relief") + ("_night" if "--night" in args else "_day")
	var direction := (camera.position - target).normalized()
	for sample in [Vector2(14.0, 0.0), Vector2(6.5, 0.0), Vector2(36.0, 0.0), Vector2(14.0, 0.08), Vector2(14.0, 0.16)]:
		camera.position = target + direction.rotated(Vector3.UP, sample.y) * sample.x
		camera.look_at(target)
		for i in range(3):
			await process_frame
			await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		if image == null or image.is_empty() or image.get_width() != 960 or image.get_height() != 540:
			push_error("Missing 960x540 real viewport image")
			quit(2)
			return
		var dest := "%s/%s_%02dm_%02d.png" % [out,tag,int(sample.x),int(round(sample.y*100))]
		if image.save_png(dest) != OK:
			push_error("Could not save " + dest)
			quit(2)
			return
		print("FORWARD_PLUS_CAPTURE ", dest)
	quit()
