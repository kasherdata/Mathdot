extends SceneTree

func _initialize() -> void:
	var worked := true
	for pair in [["(a+)+c|z", "a".repeat(40) + "z"], ["^(\\w+,?)+;|!", "a".repeat(25) + "!"]]:
		var regexp := RegEx.create_from_string(pair[0])
		var start := Time.get_ticks_usec()
		var found := regexp.search(pair[1]) != null
		print("%s: found=%s time_us=%d" % [pair[0], found, Time.get_ticks_usec() - start])
		worked = worked and found
	quit(0 if worked else 1)
