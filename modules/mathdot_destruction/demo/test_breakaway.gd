extends SceneTree
var checks=0
var failures=0
var stage=0
var scene: Node3D
var control: MathdotBreakaway
var active: MathdotBreakaway
var crowded: Array[MathdotBreakaway]=[]
var original: Array[Transform3D]=[]
var time_release_usec=0
var max_active=0

func check(ok: bool, name_value: String) -> void:
	checks+=1
	if not ok:
		failures+=1
		if failures<25:
			printerr(name_value)

func _initialize() -> void:
	call_deferred("begin")

func begin() -> void:
	scene=Node3D.new()
	root.add_child(scene)
	BreakawayFixture.floor_for(scene,Vector3(120,0.25,120))
	var reference=OS.get_cmdline_user_args().has("--reference")
	control=BreakawayFixture.arch(scene,Vector3(-5,0,0),reference)
	active=BreakawayFixture.arch(scene,Vector3(5,0,0),reference)
	for i in 50:
		crowded.append(BreakawayFixture.arch(scene,Vector3(-50+(i%10)*10,0,-20+int(i/10)*9),reference,Vector3(0.8,0.75,1.1),float(i%2)*PI))
	for b in control.pieces:
		original.append(b.global_transform)
	check(active.error.is_empty() and control.error.is_empty(),"graph setup")
	check(active.pieces[0].get_child(1).mesh.get_surface_count()==2,"multisurface")
	check(active.pieces[0].get_child(1).mesh==active.pieces[1].get_child(1).mesh,"shared mesh")
	check(not active.release_event(-1),"invalid event")
	check(not active.is_physics_processing(),"idle disabled")
	for node in crowded:
		check(node.error.is_empty() and not node.is_physics_processing(),"crowd idle")
		check(node.pieces[0].get_child(0).shape.size.x>0.45,"scaled collision recipe")
	physics_frame.connect(tick)

func tick() -> void:
	stage+=1
	for i in control.pieces.size():
		check(control.pieces[i].global_transform.is_equal_approx(original[i]),"standing control moved")
	if stage==60:
		var start=Time.get_ticks_usec()
		check(active.release_event(0),"active release")
		for node in crowded:
			check(node.release_event(0),"crowd release")
		time_release_usec=Time.get_ticks_usec()-start
		check(active.release_event(0),"idempotent repeat")
		check(active.pending.size()==9,"authored dependency release count")
	if stage>60:
		max_active=maxi(max_active,active.active.size())
		check(active.active.size()<=active.dynamic_limit,"active cap")
		check(active.global_active<=64,"global cap")
		for body in active.pieces:
			check(body.global_position.is_finite(),"finite physics")
	if stage==3000:
		check(active.finished==9 and active.pending.is_empty() and not active.is_physics_processing(),"active finished")
		for i in [0,1,2,6,7,8,9,10,11]:
			check(active.pieces[i].freeze,"retained rubble")
			check(active.pieces[i].global_position.y<3.0,"released piece falls %d y=%f"%[i,active.pieces[i].global_position.y])
			check(active.pieces[i].global_position.y>-0.5,"piece floor bound")
		for node in crowded:
			check(node.finished==9 and node.pending.is_empty(),"crowd retained")
		print("checks=",checks," failures=",failures," crowd_event_usec=",time_release_usec," max_active=",max_active)
		quit(1 if failures else 0)
