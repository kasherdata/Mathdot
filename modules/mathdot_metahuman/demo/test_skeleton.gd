extends SceneTree
const Join = preload("../import/skeleton_join.gd")
var count := 0
func check(x: bool, msg: String):
	if not x:
		push_error(msg)
		quit(1)
		assert(false,msg)
	count += 1

func rig(head: bool):
	var s := Skeleton3D.new()
	for n in ["root","pelvis","neck_01"]:
		var id := s.add_bone(n)
		s.set_bone_parent(id,id-1)
		s.set_bone_rest(id,Transform3D(Basis.IDENTITY,Vector3.UP*0.4))
	if head:
		s.add_bone("head")
		s.set_bone_parent(3,2)
		s.set_bone_rest(3,Transform3D(Basis.IDENTITY,Vector3.UP*0.2))
	else:
		var i := s.add_bone("upperarm_l")
		s.set_bone_parent(i,1)
		s.set_bone_rest(i,Transform3D(Basis.IDENTITY,Vector3.RIGHT*0.3))
	return s

func _initialize():
	var a = rig(false)
	var b = rig(true)
	b.set_bone_rest(2,Transform3D(Basis(Vector3.UP,0.25),Vector3.UP*0.4))
	var j = Join.new()
	var out = j.assemble([{"skeleton":a},{"skeleton":b}])
	check(not out.is_empty(),"merge")
	check(out.skeleton.get_bone_count()==5,"duplicate neck removed")
	out.skeleton.force_update_all_bone_transforms()
	for idx in out.skeleton.get_bone_count():
		check(out.skeleton.get_bone_global_pose(idx).is_equal_approx(out.globals[idx]),"output pose initialized to authored rest")
	check(out.maps[0][2]==out.maps[1][2],"shared neck map")
	check(out.bone_map.get_skeleton_bone_name("Head") == &"head","humanoid map")
	var skin = Skin.new()
	skin.add_bind(2,b.get_bone_global_rest(2).affine_inverse())
	skin.add_bind(3,b.get_bone_global_rest(3).affine_inverse())
	var reb = j.rebase_skin(b,skin,out.maps[1],out.globals)
	check(reb.get_bind_count()==2,"bind count")
	for i in skin.get_bind_count():
		var old = b.get_bone_global_rest(skin.get_bind_bone(i))*skin.get_bind_pose(i)
		var updated = out.globals[reb.get_bind_bone(i)]*reb.get_bind_pose(i)
		check(old.is_equal_approx(updated),"rest matrix product")
	var wrong := Transform3D(Basis.IDENTITY,Vector3.UP)
	check(j.assemble([{"skeleton":a},{"skeleton":b,"part_to_character":wrong}]).is_empty(),"misalignment refused")
	out.skeleton.free()
	a.free()
	b.free()
	print("SKELETON_JOIN checks=",count)
	quit()

