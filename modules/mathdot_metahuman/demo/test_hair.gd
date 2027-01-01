extends SceneTree
const Hair = preload("../hair/cards.gd")
var checks := 0
func check(v: bool):
	if not v:
		push_error("hair cards test failed")
		quit(1)
		assert(v)
	checks += 1
func _initialize():
	var hair=Hair.new()
	var curves: Array=[]
	for i in 24:
		curves.append(PackedVector3Array([Vector3(i*.004,0,0),Vector3(i*.004,-.05,.01),Vector3(i*.004,-.1,.03)]))
	var mesh0=hair.build(curves,.004,1)
	var mesh1=hair.build(curves,.004,2)
	var mesh2=hair.build(curves,.004,4)
	check(mesh0.surface_get_array_index_len(0)==24*12)
	check(mesh1.surface_get_array_index_len(0)==12*12)
	check(mesh2.surface_get_array_index_len(0)==6*12)
	var a=mesh0.surface_get_arrays(0)
	for i in range(0,a[Mesh.ARRAY_VERTEX].size(),2):
		check(a[Mesh.ARRAY_TEX_UV][i].x==0 and a[Mesh.ARRAY_TEX_UV][i+1].x==1)
		check(a[Mesh.ARRAY_NORMAL][i].is_normalized())
	check(a[Mesh.ARRAY_TEX_UV][0].y==0 and is_equal_approx(a[Mesh.ARRAY_TEX_UV][5].y,1.0))
	var s:=Skeleton3D.new()
	s.add_bone("head")
	root.add_child(s)
	var attachment=hair.attach(s,"head",mesh0,hair.material(),Transform3D.IDENTITY)
	check(attachment!=null and attachment.bone_name=="head")
	check(attachment.get_child(0).mesh==mesh0)
	check(hair.attach(s,"missing",mesh0,null,Transform3D.IDENTITY)==null)
	await process_frame
	for i in 31:
		var angle := sin(i*0.2)*0.7
		s.set_bone_pose_rotation(0,Quaternion(Vector3.UP,angle))
		s.force_update_all_bone_transforms()
		await process_frame
		check(attachment.transform.basis.get_rotation_quaternion().angle_to(Quaternion(Vector3.UP,angle)) < 0.001)
	s.free()
	print("HAIR_CARD checks=",checks)
	quit()

