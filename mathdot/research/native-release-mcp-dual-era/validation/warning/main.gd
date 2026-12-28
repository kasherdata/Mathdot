extends Node
@export var curve: Curve
func has_required_action() -> bool:
	return InputMap.has_action("fixture_jump")
