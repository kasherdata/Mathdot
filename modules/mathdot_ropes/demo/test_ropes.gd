extends SceneTree
const Receiver=preload("res://rope_receiver.gd")
const Reference=preload("res://rope_reference.gd")
var failures:=0
var checks:=0
var ref_mode:=false
func _initialize()->void:
	ref_mode="--reference" in OS.get_cmdline_user_args()
	run.call_deferred()
func check(v:bool,msg:String)->void:
	checks+=1
	if not v:
		failures+=1
		push_error(msg)
func make_solver()->Node3D:
	var s:Node3D=Reference.new() if ref_mode else ClassDB.instantiate("MathdotRope3D")
	root.add_child(s)
	s.set_automatic(false)
	return s
func run()->void:
	if not ref_mode and not ClassDB.class_exists("MathdotRope3D"):
		push_error("Native class missing; use --reference only for stock checks.")
		quit(2)
		return
	var worst:=0.0
	var agreement:=0.0
	for both in [false,true]:
		for count in [8,16,32]:
			var a:=make_solver()
			var b:=make_solver()
			var c:=make_solver()
			for s in [a,b,c]:
				check(s.configure(Vector3(0,3,0),Vector3(2,3,0),both,3,count),"configure")
				check(s.apply_impulse(Vector3(1,2,0),Vector3(0,0,2)),"impulse")
			for i in 60:
				a.advance(1./30)
				for j in 4:
					b.advance(1./120)
				var points:PackedVector3Array=a.get_points()
				var points_b:PackedVector3Array=b.get_points()
				for k in points.size():
					agreement=maxf(agreement,points[k].distance_to(points_b[k]))
				worst=maxf(worst,absf(a.get_current_length()/3-1))
				check(absf(a.get_current_length()/3-1)<.01,"30Hz length")
			for i in 40:
				c.advance(.05)
				check(absf(c.get_current_length()/3-1)<.01,"20Hz length")
			check(c.set_anchor_positions(Vector3(100,4,0),Vector3(102,4,0)),"teleport")
			check(c.get_points()[0].distance_to(Vector3(100,4,0))<.0001,"teleport starts pinned")
			for i in 40:
				c.advance(.05)
				check(absf(c.get_current_length()/3-1)<.01,"teleport length")
			var arrays:Dictionary=c.tube_arrays(10,.02,2.)
			check(not arrays.is_empty(),"tube arrays")
			var verts:PackedVector3Array=arrays.arrays[Mesh.ARRAY_VERTEX]
			var normal:PackedVector3Array=arrays.arrays[Mesh.ARRAY_NORMAL]
			var index:PackedInt32Array=arrays.arrays[Mesh.ARRAY_INDEX]
			check(verts.size()==(count+1)*11 and normal.size()==verts.size() and index.size()==count*60,"mesh topology")
			check(normal[0].length()>.99 and normal[0].is_finite(),"valid normal")
			for s in [a,b,c]:
				s.free()
	check(agreement<.001,"frame-rate agreement")
	var impossible:=make_solver()
	check(impossible.configure(Vector3.ZERO,Vector3(4,0,0),true,3,8),"infeasible setup")
	check(impossible.is_overstretched(),"explicit infeasible flag")
	for j in 180:
		if impossible.is_sleeping(): break
		impossible.advance(1./60)
	check(impossible.is_sleeping(),"infeasible rope sleeps rather than ticking forever")
	check(impossible.set_anchor_positions(Vector3.ZERO,Vector3(2,0,0)),"infeasible reset")
	check(not impossible.is_overstretched(),"feasible again")
	impossible.free()
	var sleepers:Array[Node3D]=[]
	for i in 200:
		var s:=make_solver()
		check(s.configure(Vector3(i,3,0),Vector3.ZERO,false,3,8),"sleep configure")
		# Simulate equilibrium once for every rope, then enable automatic physics.
		for j in 240:
			if s.is_sleeping(): break
			s.advance(1./60)
		check(s.is_sleeping(),"settled")
		s.set_automatic(true)
		check(not s.is_physics_processing(),"sleep disables processing")
		sleepers.append(s)
	var count_before:=0
	for s in sleepers: count_before+=s.get_ticks()
	for frame in 10: await physics_frame
	var count_after:=0
	for s in sleepers: count_after+=s.get_ticks()
	check(count_before==count_after,"200 sleep zero executed solver ticks")
	for s in sleepers: s.free()
	# Native-only worker stress: 50 ropes queue jobs and have moving endpoints.
	if not ref_mode:
		var active:Array[Node3D]=[]
		for i in 50:
			var rope:Node3D=ClassDB.instantiate("MathdotRope3D")
			root.add_child(rope)
			check(rope.configure(Vector3(i,3,0),Vector3(i+2.8,3,0),true,3,32),"worker configure")
			check(rope.apply_impulse(Vector3(i+1,2,0),Vector3(0,0,2)),"worker impulse")
			active.append(rope)
		for frame in 120:
			for i in active.size():
				check(active[i].set_anchor_positions(Vector3(i,3,0),Vector3(i+2.8,3+.05*sin(frame*.1),0)),"worker command")
			await physics_frame
		for rope in active:
			check(rope.get_ticks()>0,"worker executed")
			check(absf(rope.get_current_length()/3-1)<.01,"worker length")
			rope.queue_free()
		await process_frame
	# Actual integration of shared material, scaled anchors, moving payload and light.
	var stage:=Node3D.new()
	root.add_child(stage)
	var anchor:=Node3D.new()
	stage.add_child(anchor)
	anchor.scale=Vector3(2,1,1)
	anchor.position=Vector3(0,3,0)
	var payload:=Node3D.new()
	stage.add_child(payload)
	var lamp:=OmniLight3D.new()
	payload.add_child(lamp)
	var recv:=Receiver.new()
	stage.add_child(recv)
	recv.anchor_start=recv.get_path_to(anchor)
	recv.payload=recv.get_path_to(payload)
	recv.contact_mask=2
	recv.automatic=false
	recv.radius=.04
	recv.rope_length=2
	recv.chain=true
	var mat:=StandardMaterial3D.new()
	recv.material=mat
	check(recv.start(ref_mode),"receiver starts")
	check(recv._high.material_override==mat and recv._low.material_override==mat,"shared material")
	check(payload.global_position.distance_to(recv.solver.get_points()[-1])<.001,"payload follows solver")
	for j in 240:
		if recv.solver.is_sleeping(): break
		recv.solver.advance(1./60)
	check(recv.solver.is_sleeping(),"receiver sleeping")
	var actor:=CharacterBody3D.new()
	stage.add_child(actor)
	actor.collision_mask=0
	actor.collision_layer=2
	var shape:=CollisionShape3D.new()
	shape.shape=SphereShape3D.new()
	shape.shape.radius=.3
	actor.add_child(shape)
	actor.position=Vector3(5,1.6,0)
	actor.velocity=Vector3(2,0,0)
	for j in 4: await physics_frame
	actor.position=Vector3(0,1.6,0)
	for j in 8: await physics_frame
	check(not recv.solver.is_sleeping(),"automatic contact wakes rope")
	for j in 30: recv.solver.advance(1./60)
	check(payload.global_position.distance_to(recv.solver.get_points()[-1])<.001,"moving payload follows")
	check(lamp.global_position.distance_to(payload.global_position)<.001,"light follows payload")
	anchor.position=Vector3(100,4,0)
	for j in 4: await process_frame
	check(recv.solver.get_points()[0].distance_to(anchor.global_position)<.001,"watcher teleport")
	check(recv.solver.get_current_length()<2.02,"teleport length")
	var plain:=Receiver.new()
	stage.add_child(plain)
	plain.both_ends=true
	plain.rope_length=2.5
	plain.automatic=false
	check(plain.start(ref_mode),"ordinary two-pin tube (no payload)")
	check(plain._high.mesh.get_surface_count()==1,"actual tube mesh")
	var crowd:Array[Node3D]=[]
	for i in 50:
		var unit:=Receiver.new()
		stage.add_child(unit)
		unit.position=Vector3(i*.5,5,-4)
		unit.rope_length=1.0
		unit.segments=8
		unit.chain=i%2==0
		unit.automatic=false
		unit.material=mat
		check(unit.start(ref_mode),"crowd receiver start")
		check(unit.bump(unit.solver.get_points()[-1],Vector3(0,0,1)),"crowd bump")
		unit.solver.advance(1./60)
		unit.solver.advance(1./60)
		crowd.append(unit)
	for j in 60: await process_frame
	for unit in crowd:
		check(not unit._pending and unit._draws>=2,"crowd render queue drained")
	stage.queue_free()
	for j in 4: await process_frame
	print("Godot reference=",ref_mode," checks=",checks," failures=",failures," max relative length=",worst," agreement=",agreement," sleeping ticks unchanged=",count_before==count_after)
	quit(1 if failures else 0)
