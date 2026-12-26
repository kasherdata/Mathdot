extends SceneTree

func _initialize() -> void:
	if not ClassDB.class_exists("MathdotStatistics") or not ClassDB.class_has_method("MathdotStatistics", "split_matchups"):
		printerr("Missing MathdotStatistics.split_matchups")
		quit(1)
		return
	# ClassDB invocation also parses on official Godot.
	var result: Variant = ClassDB.class_call_static("MathdotStatistics", "split_matchups", PackedInt64Array([0, 13, 4, 1, 0, 13, 1, 1, 0]), 3)
	if not result is Dictionary:
		quit(3)
		return
	var expected := log(3.0)
	if not is_equal_approx(result.cycle_share, 1.0 / 3.0) or not is_equal_approx(result.strengths[0], expected) or not is_equal_approx(result.strengths[1], 0.0) or not is_equal_approx(result.strengths[2], -expected):
		printerr("Wrong split: ", result)
		quit(4)
		return
	print("Mathdot split_matchups: ", result)
	quit(0)
