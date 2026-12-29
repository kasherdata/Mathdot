extends MeshInstance3D
signal placement_changed

func _ready()->void:
	set_notify_local_transform(true)

func _notification(what:int)->void:
	if what==NOTIFICATION_LOCAL_TRANSFORM_CHANGED:
		placement_changed.emit()
