extends SceneTree
func _initialize() -> void:
	var root:=Node3D.new()
	root.name="MathdotAnimationFixture"
	var skeleton:=Skeleton3D.new()
	skeleton.name="Skeleton"
	root.add_child(skeleton)
	skeleton.owner=root
	skeleton.add_bone("Root")
	skeleton.set_bone_rest(0,Transform3D.IDENTITY)
	var player:=AnimationPlayer.new()
	player.name="Player"
	root.add_child(player)
	player.owner=root
	var library:=AnimationLibrary.new()
	for name in ["Rise","Control"]:
		var a:=Animation.new()
		a.length=1.0
		var t:=a.add_track(Animation.TYPE_POSITION_3D)
		a.track_set_path(t,NodePath("Skeleton:Root"))
		a.position_track_insert_key(t,0.0,Vector3.ZERO)
		a.position_track_insert_key(t,1.0,Vector3(0,1,0) if name=="Rise" else Vector3(1,0,0))
		library.add_animation(name,a)
	player.add_animation_library("",library)
	var packed:=PackedScene.new()
	if packed.pack(root)!=OK:
		root.free()
		quit(1)
		return
	var err:=ResourceSaver.save(packed,"res://mathdot_animation_fixture.tscn")
	root.free()
	print("FIXTURE_GENERATED=",err==OK)
	quit(0 if err==OK else 1)
