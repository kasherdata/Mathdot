extends SceneTree
const Ref=preload("reference.gd")
var checks:=0;var failures:=0
var reference:=false
var peak_update:=0.0
var timings:Array[float]=[]
func _initialize():call_deferred("run")
func check(v:bool,msg:String):
	checks+=1
	if not v:failures+=1;push_error(msg)
func create_director()->Node3D:
	return ClassDB.instantiate("MathdotConversationDirector3D") if ClassDB.class_exists("MathdotConversationDirector3D") else Ref.new() if reference else null
func advance(d:Node3D,n:int)->float:
	var elapsed_usec:=0
	for i in n:
		var t:=Time.get_ticks_usec();check(d.advance_seconds(1.0/60),"advance accepted");var spent:=Time.get_ticks_usec()-t;elapsed_usec+=spent;peak_update=maxf(peak_update,spent/1000.0);timings.append(spent/1000.0)
	return float(elapsed_usec)/n/1000.0
func make_heads(holder:Node3D,n:int,plus:bool)->Array[Node3D]:
	var points:Array[Vector3]=[Vector3(-.9,1.6,0),Vector3(.9,1.7,0),Vector3(-1.2,1.5,-1.0),Vector3(.0,1.6,-1.4),Vector3(1.2,1.7,-1.0)]
	var result:Array[Node3D]=[]
	var mesh:=ArrayMesh.new()
	var src:=BoxMesh.new();var arr:=src.surface_get_arrays(0)
	var lod:=PackedInt32Array([0,1,2,0,2,3]);var lods={1.0:lod}
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],lods)
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],lods)
	var material:=StandardMaterial3D.new();material.albedo_color=Color(.3,.4,.5)
	for i in n:
		var h:=Node3D.new();holder.add_child(h);h.global_position=points[i]
		var t:=Vector3(0,points[i].y,-.4) if i<2 else Vector3(0,points[i].y,.5)
		h.look_at(t,Vector3.UP,plus)
		var m:=MeshInstance3D.new();h.add_child(m);m.mesh=mesh;m.material_override=material;m.scale=Vector3(.1,.15,.1)
		result.append(h)
	return result
func run():
	reference="--reference" in OS.get_cmdline_user_args()
	var times=[]
	for n in range(2,6):
		for plus in [false,true]:
			var holder:=Node3D.new();root.add_child(holder);holder.scale=Vector3(1.4,.8,1.2)
			var markers:=make_heads(holder,n,plus)
			var prior:=Camera3D.new();holder.add_child(prior);prior.global_position=Vector3(0,5,12);prior.look_at(Vector3(0,1,0));prior.make_current()
			var d:=create_director()
			if d==null:quit(1);return
			holder.add_child(d);d.manual=true;d.positive_z=plus;var paths:Array[NodePath]=[]
			for h in markers:paths.append(d.get_path_to(h))
			d.head_paths=paths
			check(not d.is_active() and not d.is_physics_processing(),"idle")
			check(d.begin(),"begin "+str(n))
			await physics_frame
			times.append(advance(d,50))
			check(d.get_shot_style()>=0,"actual selected "+str(n))
			check(d.get_visible_fraction()>=.99 and d.get_line_side()>.25,"visible & same axis")
			for i in n:
				for stress in [.0,.5,.95]:
					check(d.set_speaker(i,stress),"speaker")
					times.append(advance(d,12))
					check(d.get_shot_style()>=0,"shot exists")
					check(d.get_visible_fraction()>=.99 and d.get_line_side()>.25,"speaker face & no crossing "+str(n)+":"+str(i))
			var mesh:MeshInstance3D=markers[0].get_child(0)
			check(mesh.mesh.get_surface_count()==2 and mesh.mesh==markers[1].get_child(0).mesh,"LOD shared multi-surface untouched")
			var transform:=Transform3D(Basis(),Vector3(0,2,3)).looking_at(markers[0].global_position)
			check(d.set_fixed_shot(transform,47),"fixed")
			check(d.set_speaker(1,.95),"override speaker")
			advance(d,16)
			check(d.get_shot_style()==4 and d.get_camera().global_transform.is_equal_approx(transform) and is_equal_approx(d.get_camera().fov,47),"fixed unchanged")
			d.clear_fixed_shot();advance(d,16)
			check(d.get_shot_style()!=4 and d.get_line_side()>.25,"restore automatic")
			var lights:=0
			for c in d.get_children(true):
				if c is OmniLight3D and c.visible:
					lights+=1;check(c.light_energy>0 and c.light_color.is_equal_approx(d.light_tint),"actual matching light")
			check(lights==n,"active lights")
			# Actual physics occlusion: encompass speaking head marker, all rays blocked.
			var blocker:=StaticBody3D.new();holder.add_child(blocker);blocker.collision_layer=1;blocker.collision_mask=0
			var obj:=CollisionShape3D.new();var cube:=BoxShape3D.new();cube.size=Vector3(1.2,1.2,1.2)
			obj.shape=cube;blocker.add_child(obj);blocker.global_position=markers[1].global_position
			await physics_frame;await physics_frame
			d.set_speaker(1,.95);advance(d,20)
			check(d.get_shot_style()==-1 and root.get_camera_3d()==prior,"blocked candidates restore prior camera")
			blocker.queue_free();await process_frame;await physics_frame;await physics_frame
			advance(d,25);check(d.get_shot_style()>=0 and d.get_visible_fraction()>.99,"recover when occlusion clears")
			d.end();advance(d,39)
			check(not d.is_active() and not d.is_physics_processing() and root.get_camera_3d()==prior,"end restore")
			for c in d.get_children(true):
				if c is OmniLight3D:check(not c.visible and is_zero_approx(c.light_energy),"fade off")
			holder.queue_free();await process_frame
	var mean:=0.0;var high:=0.0
	for t in times:mean+=t;high=maxf(high,t)
	timings.sort()
	print("CINEMATIC_TEST individual peak=",peak_update," p95=",timings[floori(.95*(timings.size()-1))]," checks=",checks," failures=",failures," reference shot update mean ms=",mean/times.size()," max batch mean=",high)
	quit(1 if failures else 0)
