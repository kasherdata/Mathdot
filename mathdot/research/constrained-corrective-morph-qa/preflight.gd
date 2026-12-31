extends SceneTree
func _initialize()->void:call_deferred("_run")
func _run()->void:
	var sk:=Skeleton3D.new();sk.name="Sk";root.add_child(sk)
	sk.add_bone("a");sk.add_bone("b");sk.set_bone_rest(0,Transform3D.IDENTITY);sk.set_bone_rest(1,Transform3D.IDENTITY)
	sk.set_bone_pose_rotation(0,Quaternion(Vector3.UP,0.5));sk.set_bone_pose_rotation(1,Quaternion(Vector3.UP,-0.5))
	var a:Array=[];a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(1,0,0),Vector3(1,1,0),Vector3(1,0,1)])
	a[Mesh.ARRAY_BONES]=PackedInt32Array([0,1,0,0,0,1,0,0,0,1,0,0]);a[Mesh.ARRAY_WEIGHTS]=PackedFloat32Array([32767.0/65535.0,32768.0/65535.0,0,0,32767.0/65535.0,32768.0/65535.0,0,0,32767.0/65535.0,32768.0/65535.0,0,0])
	var blend:Array=[];blend.resize(Mesh.ARRAY_MAX);blend[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(0.1,0,0),Vector3(0.1,0,0),Vector3(0.1,0,0)])
	var m:=ArrayMesh.new();m.add_blend_shape("correct");m.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_RELATIVE;m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[blend])
	var inst:=MeshInstance3D.new();inst.name="Mesh";inst.mesh=m;sk.add_child(inst);inst.skeleton=NodePath("..");inst.set_blend_shape_value(0,1)
	sk.force_update_all_bone_transforms()
	await process_frame
	var mb:=inst.bake_mesh_from_current_blend_shape_mix()
	if mb==null:print("blend bake null");quit(1);return
	print("blend actual ",mb.surface_get_arrays(0)[Mesh.ARRAY_VERTEX])
	var child:=MeshInstance3D.new();child.mesh=mb;sk.add_child(child);child.skeleton=NodePath("..")
	await process_frame
	var sb:=child.bake_mesh_from_current_skeleton_pose()
	if sb==null:print("skeleton bake null");quit(1);return
	print("skeleton actual ",sb.surface_get_arrays(0)[Mesh.ARRAY_VERTEX])
	quit()
