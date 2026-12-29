extends SceneTree
func _initialize():call_deferred("_run")
func _run():
 await physics_frame
 var state=root.world_3d.direct_space_state
 print("native class=",state.get_class()," script has closest-volume method=",state.has_method("get_closest_point_to_object_volume"))
 quit()
