@tool
extends EditorPlugin

func _enter_tree() -> void:
	call_deferred("_test")

func _test() -> void:
	await get_tree().create_timer(5.0).timeout
	print("SETTLED_DOC_FIXTURE_EXIT")
	get_tree().quit()
