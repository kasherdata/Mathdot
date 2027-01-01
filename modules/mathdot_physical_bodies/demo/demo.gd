extends Node3D
const Setup=preload("res://addons/mathdot_physical_bodies/physical_setup.gd")
const Transition=preload("res://addons/mathdot_physical_bodies/physical_transition.gd")
const Guard=preload("res://addons/mathdot_physical_bodies/length_guard.gd")
var actors:Array=[]
var frames:Array=[]
var stage_meshes:Array=[]
var captured:Dictionary={}
var time:=0.0
var started:=false
var export_mode:=false
var test_mode:=false
var count:=20
var violations:=0
var max_joint_gap:=0.0
var guard_max_error:=0.0
var guard_samples:=0
var recover_started:=false
var recovery_done:=false
var max_relative_angle:=0.0
var samples_at_three:=false
var max_speed_at_three:=0.0
var stopped_at_three:=0
var max_blend_step:=0.0
var last_influence:=0.0
var check_count:=0
var physics_sum_ms:=0.0
var physics_samples:=0
var physics_peak_ms:=0.0
var recovery_signal_count:=0
var stagger_signal_count:=0
func check(ok:bool,message:String)->void:
	check_count+=1
	if not ok:
		violations+=1
		if violations<12:printerr("FAIL ",message)
func add_box(position_value:Vector3,size:Vector3)->void:
	var body:=StaticBody3D.new()
	body.position=position_value
	var shape:=CollisionShape3D.new()
	var box:=BoxShape3D.new();box.size=size;shape.shape=box
	body.add_child(shape)
	var instance:=MeshInstance3D.new()
	var mesh:=BoxMesh.new();mesh.size=size
	var mat:=StandardMaterial3D.new();mat.albedo_color=Color(.42,.37,.33);mesh.material=mat
	instance.mesh=mesh;body.add_child(instance)
	add_child(body)
	stage_meshes.append(instance)
func add_bone(s:Skeleton3D,name_id:String,parent:int,offset:Vector3)->int:
	var i:=s.get_bone_count()
	s.add_bone(name_id)
	s.set_bone_parent(i,parent)
	s.set_bone_rest(i,Transform3D(Basis.IDENTITY,offset))
	s.set_bone_pose_position(i,offset)
	return i
func mannequin(at:Vector3,idx:int)->Dictionary:
	var s:=Skeleton3D.new()
	s.name="Toy_%d"%idx
	s.position=at
	s.rotation.x=.25
	add_child(s)
	var base:=add_bone(s,"Pelvis",-1,Vector3.ZERO)
	var chest:=add_bone(s,"Chest",base,Vector3(0,.28,0))
	var head:=add_bone(s,"Head",chest,Vector3(0,.29,0))
	for side in [-1,1]:
		var prefix:="L" if side<0 else "R"
		var arm:=add_bone(s,prefix+"Arm",chest,Vector3(.23*side,.14,0))
		add_bone(s,prefix+"Forearm",arm,Vector3(.28*side,-.05,0))
		var thigh:=add_bone(s,prefix+"Thigh",base,Vector3(.13*side,-.18,0))
		add_bone(s,prefix+"Shin",thigh,Vector3(0,-.32,0))
	var names:Array[StringName]=[]
	for j in s.get_bone_count():names.append(s.get_bone_name(j))
	check(Setup.canonical_names(s).size()==11,"known names")
	var simulator:=Setup.setup(s,names)
	check(simulator!=null,"setup native bones")
	check(Setup.setup(s,names)==null,"existing simulator untouched")
	var tr:=Transition.new()
	tr.simulator=simulator
	s.add_child(tr)
	tr.animation_recovery_requested.connect(func(_from_back):recovery_signal_count+=1)
	tr.catch_step_requested.connect(func(_direction,_steps):stagger_signal_count+=1)
	var guard:=Guard.new();guard.simulator=simulator;s.add_child(guard)
	var bones:Array=[]
	var visual_meshes:Array=[]
	if simulator:
		for bone in simulator.get_children():
			var c:CapsuleShape3D=bone.get_node("BodyShape").shape
			var name_id:StringName=s.get_bone_name(bone.get_bone_id())
			var attachment:=BoneAttachment3D.new()
			attachment.bone_name=name_id
			s.add_child(attachment)
			var m:=MeshInstance3D.new()
			if name_id in [&"Pelvis",&"Chest",&"Head"]:
				var shell:=SphereMesh.new()
				shell.radius=1;shell.height=2;shell.radial_segments=20;shell.rings=12
				if name_id==&"Pelvis":
					m.position=Vector3(0,-.045,0);m.scale=Vector3(.23,.18,.13)
				elif name_id==&"Chest":
					m.position=Vector3(0,.05,0);m.scale=Vector3(.27,.23,.13)
				else:
					m.position=Vector3(0,.09,0);m.scale=Vector3(.12,.135,.12)
				m.mesh=shell
			else:
				var shell:=CapsuleMesh.new()
				shell.radius=c.radius*1.18
				shell.height=maxf(2*shell.radius,c.height+c.radius*2.4)
				shell.radial_segments=16;shell.rings=8
				m.mesh=shell
				m.transform=bone.body_offset
			var mat:=StandardMaterial3D.new();mat.albedo_color=Color(.38+.04*(idx%3),.59,.69)
			m.mesh.material=mat
			attachment.add_child(m)
			visual_meshes.append(m)
			bones.append(bone)
	return {"skeleton":s,"sim":simulator,"transition":tr,"bones":bones,"visual":visual_meshes,"origin":at,"guard":guard,"initial":bones[0].global_position if not bones.is_empty() else Vector3.ZERO}

func _ready()->void:
	export_mode="--export" in OS.get_cmdline_user_args()
	test_mode="--test" in OS.get_cmdline_user_args()
	for j in 7:
		add_box(Vector3(0,-.12+float(j)*.13,-float(j)*.5),Vector3(28,.24+float(j)*.26,.5))
	add_box(Vector3(0,-.14,1.7),Vector3(28,.28,3.0))
	for i in count:
		actors.append(mannequin(Vector3(-12.35+1.30*i,2.05,-2.6+.05*(i%3)),i))
	var cam:=Camera3D.new();add_child(cam);cam.position=Vector3(8,8,11);cam.look_at(Vector3(0,.5,-1.2));cam.current=true;cam.fov=45
	var env:=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color(.10,.13,.18);env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color(.65,.74,.89);env.environment.ambient_light_energy=.5;add_child(env)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-40,-25,0);sun.shadow_enabled=true;add_child(sun)
func _physics_process(delta:float)->void:
	time+=delta
	if not started:
		for a in actors:
			a.skeleton.set_bone_pose_rotation(1,Quaternion(Vector3.UP,.12*sin(time*7.0)))
	if started:
		var ms:=Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)*1000.0
		physics_sum_ms+=ms;physics_samples+=1;physics_peak_ms=maxf(physics_peak_ms,ms)
	if export_mode:
		for sample in [.16,.8,1.6,3.15]:
			if time>=sample and not captured.has(sample):
				captured[sample]=true
				capture(sample)
	if not started and time>.20:
		started=true
		for a in actors:
			if a.sim:
				a.transition.request_stagger(Vector3(0,0,1),2)
				a.transition.begin_cosmetic_fall()
				check(a.sim.influence==0,"no instant influence jump")
		# No gameplay root movement or impulse. The authored mannequin pose releases.
	if not started:return
	for a in actors:
		check(a.skeleton.position.distance_to(a.origin)<1e-6,"game root unchanged")
		if a.guard.samples>0:guard_max_error=maxf(guard_max_error,a.guard.last_error)
		if not recover_started:check(a.sim.is_simulating_physics(),"native physics active")
		for bone in a.bones:
			check(bone.global_position.is_finite(),"finite native body")
			var id:int=bone.get_bone_id()
			var parent:int=a.skeleton.get_bone_parent(id)
			if parent<0:continue
			var pb:PhysicalBone3D=a.bones[parent]
			var pt:Transform3D=pb.global_transform*pb.body_offset.affine_inverse()
			var ct:Transform3D=bone.global_transform*bone.body_offset.affine_inverse()
			var ppos:Vector3=pt*a.skeleton.get_bone_rest(id).origin
			max_joint_gap=maxf(max_joint_gap,ppos.distance_to(ct.origin))
			var relative:Quaternion=(pt.basis.inverse()*ct.basis).get_rotation_quaternion()
			max_relative_angle=maxf(max_relative_angle,rad_to_deg(relative.angle_to(Quaternion.IDENTITY)))
	if time>0.20 and time<.40:
		var influence:float=actors[0].sim.influence if actors[0].sim else 0
		max_blend_step=maxf(max_blend_step,absf(influence-last_influence))
		last_influence=influence
	if time>=3.20 and not samples_at_three:
		samples_at_three=true
		for a in actors:
			var biggest:=0.0
			for bone in a.bones:
				biggest=maxf(biggest,bone.linear_velocity.length())
			max_speed_at_three=maxf(max_speed_at_three,biggest)
			if biggest<.10:stopped_at_three+=1
	if time>=3.21 and not recover_started:
		recover_started=true
		for a in actors:check(a.bones[0].global_position.distance_to(a.initial)>.05,"physics body actually moved")
		recovery_done=actors[0].transition.recover_from_animation(true)
	if time>=5.0:
		check(recovery_done and not actors[0].sim.is_simulating_physics() and actors[0].sim.influence==0,"native recovery simulation stops")
		check(recovery_signal_count==1 and stagger_signal_count==20,"game callbacks emitted")
		for a in actors:guard_samples+=a.guard.samples
		check(guard_samples>0,"visual projection processed")
		print("NATIVE TEST checks=",check_count," violations=",violations," stopped_3s=",stopped_at_three,"/20 max_speed_3s=",max_speed_at_three," blend_step=",max_blend_step," max_joint_gap_m=",max_joint_gap," max_relative_angle_deg=",max_relative_angle," visual_projection_samples=",guard_samples," projected_local_error_m=",guard_max_error," avg_engine_physics_ms=",physics_sum_ms/maxi(1,physics_samples)," peak_engine_physics_ms=",physics_peak_ms)
		if export_mode:
			DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://visual_data"))
			var f:=FileAccess.open("res://visual_data/frames.json",FileAccess.WRITE)
			f.store_string(JSON.stringify({"frames":frames,"stage":stage_meshes.map(func(m):return export_mesh(m))}))
			f.close()
			print("PHYSICAL VISUAL frames=",frames.size())
		if test_mode or export_mode:get_tree().quit(1 if violations else 0)
		else:set_physics_process(false)
func capture(sample:float)->void:
	var shapes:Array=[]
	for a in actors:
		for m in a.visual:
			shapes.append(export_mesh(m))
	frames.append({"t":sample,"shapes":shapes})
func export_mesh(m:MeshInstance3D)->Dictionary:
	var a:=m.mesh.surface_get_arrays(0)
	var verts:Array=[]
	for p in a[Mesh.ARRAY_VERTEX]:
		var q:Vector3=m.global_transform*p
		verts.append([q.x,q.y,q.z])
	var idx=a[Mesh.ARRAY_INDEX]
	if idx==null or idx.is_empty():idx=range(verts.size())
	var color:Color=m.mesh.surface_get_material(0).albedo_color
	return {"verts":verts,"indices":Array(idx),"color":[color.r,color.g,color.b]}
