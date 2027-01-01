extends SceneTree
const MODE:="particle_flag_mathdot_exact_quadratic_drag"
const SENTINEL:=Vector3(0,-0.000001,0)
const ORIGIN:=Vector3(0,.125,0)
const DT:=.125
var fail:=0
var records:Array=[]
func _initialize():
	call_deferred("run")
func check(ok:bool,label:String,data:Variant=null):
	if not ok:
		fail+=1
		push_error("DRAG_CACHE_FAIL "+label+" "+str(data))
	records.append({"name":label,"ok":ok,"data":data})
func material(author:Vector3)->ParticleProcessMaterial:
	var m:=ParticleProcessMaterial.new()
	m.gravity=author
	m.attractor_interaction_enabled=false
	m.turbulence_enabled=false
	m.collision_mode=ParticleProcessMaterial.COLLISION_DISABLED
	m.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_DISABLE_Z,true)
	m.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_DAMPING_AS_FRICTION,true)
	m.set_param_max(ParticleProcessMaterial.PARAM_DAMPING,100.0)
	m.set_param_min(ParticleProcessMaterial.PARAM_DAMPING,100.0)
	m.set(MODE,true)
	return m
func alloc(mat:ParticleProcessMaterial)->RID:
	var p:=RenderingServer.particles_create()
	RenderingServer.particles_set_mode(p,RenderingServer.PARTICLES_MODE_2D)
	RenderingServer.particles_set_amount(p,1)
	RenderingServer.particles_set_amount_ratio(p,1.0)
	RenderingServer.particles_set_emitting(p,false)
	RenderingServer.particles_set_lifetime(p,100.0)
	RenderingServer.particles_set_speed_scale(p,0.0)
	RenderingServer.particles_set_fixed_fps(p,8)
	RenderingServer.particles_set_fractional_delta(p,false)
	RenderingServer.particles_set_interpolate(p,false)
	RenderingServer.particles_set_use_local_coordinates(p,true)
	RenderingServer.particles_set_draw_passes(p,0)
	RenderingServer.particles_set_emission_transform(p,Transform3D.IDENTITY)
	RenderingServer.particles_set_process_material(p,mat.get_rid())
	return p
func advance(a:RID,b:RID,dt:float):
	for p in [a,b]:
		RenderingServer.particles_request_process_time(p,dt,0.0)
		RenderingServer.particles_request_process(p)
	RenderingServer.force_draw(false,0.0)
	RenderingServer.force_sync()
func pair(a:ParticleProcessMaterial,b:ParticleProcessMaterial,a_exact:bool,label:String):
	var ar:=a.get_rid()
	var br:=b.get_rid()
	RenderingServer.force_sync()
	check(RenderingServer.material_get_param(ar,"gravity")==SENTINEL and RenderingServer.material_get_param(br,"gravity")==SENTINEL,label+" identical submitted gravity")
	check(RenderingServer.material_get_param(ar,"mathdot_authored_zero_gravity")==a_exact and RenderingServer.material_get_param(br,"mathdot_authored_zero_gravity")==(not a_exact),label+" independent authored-zero uniform")
	var pa:=alloc(a)
	var pb:=alloc(b)
	advance(pa,pb,0.0)
	var flags:=RenderingServer.PARTICLES_EMIT_FLAG_POSITION|RenderingServer.PARTICLES_EMIT_FLAG_ROTATION_SCALE|RenderingServer.PARTICLES_EMIT_FLAG_VELOCITY
	for p in [pa,pb]:
		RenderingServer.particles_emit(p,Transform3D(Basis.IDENTITY,ORIGIN),Vector3(20,0,0),Color.WHITE,Color(0,0,0,0),flags)
	advance(pa,pb,DT)
	var ba:=RenderingServer.particles_get_current_aabb(pa)
	var bb:=RenderingServer.particles_get_current_aabb(pb)
	var expected:=ORIGIN+Vector3(20.0/(1.0+0.05*100.0*20.0*DT)*DT,0,0)
	var exact_pos:=ba.get_center() if a_exact else bb.get_center()
	var legacy_pos:=bb.get_center() if a_exact else ba.get_center()
	check(ba.size==Vector3.ZERO and bb.size==Vector3.ZERO,label+" both actual single particle")
	check(exact_pos.distance_to(expected)<=.00005 and legacy_pos.distance_to(ORIGIN)<=.00005,label+" simultaneous native motion distinguishes identical uniform gravity",{"exact":[exact_pos.x,exact_pos.y,exact_pos.z],"legacy":[legacy_pos.x,legacy_pos.y,legacy_pos.z],"expected_x":expected.x})
	advance(pa,pb,0.0)
	check(RenderingServer.particles_get_current_aabb(pa)==ba and RenderingServer.particles_get_current_aabb(pb)==bb,label+" no implicit step")
	RenderingServer.free_rid(pa)
	RenderingServer.free_rid(pb)
	RenderingServer.force_sync()
func run():
	if RenderingServer.get_rendering_device()==null:
		quit(2)
		return
	RenderingServer.set_render_loop_enabled(false)
	var a:=material(Vector3.ZERO)
	var b:=material(SENTINEL)
	# Both live at once with identical static material keys; only dynamic author
	# gravity and per-material uniform differ; source key excludes gravity.
	pair(a,b,true,"initial same-key pair")
	a.gravity=SENTINEL
	b.gravity=Vector3.ZERO
	# Change gravity on existing materials, no material replacement.
	pair(a,b,false,"swapped same-key pair")
	print("NATIVE_DRAG_CACHE_SHARING="+JSON.stringify({"failures":fail,"records":records}))
	quit(1 if fail else 0)
