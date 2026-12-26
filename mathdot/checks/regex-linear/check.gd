extends SceneTree
## A script-level regression for opt-in existence-only matching.
## Exit 2 on Godot without MathdotRegex; exit 1 if a result is wrong.

func _initialize() -> void:
	if not ClassDB.class_exists("MathdotRegex"):
		push_error("MathdotRegex not available")
		quit(2)
		return
	var regex: Object = ClassDB.instantiate("MathdotRegex")
	var total := 0
	for pair in [["(a+)+c|z", "a".repeat(40) + "z", true],
			["^(\\w+,?)+;|!", "a".repeat(25) + "!", true],
			["(a+)+c|z", "a".repeat(100000) + "z", true],
			["(a+)+c|z", "a".repeat(100000) + "x", false],
			["((a?)*)*b", "a".repeat(100000), false],
			["^[a-z\\d]+$", "abc42", true],
			["\\bcat\\b", "bobcat", false],
			["\\x{03a9}", "Ω", true]]:
		if regex.compile(pair[0]) != OK:
			push_error("Compile failed: " + regex.get_error_message())
			quit(1)
			return
		var start := Time.get_ticks_usec()
		var found: int = regex.search(pair[1])
		print("pattern=%s states=%d length=%d result=%d time_us=%d" % [pair[0], regex.get_state_count(), pair[1].length(), found, Time.get_ticks_usec() - start])
		if found != (1 if pair[2] else 0):
			quit(1)
			return
		total += 1
	if regex.compile("(a)\\1") == OK or regex.search("aa") != -1 or regex.is_valid() or regex.get_error_message().is_empty():
		push_error("Unsupported backreference must invalidate compilation.")
		quit(1)
		return
	total += 1
	if regex.compile("a") != OK or regex.search("ba") != 1 or regex.search("ba", true) != 0 or regex.search("a", true) != 1:
		quit(1)
		return
	total += 1
	print("PASS: ", total, " public GDScript regression groups")
	quit(0)
