extends Node3D
## Explicit stock-engine mirror for native API acceptance, not used when native is available.
var head_paths:Array[NodePath]=[]
var source_direction:=Vector3(1,1,1).normalized()
var light_tint:=Color(1,.83,.65)
var fill_energy:=.6
var fade_seconds:=.65
var collision_mask:=1
var positive_z:=false
var manual:=false
var depth_of_field:=true
var heads:Array[Node3D]=[]
var lamps:Array[OmniLight3D]=[]
var camera:Camera3D
var old_camera:Camera3D
var attributes:CameraAttributesPractical
var axis:Vector3;var side:Vector3;var midpoint:Vector3
var speaker:=0;var tension:=0.0;var fade_level:=0.0;var shot_clock:=0.0
var active:=false;var closing:=false;var override_on:=false;var selection:=false
var index:=0;var chosen:Dictionary={};var best:Dictionary={};var last_visibility:=0.0
func _ready():set_physics_process(false)
func begin()->bool:
	if active or head_paths.size()<2 or head_paths.size()>5:return false
	heads.clear()
	for p in head_paths:
		var n=get_node_or_null(p)
		if not n is Node3D or n in heads:return false
		heads.append(n)
	axis=heads[1].global_position-heads[0].global_position;axis.y=0
	if axis.length_squared()<.04:return false
	axis=axis.normalized();side=axis.cross(Vector3.UP).normalized()
	midpoint=(heads[0].global_position+heads[1].global_position)*.5
	old_camera=get_viewport().get_camera_3d()
	if old_camera and (old_camera.global_position-midpoint).dot(side)<0:side=-side
	if camera==null:camera=Camera3D.new();add_child(camera);camera.top_level=true
	attributes=CameraAttributesPractical.new();camera.attributes=attributes
	while lamps.size()<heads.size():
		var l=OmniLight3D.new();add_child(l);l.top_level=true;l.omni_range=2.4;l.light_size=.35;l.light_indirect_energy=0;l.light_specular=.65;l.shadow_enabled=false;lamps.append(l)
	for l in lamps:l.hide();l.light_energy=0
	active=true;closing=false;fade_level=0;shot_clock=0;speaker=0;chosen={};override_on=false;last_visibility=0
	set_speaker(0,0);set_physics_process(not manual);return true
func set_speaker(i:int,stress:=0.0)->bool:
	if not active or closing or i<0 or i>=heads.size() or not is_finite(stress):return false
	speaker=i;tension=clampf(stress,0,1)
	if not override_on:last_visibility=0;index=0;best={};selection=true
	return true
func candidate(i:int)->Dictionary:
	var a:=heads[speaker].global_position;var center:=Vector3.ZERO;var listener:=1 if speaker==0 else 0
	var dist:=1e10;var facing:=heads[speaker].global_basis.z.normalized()*(1 if positive_z else -1)
	for j in heads.size():
		var p:=heads[j].global_position;center+=p
		if j!=speaker:
			var cost:=a.distance_squared_to(p)/(.08+maxf(0,facing.dot((p-a).normalized())))
			if cost<dist:dist=cost;listener=j
	center/=heads.size()
	var b:=heads[listener].global_position;var toward:=b-a;toward.y=0
	toward=axis if toward.length_squared()<.01 else toward.normalized()
	var span:=1.0
	for h in heads:span=maxf(span,h.global_position.distance_to(center)*2)
	var style:=i%4;var extra:=floorf(i/4.0)*.55;var pos:Vector3;var target:Vector3;var fov:float
	match style:
		0:pos=center+side*(maxf(3.4,span*1.7)+extra)+Vector3(0,.35,0);target=center-Vector3(0,.43,0);fov=46
		1:target=(a+b)*.5-Vector3(0,.28,0);pos=(a+b)*.5+side*(maxf(2.55,a.distance_to(b)*1.6)+extra)+Vector3(0,.08,0);fov=42
		2:target=a-Vector3(0,.18,0);pos=b+toward*.7+side*(.58+extra)+Vector3(0,.05,0);fov=38
		3:target=a-Vector3(0,.035,0);pos=a+toward*(1.15+extra)+side*(.55+extra*.4)+Vector3(0,.04,0);fov=25
	var signed_side=(pos-midpoint).dot(side)
	if signed_side<.30:pos+=side*(.30-signed_side)
	return {"pos":pos,"target":target,"fov":fov,"style":style}
func clear_ray(a:Vector3,b:Vector3)->bool:
	var q:=PhysicsRayQueryParameters3D.create(a,b,collision_mask);q.hit_from_inside=true
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()
func visibility(s:Dictionary,i:int)->float:
	var n:=heads[i];var p:=n.global_position;var right:=n.global_basis.x.normalized()
	var f:Vector3=(s.target-s.pos).normalized();var r:=f.cross(Vector3.UP).normalized();var u:=r.cross(f)
	var d:Vector3=p-s.pos;var z:=d.dot(f)
	if z<.1:return 0
	var half:=tan(deg_to_rad(s.fov)*.5);var sz:=get_viewport().get_visible_rect().size;var aspect:=sz.x/sz.y if sz.y>0 else 1.7778
	if absf(d.dot(r))>z*half*aspect*.91 or absf(d.dot(u))>z*half*.88:return 0
	var hits:=0
	for o in [Vector3.ZERO,right*.075,-right*.075,Vector3.UP*.075,Vector3.DOWN*.075]:
		if clear_ray(s.pos,p+o):hits+=1
	return hits/5.0
func score(s:Dictionary)->float:
	if visibility(s,speaker)<.99:return -1
	var a:=heads[speaker].global_position;var forward:=heads[speaker].global_basis.z.normalized()*(1 if positive_z else -1)
	var face:=forward.dot((s.pos-a).normalized())
	if face<-.1:return -1
	for j in heads.size():
		if j!=speaker and heads[j].global_position.distance_to(s.pos)<.43:return -1
	if s.style<=1:
		var n:=0
		for j in heads.size():
			if visibility(s,j)>.79:n+=1
		if n<2 or (s.style==0 and n<heads.size()):return -1
	var pref:=3 if tension>.72 else 2 if tension>.36 else 1 if not chosen.is_empty() else 0
	return 2+face+(2.5 if pref==s.style else 0)-.025*s.pos.distance_to(a)
func apply_shot(s:Dictionary):
	chosen=s;shot_clock=0;camera.global_transform=Transform3D(Basis(),s.pos).looking_at(s.target,Vector3.UP);camera.fov=s.fov;camera.make_current()
func set_fixed_shot(t:Transform3D,fov:=40.0)->bool:
	if not active or not t.is_finite() or not is_finite(fov) or fov<15 or fov>90 or absf(t.basis.determinant())<.001:return false
	override_on=true;selection=false;apply_shot({"pos":t.origin,"target":t.origin-t.basis.z.normalized()*2,"fov":fov,"style":4})
	camera.global_transform=t.orthonormalized();return true
func clear_fixed_shot():
	if active:override_on=false;set_speaker(speaker,tension)
func advance_seconds(dt:float)->bool:
	if not active or not is_finite(dt) or dt<0 or dt>.25:return false
	for n in heads:
		if not is_instance_valid(n):release_scene();return false
	shot_clock+=dt
	if selection and not closing:
		var s:=candidate(index);s.score=score(s)
		if s.score>=0 and (best.is_empty() or s.score>best.score):best=s
		index+=1
		if index==8:
			selection=false
			if not best.is_empty():apply_shot(best)
			elif chosen.is_empty() or last_visibility<.99:
				chosen={};last_visibility=0
				if is_instance_valid(old_camera):old_camera.make_current()
				else:camera.clear_current(false)
				index=0;best={};selection=true
	if not chosen.is_empty():
		if not override_on and not closing and not selection:
			var moved:=chosen.duplicate();moved.pos+=side*(.012*sin(shot_clock*.9))+Vector3(0,.006*sin(shot_clock*.7),0)
			last_visibility=visibility(moved,speaker)
			if (moved.pos-midpoint).dot(side)>.25 and last_visibility>.99:camera.global_transform=Transform3D(Basis(),moved.pos).looking_at(chosen.target,Vector3.UP)
			else:last_visibility=visibility(chosen,speaker)
		elif not selection:last_visibility=visibility(chosen,speaker)
		if last_visibility<.99 and not selection and not override_on and not closing:index=0;best={};selection=true
		var focus:=camera.global_position.distance_to(heads[speaker].global_position)
		attributes.dof_blur_far_enabled=depth_of_field and chosen.style in [2,3]
		attributes.dof_blur_far_distance=focus+.55;attributes.dof_blur_far_transition=1.25
		attributes.dof_blur_near_enabled=false;attributes.dof_blur_amount=.08
	fade_level=clampf(fade_level+(-dt if closing else dt if not chosen.is_empty() else 0.0)/fade_seconds,0,1)
	for i in heads.size():
		var p:=heads[i].global_position;var view:Vector3=(camera.global_position-p).normalized()
		var motivated:Vector3=(source_direction.normalized()*.75+view*.55+Vector3(0,.35,0)).normalized()
		if motivated.length_squared()<.01:motivated=Vector3.UP
		var l:=lamps[i];l.global_position=p+motivated*.85;l.light_color=light_tint
		var eased:=fade_level*fade_level*(3-2*fade_level)
		l.light_energy=fill_energy*eased*(1.0 if i==speaker else .72);l.visible=eased>.0001 and not chosen.is_empty()
	if closing and fade_level<=1e-6:release_scene()
	return true
func _physics_process(dt:float):advance_seconds(dt)
func end():
	if active:closing=true;selection=false
func release_scene():
	for l in lamps:l.light_energy=0;l.hide()
	if is_instance_valid(old_camera):old_camera.make_current()
	elif camera:camera.clear_current(false)
	active=false;chosen={};selection=false;closing=false;set_physics_process(false)
func is_active()->bool:return active
func get_camera()->Camera3D:return camera
func get_shot_style()->int:return -1 if chosen.is_empty() else chosen.style
func get_visible_fraction()->float:return last_visibility
func get_line_side()->float:return 0 if not camera else (camera.global_position-midpoint).dot(side)
