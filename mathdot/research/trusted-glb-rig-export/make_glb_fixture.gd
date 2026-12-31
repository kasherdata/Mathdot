
extends SceneTree
# Original tiny GLB; run only in an isolated scratch project. No input assets.
func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var target="res://qa_glb_fixture.glb"
	if FileAccess.file_exists(target):
		print('{"status":"REFUSED"}')
		quit(2)
		return
	var world=Node3D.new()
	world.name="Fixture"
	root.add_child(world)
	var skel=Skeleton3D.new()
	skel.name="Rig"
	world.add_child(skel)
	for b in 4:
		skel.add_bone("b%d"%b)
		if b>0:
			skel.set_bone_parent(b,b-1)
		skel.set_bone_rest(b,Transform3D(Basis.IDENTITY,Vector3(0,.15 if b else 0.0,0)))
	skel.reset_bone_poses(true)
	var skin=Skin.new()
	skin.set_bind_count(4)
	for i in 4:
		var bone=[2,0,3,1][i]
		if i%2==0:
			skin.set_bind_name(i,"b%d"%bone)
		else:
			skin.set_bind_bone(i,bone)
		skin.set_bind_pose(i,Transform3D(Basis.IDENTITY,Vector3(0,-.15*bone,0)))
	var a: Array=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(-.05,.03,0),Vector3(.05,.03,0),Vector3(0,.2,.02),Vector3(-.05,.22,0),Vector3(.05,.22,0),Vector3(0,.4,.02)])
	var bones=PackedInt32Array()
	var weights=PackedFloat32Array()
	for v in 6:
		var codes=[20000,15000,10000,20535] if v%2==0 else [10000,22000,15535,18000]
		for j in 4:
			bones.append(j)
			weights.append((float(codes[j])+.25)/65535.0)
	a[Mesh.ARRAY_BONES]=bones
	a[Mesh.ARRAY_WEIGHTS]=weights
	var mesh=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	var inst=MeshInstance3D.new()
	inst.name="Mesh"
	inst.mesh=mesh
	inst.skin=skin
	inst.skeleton=NodePath("../Rig")
	world.add_child(inst)
	var player=AnimationPlayer.new()
	player.name="AnimationPlayer"
	player.root_node=NodePath("..")
	var lib=AnimationLibrary.new()
	for ci in 3:
		var clip=Animation.new()
		clip.length=1.0
		for b in 4:
			var track=clip.add_track(Animation.TYPE_ROTATION_3D)
			clip.track_set_path(track,NodePath("Rig:b%d"%b))
			var axis=[Vector3.RIGHT,Vector3.UP,Vector3.FORWARD][(ci+b)%3]
			for k in 4:
				var angle=0.0 if k==0 else .2*(b+1)*sin((ci+1)*(k+1)*.7)
				clip.track_insert_key(track,float(k)/3.0,Quaternion(axis,angle))
		lib.add_animation("clip_%d"%ci,clip)
	player.add_animation_library(&"",lib)
	world.add_child(player)
	await process_frame
	var doc=GLTFDocument.new()
	var state=GLTFState.new()
	var ok=doc.append_from_scene(world,state)==OK
	if ok:
		ok=doc.write_to_filesystem(state,target)==OK
	world.free()
	print(JSON.stringify({"status":"OK" if ok else "REFUSED"}))
	quit(0 if ok else 2)
