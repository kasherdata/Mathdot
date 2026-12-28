extends SceneTree
const MAIN=preload("res://main.tscn")
var game:Control
func _initialize()->void:
	call_deferred("run")
func tick(n:int=1)->void:
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw
func key(k:Key)->void:
	var ev=InputEventKey.new()
	ev.physical_keycode=k
	ev.keycode=k
	ev.pressed=true
	Input.parse_input_event(ev)
	Input.flush_buffered_events()
	await tick()
	ev=InputEventKey.new()
	ev.physical_keycode=k
	ev.keycode=k
	ev.pressed=false
	Input.parse_input_event(ev)
	Input.flush_buffered_events()
	await tick()
func capture(name:String)->bool:
	await tick(3)
	var im=root.get_texture().get_image()
	if im==null or im.is_empty() or im.get_width()!=960 or im.get_height()!=540:
		return false
	var err=im.save_png("res://capture_"+name+".png")
	print("SIGNAL_CAPTURE=",JSON.stringify({"image":name,"size":[im.get_width(),im.get_height()],"state":game.snapshot(),"save_ok":err==OK}))
	return err==OK
func wait_active(index:int)->bool:
	for i in range(180):
		if game.snapshot().active==index:
			return true
		await tick()
	return false
func run()->void:
	if DisplayServer.get_name()=="headless":
		quit(2);return
	root.size=Vector2i(960,540)
	game=MAIN.instantiate()
	root.add_child(game)
	await tick(4)
	if not await capture("menu"):
		quit(1);return
	await key(KEY_ENTER)
	if not await wait_active(0):
		quit(1);return
	await tick(12)
	if not await capture("active"):
		quit(1);return
	await key(KEY_1)
	for i in [2,1]:
		if not await wait_active(i):
			quit(1);return
		await key([KEY_1,KEY_2,KEY_3][i])
	if game.snapshot().mode!="WIN" or not await capture("win"):
		quit(1);return
	await key(KEY_R)
	for i in range(3):
		await key(KEY_1)
	if game.snapshot().mode!="LOSE" or not await capture("lose"):
		quit(1);return
	quit(0)
