extends SceneTree
func _initialize()->void:
	var root:=Node3D.new()
	root.name="MathdotPreview"
	var skeleton:=Skeleton3D.new()
	skeleton.name="Skeleton"
	root.add_child(skeleton)
	skeleton.owner=root
	skeleton.add_bone("Root")
	skeleton.add_bone("Tip")
	skeleton.set_bone_parent(1,0)
	skeleton.set_bone_rest(0,Transform3D.IDENTITY)
	skeleton.set_bone_rest(1,Transform3D(Basis.IDENTITY,Vector3.RIGHT))
	skeleton.reset_bone_poses()
	var player:=AnimationPlayer.new()
	player.name="Player"
	root.add_child(player)
	player.owner=root
	var library:=AnimationLibrary.new()
	var clip:=Animation.new()
	clip.length=1.0
	var p:=clip.add_track(Animation.TYPE_POSITION_3D)
	clip.track_set_path(p,NodePath("Skeleton:Root"))
	clip.position_track_insert_key(p,0.0,Vector3.ZERO)
	clip.position_track_insert_key(p,1.0,Vector3.UP)
	var r:=clip.add_track(Animation.TYPE_ROTATION_3D)
	clip.track_set_path(r,NodePath("Skeleton:Root"))
	clip.rotation_track_insert_key(r,0.0,Quaternion.IDENTITY)
	clip.rotation_track_insert_key(r,1.0,Quaternion(Vector3.BACK,PI/2))
	library.add_animation("Preview",clip)
	player.add_animation_library("",library)
	var packed:=PackedScene.new()
	var ok:=packed.pack(root)==OK
	if ok:
		ok=ResourceSaver.save(packed,"res://mathdot_preview_fixture.tscn")==OK
	root.free()
	print("PREVIEW_GENERATED=",ok)
	quit(0 if ok else 1)
