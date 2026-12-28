extends SceneTree

var game: Node
func _initialize() -> void:
	call_deferred("run")
func wait_ticks(n: int) -> void:
	for i in n:
		await physics_frame
func hold(action: String,n: int) -> void:
	Input.action_press(action)
	await wait_ticks(n)
	Input.action_release(action)
	await wait_ticks(2)
func capture(name: String) -> bool:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if image == null or image.is_empty():
		printerr("OWN_VIEWPORT_EMPTY")
		return false
	var status := image.save_png("res://"+name+".png")
	print("OWN_VIEWPORT "+name+" size="+str(image.get_size())+" status="+str(status))
	return status == OK
func run() -> void:
	if DisplayServer.get_name().to_lower() == "headless":
		printerr("VISUAL_CONTEXT_UNAVAILABLE")
		quit(1)
		return
	game = load("res://ridge.tscn").instantiate()
	root.add_child(game)
	await wait_ticks(4)
	var ok := await capture("ridge-menu")
	await hold("ridge_start",1)
	await hold("ridge_left",18)
	await hold("ridge_forward",36)
	ok = (await capture("ridge-play")) and ok
	print("OWN_VIEWPORT_STATE stage=",game.stage," checkpoints=",game.next_checkpoint)
	quit(0 if ok and game.stage==1 and game.next_checkpoint==1 else 1)
