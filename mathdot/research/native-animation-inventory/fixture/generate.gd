extends SceneTree
func _initialize()->void:
	var good:=make_fixture("good")
	var diagnostic:=make_fixture("diagnostic")
	print("INVENTORY_FIXTURES_GENERATED=",good and diagnostic)
	quit(0 if good and diagnostic else 1)
func position(a:Animation,path:NodePath,keys:int=2)->int:
	var t:=a.add_track(Animation.TYPE_POSITION_3D)
	a.track_set_path(t,path)
	for k in range(keys):
		var x:=float(k)/float(keys-1)
		a.position_track_insert_key(t,x,Vector3(0,x,0))
	return t
func rotation(a:Animation,path:NodePath)->int:
	var t:=a.add_track(Animation.TYPE_ROTATION_3D)
	a.track_set_path(t,path)
	for k in range(3):
		var x:=float(k)/2.0
		a.rotation_track_insert_key(t,x,Quaternion(Vector3.BACK,PI*x/2))
	return t
func make_fixture(kind:String)->bool:
	var scene:=Node3D.new()
	scene.name="InventoryFixture"
	var s:=Skeleton3D.new()
	s.name="Rig"
	scene.add_child(s)
	s.owner=scene
	s.add_bone("Root")
	s.add_bone("Tip")
	s.set_bone_parent(1,0)
	s.set_bone_rest(0,Transform3D.IDENTITY)
	s.set_bone_rest(1,Transform3D(Basis.IDENTITY,Vector3.RIGHT))
	s.reset_bone_poses()
	var player:=AnimationPlayer.new()
	player.name="AnimationPlayer"
	scene.add_child(player)
	player.owner=scene
	var library:=AnimationLibrary.new()
	if kind=="good":
		var idle:=Animation.new()
		idle.length=1.0
		position(idle,NodePath("Rig:Root"))
		rotation(idle,NodePath("Rig:Root"))
		library.add_animation("Idle",idle)
		var combat:=AnimationLibrary.new()
		var wave:=Animation.new()
		wave.length=2.0
		var t:=wave.add_track(Animation.TYPE_SCALE_3D)
		wave.track_set_path(t,NodePath("Rig:Tip"))
		wave.scale_track_insert_key(t,0.0,Vector3.ONE)
		wave.scale_track_insert_key(t,2.0,Vector3(1,1.25,1))
		combat.add_animation("Wave",wave)
		player.add_animation_library("combat",combat)
	else:
		var d:=Animation.new()
		d.length=1.0
		position(d,NodePath("Rig:Missing"))
		position(d,NodePath("../Outside:Root"))
		position(d,NodePath("WrongRig:Root"))
		var imported:=position(d,NodePath("Rig:Tip"))
		d.track_set_imported(imported,true)
		var disabled:=rotation(d,NodePath("Rig:Tip"))
		d.track_set_enabled(disabled,false)
		var method:=d.add_track(Animation.TYPE_METHOD)
		d.track_set_path(method,NodePath("."))
		d.track_insert_key(method,0.5,{"method":&"fixture_never_execute","args":[]})
		var over:=position(d,NodePath("Rig:Root"))
		d.position_track_insert_key(over,1.5,Vector3.ZERO)
		library.add_animation("Diagnostic",d)
		var many:=Animation.new()
		many.length=1.0
		position(many,NodePath("Rig:Root"),257)
		library.add_animation("ManyKeys",many)
		var shared:=Animation.new()
		shared.length=1.0
		position(shared,NodePath("Rig:Root"))
		library.add_animation("SharedA",shared)
		library.add_animation("SharedB",shared)
	player.add_animation_library("",library)
	var packed:=PackedScene.new()
	var ok:=packed.pack(scene)==OK
	if ok:
		ok=ResourceSaver.save(packed,"res://inventory_"+kind+".tscn")==OK
	scene.free()
	return ok
