extends Node

func _ready() -> void:
	var role := "short" if "--fixture-short" in OS.get_cmdline_user_args() else "long" if "--fixture-long" in OS.get_cmdline_user_args() else ""
	if role.is_empty():
		get_tree().quit(1)
		return
	var started := FileAccess.open("user://" + role + "_started.txt", FileAccess.WRITE)
	if not started:
		get_tree().quit(2)
		return
	started.store_string("started")
	started.close()
	print("DISPOSABLE_GAME_STARTED=", role)
	await get_tree().create_timer(3.0 if role == "short" else 10.0).timeout
	var finished := FileAccess.open("user://" + role + "_finished.txt", FileAccess.WRITE)
	if not finished:
		get_tree().quit(3)
		return
	finished.store_string("finished")
	finished.close()
	print("DISPOSABLE_GAME_FINISHED=", role)
	get_tree().quit()
