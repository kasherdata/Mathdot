extends SceneTree
func _initialize() -> void:
	var args = OS.get_cmdline_user_args()
	if args.size() != 1 or not ["A", "B"].has(args[0]):
		quit(2)
		return
	var id = args[0]
	var path = "user://test-session.txt"
	if FileAccess.file_exists(path):
		push_error("unexpected existing save state")
		quit(1)
		return
	var f = FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		quit(1)
		return
	f.store_string(id)
	f.close()
	print("RUN_STARTED=",id)
	for i in range(2 if id=="A" else 5):
		await create_timer(0.5).timeout
		if FileAccess.get_file_as_string(path) != id:
			push_error("session data changed")
			quit(1)
			return
		print("RUN_TICK=",id,":",i+1)
	print("RUN_COMPLETED=",id)
	quit(0)
