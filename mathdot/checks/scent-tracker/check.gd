extends SceneTree

func _initialize() -> void:
	if not ClassDB.class_exists("MathdotScentTracker"):
		printerr("Missing MathdotScentTracker")
		quit(1)
		return
	var search: RefCounted = ClassDB.instantiate("MathdotScentTracker")
	if not search.call("set_prior", PackedFloat64Array([2.0, 1.0, 1.0])):
		quit(2)
		return
	var outcomes: PackedFloat64Array = ClassDB.class_call_static("MathdotScentTracker", "make_count_likelihoods", PackedFloat64Array([0.0, 1.0, 2.0]))
	var score: float = search.call("score_action", PackedFloat64Array([0.0, 1.0, 2.0]), outcomes, 0, true)
	if not is_finite(score) or score < 0.0:
		quit(3)
		return
	if not search.call("observe", PackedFloat64Array([0.1, 0.2, 0.8]), -1):
		quit(4)
		return
	var belief: PackedFloat64Array = search.call("get_belief")
	if not is_equal_approx(belief[0], 1.0 / 6.0) or not is_equal_approx(belief[1], 1.0 / 6.0) or not is_equal_approx(belief[2], 2.0 / 3.0):
		quit(5)
		return
	print("Mathdot ScentTracker belief ", belief, " / action score ", score)
	quit(0)
