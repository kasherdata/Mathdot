extends SceneTree
const Player = preload("../face/face_player.gd")
var checks := 0
func check(v: bool):
	if not v:
		push_error("Face fixture failed")
		quit(1)
		assert(v)
	checks += 1
func _initialize():
	var s := Skeleton3D.new()
	s.add_bone("jaw")
	var m := MeshInstance3D.new()
	var mesh := ArrayMesh.new()
	mesh.add_blend_shape("jawOpen")
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO,Vector3.RIGHT,Vector3.UP])
	var shape := a.duplicate(true)
	shape[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.DOWN*0.1,Vector3.RIGHT,Vector3.UP])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[shape])
	m.mesh = mesh
	var p = Player.new()
	p.skeleton = s
	p.face_mesh = m
	p.shape_name_map = {"jaw_open":"jawOpen"}
	check(p.apply_sample({"bones":{"jaw":Transform3D(Basis(Vector3.RIGHT,0.3),Vector3.DOWN*0.01)},"shapes":{"jaw_open":0.7}}))
	check(is_equal_approx(m.get_blend_shape_value(0),0.7))
	check(s.get_bone_pose_position(0).is_equal_approx(Vector3.DOWN*0.01))
	check(not p.apply_sample({"shapes":{"missing":1.0}}))
	check(is_equal_approx(m.get_blend_shape_value(0),0.7))
	p.free()
	m.free()
	s.free()
	print("FACE_PLAYER checks=",checks)
	quit()

