extends Node
const PROOF = preload("res://proof.tres")
func _ready() -> void:
	var ok = name == "ReleaseFixture" and PROOF is Curve and PROOF.point_count == 2 and is_equal_approx(PROOF.sample(0.0),0.25) and is_equal_approx(PROOF.sample(1.0),0.75)
	print("RELEASE_PACK_PROOF=",ok," points=",PROOF.point_count," revision=mathdot-release-fixture-v1")
	get_tree().quit(0 if ok else 1)
