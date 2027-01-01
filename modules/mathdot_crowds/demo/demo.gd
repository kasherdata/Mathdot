extends Node3D
const Rig=preload("res://crowd_rig.gd")
const Reference=preload("res://crowd_reference.gd")
var rig:RefCounted
var solver:Node
var multimesh:MultiMesh
@export_range(0,32) var near_limit:=8
var near_pool:Array[Skeleton3D]=[]
var near_ids:=PackedInt32Array()
var near_mat:ShaderMaterial
var near_fades:Dictionary={}
var contact_locks:Dictionary={}
var near_lock_samples:=0
var near_lock_miss:=0.0
var hero:Node3D
var camera:Camera3D
var active:=true
var args:=OS.get_cmdline_user_args()
var clock:=0.0
var accum:=0.0
var snap:=PackedFloat32Array()
var record:FileAccess
var record_stride:=5
var max_tick:=1200
var positive_z:=false
var counter:=0
var snapshot_age:=.05
var reference_mode:=false
var near_total_usec:=0
var near_peak_usec:=0
var previous_view_usec:=0
var renderer_usec:=0
var renderer_peak:=0
func _box(p:Vector3,size:Vector3,color:Color):
	var mi:=MeshInstance3D.new()
	var m:=BoxMesh.new();m.size=size
	mi.mesh=m
	var mat:=StandardMaterial3D.new();mat.albedo_color=color
	mi.material_override=mat
	add_child(mi);mi.position=p
func _ready():
	var is_reference:bool=args.has("--reference")
	reference_mode=is_reference
	if not is_reference and not ClassDB.class_exists("MathdotCrowd3D"):
		push_error("MathdotCrowd3D not available; --reference is stock-only oracle");get_tree().quit(2);return
	positive_z=false # The original test mesh is -Z; use the public native buffer positive_z argument for +Z-authored VAT assets.
	if args.has("--short"):max_tick=140
	if args.has("--record-all"):record_stride=1
	if is_reference:solver=Reference.new()
	else:solver=ClassDB.instantiate("MathdotCrowd3D")
	add_child(solver)
	solver.automatic=not is_reference and not args.has("--manual")
	rig=Rig.new();rig.bake()
	var points:=PackedVector3Array([Vector3(-10,0,-15),Vector3(10,0,10),Vector3(10,0,-15),Vector3(-10,0,10),Vector3(-9,0,-12),Vector3(0,0,15),Vector3(-11,0,0),Vector3(5,0,11)])
	var kinds:=PackedInt32Array([1,2,3,0,4,1,0,4])
	var weights:=PackedFloat32Array([3,3,2,2,4,3,2,3])
	if not solver.configure(300,16.0,2026,points,kinds,weights):
		push_error("Crowd setup refused");get_tree().quit(3);return
	var mat:=ShaderMaterial.new();mat.shader=preload("res://vat.gdshader")
	mat.set_shader_parameter("position_atlas",rig.pos_texture)
	mat.set_shader_parameter("normal_atlas",rig.norm_texture)
	mat.set_shader_parameter("fixture_variants",true)
	multimesh=MultiMesh.new()
	multimesh.transform_format=MultiMesh.TRANSFORM_3D
	multimesh.use_colors=true;multimesh.use_custom_data=true
	multimesh.mesh=rig.static_mesh
	multimesh.instance_count=300
	multimesh.custom_aabb=AABB(Vector3(-17,-1,-17),Vector3(34,4,34))
	var mi:=MultiMeshInstance3D.new();mi.multimesh=multimesh;mi.material_override=mat
	add_child(mi)
	near_mat=ShaderMaterial.new();near_mat.shader=preload("res://near.gdshader")
	for i in near_limit:
		var s:Skeleton3D=rig.setup_near(self)
		s.get_child(0).material_override=near_mat
		s.visible=false
		near_pool.append(s)
	_box(Vector3(0,-.11,0),Vector3(37,.2,37),Color(.45,.41,.34))
	# Original market structures outside simulation boundary (not a navigation mesh).
	for x in range(-14,15,7):
		_box(Vector3(x,1.2,18),Vector3(5,2.4,2),Color(.30,.22,.14))
		_box(Vector3(x,2.6,18),Vector3(5.5,.35,2.4),Color(.39,.18,.13))
	_box(Vector3(17.8,1.1,0),Vector3(2.5,2.5,8),Color(.27,.25,.20))
	_box(Vector3(-10,1.0,-17.6),Vector3(5,2,2),Color(.30,.22,.14))
	_box(Vector3(-10,2.2,-17.6),Vector3(5.5,.30,2.5),Color(.38,.19,.11))
	_box(Vector3(10,.42,-15.25),Vector3(1.6,.12,.4),Color(.34,.24,.12))
	for x in [9.3,10.7]:_box(Vector3(x,.19,-15.25),Vector3(.12,.38,.16),Color(.24,.19,.11))
	var directional:=DirectionalLight3D.new()
	directional.rotation_degrees=Vector3(-58,-34,0)
	directional.light_energy=1.2
	directional.shadow_enabled=true
	add_child(directional)
	var env:=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color(.25,.33,.42);env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color(.7,.8,1);env.environment.ambient_light_energy=.7
	add_child(env)
	hero=Node3D.new();add_child(hero)
	var cap:=MeshInstance3D.new();var capsule:=CapsuleMesh.new();capsule.height=1.5;capsule.radius=.32;cap.mesh=capsule;cap.position.y=.75;var cap_mat:=StandardMaterial3D.new();cap_mat.albedo_color=Color(.08,.45,.65);cap.material_override=cap_mat
	hero.add_child(cap)
	camera=Camera3D.new();camera.fov=40;add_child(camera);camera.current=true
	hero.position=Vector3(-12,0,0);camera.position=hero.position+Vector3(8,9,7);camera.look_at(hero.position+Vector3.UP*.8)
	for a in args:
		if a.begins_with("--record="):
			record=FileAccess.open(a.trim_prefix("--record="),FileAccess.WRITE)
			var frames:Array=[]
			for row in rig.pos_frames:
				var flat:Array=[]
				for v in row:flat.append_array([v.x,v.y,v.z])
				frames.append(flat)
			var cols:Array=[]
			for c in rig.colors:cols.append_array([c.r,c.g,c.b])
			record.store_line(JSON.stringify({"atlas":frames,"indices":Array(rig.inds),"colors":cols,"nv":rig.verts.size(),"frames":rig.FRAMES,"bone":Array(rig.bone),"base":_flatten(rig.verts)}))
	solver.snapshot_changed.connect(_on_snapshot)
	_present()
func _physics_process(delta:float):
	if not active:return
	clock+=delta
	var h:=Vector3(-12+.38*clock,0,1.5*sin(clock*.19))
	var v:=Vector3(.38,0,.285*cos(clock*.19))
	hero.position=h
	camera.position=h+ (Vector3(3,3,2.5) if args.has("--close") else Vector3(8,9,7))
	camera.look_at(h+Vector3.UP*.8)
	solver.set_hero(h,v,true)
	if clock>=15.0 and clock-delta<15.0:solver.alarm(Vector3.ZERO,12,7)
	if not solver.automatic:
		accum+=delta
		while accum+1e-8>=.05:
			solver.advance(1);accum-=.05
	if solver.get_ticks()>=max_tick and args.has("--once"):
		active=false
		print("CROWD_DEMO ticks=",solver.get_ticks()," people=",solver.get_count()," hero_overlap_samples=",solver.get_hero_overlap_samples()," renderer_cpu_snapshot_mean_ms=",float(renderer_usec)/maxi(counter,1)/1000.0," max_ms=",renderer_peak/1000.0," near_only_mean_ms=",float(near_total_usec)/maxi(counter,1)/1000.0," near_only_max_ms=",near_peak_usec/1000.0," near_lock_samples=",near_lock_samples," near_lock_max_error_m=",near_lock_miss)
		if record:record.close()
		for s in near_pool:
			s.get_child(0).mesh=null
		multimesh.mesh=null
		get_tree().quit()
func _on_snapshot():
	snapshot_age=0.0
	if reference_mode or not solver.automatic:_present()
func _process(delta:float):
	if not reference_mode and active and solver!=null and solver.automatic:
		snapshot_age=minf(.05,snapshot_age+delta)
		_present(snapshot_age/.05)
func _present(alpha:float=1.0):
	var start:=Time.get_ticks_usec()
	snap=solver.get_snapshot() if reference_mode else solver.get_snapshot(alpha)
	if snap.size()!=3600:return
	counter+=1
	# Limit actual Skeleton3D instances to closest configured pool; far batch remains fully visible for all others.
	var cpos:=camera.position if camera else Vector3(8,9,7)
	if counter%5==1 or near_ids.is_empty():
		var retained:=PackedInt32Array()
		for id in near_ids:
			var k:=id*12
			if Vector3(snap[k],0,snap[k+1]).distance_squared_to(cpos)<18.0*18.0:retained.append(id)
			else:
				near_fades.erase(id);contact_locks.erase(id)
		near_ids=retained
		var nearby:Array=[]
		for i in 300:
			var k:=i*12
			var d:=Vector3(snap[k],0,snap[k+1]).distance_squared_to(cpos)
			if d<18.0*18.0 and not i in near_ids:nearby.append(Vector2(d,i))
		nearby.sort_custom(func(a,b):return a.x<b.x)
		for i in mini(near_limit-near_ids.size(),nearby.size()):
			var id:=int(nearby[i].y)
			near_ids.append(id);near_fades[id]=0.0
	var buf:PackedFloat32Array
	if solver.has_method("get_render_buffer"):
		buf=solver.get_render_buffer(cpos,0.,.05,positive_z,alpha)
	else:
		buf=PackedFloat32Array();buf.resize(6000)
		for i in 300:
			var k:=12*i
			var b:=20*i
			var yaw:=snap[k+2]+(PI if positive_z else 0.)
			var s:=snap[k+4]
			var co:=cos(yaw)*s;var si:=sin(yaw)*s
			var data:PackedFloat32Array=PackedFloat32Array([co,0,si,snap[k],0,s,0,0,-si,0,co,snap[k+1],.55+.42*snap[k+6],.65+.25*snap[k+5],.96-.36*snap[k+6],1,snap[k+3],snap[k+7]+snap[k+5]*.999,clampf(snap[k+8]/.7,0,1),1])
			for j in 20:buf[b+j]=data[j]
	var near_start:=Time.get_ticks_usec()
	var shader_time:=clock
	var near_capture:Array=[]
	for j in near_pool.size():
		var s:Skeleton3D=near_pool[j]
		if j>=near_ids.size():s.visible=false;continue
		var id:=near_ids[j];var k:=id*12;var b:=id*20
		var at:=Vector3(snap[k],0,snap[k+1])
		var dist:=at.distance_to(cpos)
		var target_fraction:=1.0-clampf((dist-14.0)/4.0,0,1)
		var fraction:=move_toward(float(near_fades.get(id,0.0)),target_fraction,.2)
		near_fades[id]=fraction
		var cut:=1.0-fraction
		s.visible=cut<.999
		buf[b+19]=cut
		var yaw:=snap[k+2] # procedural rig faces -Z; +Z mesh adapter must rotate both representations together.
		s.transform=Transform3D(Basis(Vector3.UP,yaw).scaled(Vector3.ONE*snap[k+4]),at)
		var speed:=clampf(snap[k+8]/.7,0,1)
		var action:=int(snap[k+7])
		var phase:=snap[k+3]
		if action in [1,2,3,7] and speed<.01:phase=fposmod(phase+shader_time*.25,1.0)
		var natural:Array[Transform3D]=rig.poses(phase,action,speed,[],snap[k+5])
		var overrides:Array=[null,null]
		var locks:Array=contact_locks.get(id,[null,null])
		for side in 2:
			var planted:bool=action in [0,4,5,6] and fposmod(phase+side*.5,1.0)<.5
			if planted:
				if locks[side]==null:locks[side]=s.transform*natural[11+side].origin
				overrides[side]=s.transform.affine_inverse()*locks[side]
			else:locks[side]=null
		contact_locks[id]=locks
		var pose:Array[Transform3D]=rig.poses(phase,action,speed,overrides,snap[k+5])
		for side in 2:
			if locks[side]!=null:
				near_lock_samples+=1
				near_lock_miss=maxf(near_lock_miss,(s.transform*pose[11+side].origin).distance_to(locks[side]))
		for bone_id in pose.size():
			s.set_bone_pose_position(bone_id,pose[bone_id].origin)
			s.set_bone_pose_rotation(bone_id,pose[bone_id].basis.get_rotation_quaternion())
			s.set_bone_pose_scale(bone_id,pose[bone_id].basis.get_scale())
		var child:MeshInstance3D=s.get_child(0)
		child.set_instance_shader_parameter("person_tint",Vector4(buf[b+12],buf[b+13],buf[b+14],1))
		child.set_instance_shader_parameter("near_fraction",1.0-cut)
		if record and s.visible:
			var item:Array=[id,fraction]
			for bpose in pose:
				var tr:=s.transform*bpose
				item.append_array([tr.basis.x.x,tr.basis.x.y,tr.basis.x.z,tr.basis.y.x,tr.basis.y.y,tr.basis.y.z,tr.basis.z.x,tr.basis.z.y,tr.basis.z.z,tr.origin.x,tr.origin.y,tr.origin.z])
			near_capture.append(item)
	var near_cost:=Time.get_ticks_usec()-near_start
	near_total_usec+=near_cost;near_peak_usec=maxi(near_peak_usec,near_cost)
	multimesh.buffer=buf
	var elapsed:=Time.get_ticks_usec()-start
	renderer_usec+=elapsed;renderer_peak=maxi(renderer_peak,elapsed)
	if record and solver.get_ticks()%record_stride==0:
		record.store_line(JSON.stringify({"tick":solver.get_ticks(),"snapshot":Array(snap),"time":clock,"hero":[hero.position.x,hero.position.z],"camera":[cpos.x,cpos.y,cpos.z],"near":near_capture,"buffer":Array(buf)}))

func _flatten(vv:PackedVector3Array)->Array:
	var f:Array=[]
	for v in vv:f.append_array([v.x,v.y,v.z])
	return f
