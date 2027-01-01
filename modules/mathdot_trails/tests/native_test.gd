extends SceneTree

var failures: int = 0
func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)

func _initialize() -> void:
	call_deferred("_run")

func blade(t: float) -> Array[Vector3]:
	var center := Vector3(cos(4.5*t), 0.15*sin(9.0*t), sin(4.5*t))
	var axis := Vector3(cos(4.5*t), 0.1, sin(4.5*t))
	return [center-axis*0.35, center+axis*0.35]

func trail(fps: int) -> Node3D:
	var node: Node3D = ClassDB.instantiate("MathdotWeaponTrail3D")
	root.add_child(node)
	node.set_process(false)
	node.set_sample_rate(240.0)
	node.set_lifetime(2.0)
	for i in range(fps+1):
		var t := float(i)/fps
		var p := blade(t)
		node.sample_blade(p[0],p[1],t)
	return node

func _run() -> void:
	check(ClassDB.class_exists("MathdotWeaponTrail3D"), "Native weapon class missing")
	check(ClassDB.class_exists("MathdotLightning3D"), "Native lightning class missing")
	if failures > 0:
		quit(1)
		return
	var a := trail(30)
	var b := trail(120)
	var ea: PackedVector3Array = a.get_sampled_edges()
	var eb: PackedVector3Array = b.get_sampled_edges()
	check(ea.size() == 482 and eb.size() == 482, "unexpected fixed-grid sample count")
	var max_error := 0.0
	for i in range(mini(ea.size(),eb.size())):
		max_error = maxf(max_error,ea[i].distance_to(eb[i]))
	check(max_error < 0.025, "30/120 shape drift exceeds 25mm")
	var av: PackedVector3Array = a.get_ribbon_vertices()
	check(not av.is_empty() and av.size()%3 == 0, "native ribbon invalid")
	for v in av:
		check(v.is_finite(),"nonfinite trail vertex")
	var before_mesh: ArrayMesh = a.get_child(0,true).mesh
	var p := blade(1.025)
	a.sample_blade(p[0],p[1],1.025)
	check(a.get_child(0,true).mesh == before_mesh,"mesh recreated despite capacity")
	# Ending a swing keeps what was drawn, and a new swing isn't joined to it.
	a.set_emitting(false)
	var kept: int = a.get_ribbon_vertices().size()
	check(kept > 0, "ending the swing erased it")
	a.set_emitting(true)
	for i in range(3):
		p = blade(1.1+i/30.0)
		a.sample_blade(p[0]+Vector3.UP*5.0,p[1]+Vector3.UP*5.0,1.1+i/30.0)
	var all: PackedVector3Array = a.get_ribbon_vertices()
	check(all.size() > kept, "new swing missing")
	for i in range(0,all.size(),3):
		check(absf(all[i].y-all[i+1].y) < 1.0 and absf(all[i].y-all[i+2].y) < 1.0, "two swings joined")
	a.clear()
	check(a.get_ribbon_vertices().is_empty(),"clear should erase trail")
	var bolt: Node3D = ClassDB.instantiate("MathdotLightning3D")
	root.add_child(bolt)
	bolt.set_process(false)
	var targets := PackedVector3Array([Vector3(0,0,0),Vector3(1,1,0),Vector3(3,2,1),Vector3(4,0,2),Vector3(5,1,0)])
	bolt.set_points(targets)
	bolt.set_seed(123)
	bolt.set_branch_count(2)
	bolt.set_light_count(3)
	bolt.rebuild(0)
	var paths: Array = bolt.get_bolt_paths()
	check(paths.size()==12,"four spans and eight branches")
	for i in range(4):
		check(paths[i*3][0].is_equal_approx(targets[i]),"start moved")
		check(paths[i*3][-1].is_equal_approx(targets[i+1]),"end moved")
	bolt.rebuild(0)
	check(paths==bolt.get_bolt_paths(),"seed not deterministic")
	bolt.rebuild(1)
	check(paths!=bolt.get_bolt_paths(),"flicker did not change geometry")
	var visible_lights := 0
	for child in bolt.get_children(true):
		if child is OmniLight3D and child.visible:
			visible_lights += 1
	check(visible_lights==3,"light count setting ignored")
	bolt.set_enabled(false)
	check(bolt.get_ribbon_vertices().is_empty(),"disable leaves geometry")
	for child in bolt.get_children(true):
		if child is OmniLight3D:
			check(not child.visible,"disable leaves light")
	print("native trail 30/120 max discrepancy m: ",max_error)
	print("native test failures: ",failures)
	quit(1 if failures else 0)
