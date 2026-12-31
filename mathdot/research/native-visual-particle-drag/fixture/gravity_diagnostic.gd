extends SceneTree
# Read-only diagnostics against exact candidate engine; no generated shader
# or particle output change. Run on original binary as well as log-only build.
const MODE := "particle_flag_mathdot_exact_quadratic_drag"
var fail:=0
func _initialize():
	call_deferred("run")
func check(ok:bool,label:String):
	if not ok:
		fail+=1
		push_error("MATHDOT_DRAG_DIAG_FAIL "+label)
func vec(v:Vector3)->Array:
	return [v.x,v.y,v.z]
func make_case(label:String,author:Vector3,opt:bool,friction:bool,disable_z:bool,attractor:bool=false):
	var m:=ParticleProcessMaterial.new()
	m.gravity=author
	m.attractor_interaction_enabled=attractor
	m.turbulence_enabled=false
	m.collision_mode=ParticleProcessMaterial.COLLISION_DISABLED
	m.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_DISABLE_Z,disable_z)
	m.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_DAMPING_AS_FRICTION,friction)
	m.set_param_max(ParticleProcessMaterial.PARAM_DAMPING,100.0)
	m.set_param_min(ParticleProcessMaterial.PARAM_DAMPING,100.0)
	m.set(MODE,opt)
	var rid:=m.get_rid()
	RenderingServer.force_sync()
	var effective=RenderingServer.material_get_param(rid,"gravity")
	check(effective is Vector3,label+" RS gravity uniform type")
	if not (effective is Vector3):
		return
	var expected:=Vector3(0,-0.000001,0) if author==Vector3.ZERO else author
	check(m.gravity==author,label+" authored gravity")
	check(effective==expected,label+" native submitted effective gravity")
	check(bool(m.get(MODE))==opt,label+" opt flag")
	var parameters:Dictionary={}
	for pair in [["linear_accel",ParticleProcessMaterial.PARAM_LINEAR_ACCEL],["radial_accel",ParticleProcessMaterial.PARAM_RADIAL_ACCEL],["tangent_accel",ParticleProcessMaterial.PARAM_TANGENTIAL_ACCEL],["radial_velocity",ParticleProcessMaterial.PARAM_RADIAL_VELOCITY],["orbit_velocity",ParticleProcessMaterial.PARAM_ORBIT_VELOCITY]]:
		var lo:=m.get_param_min(pair[1])
		var hi:=m.get_param_max(pair[1])
		parameters[pair[0]]=[lo,hi]
		check(lo==0.0 and hi==0.0,label+" zero "+pair[0])
	print("MATHDOT_DRAG_DIAG_UNIFORMS="+JSON.stringify({"label":label,"author_gravity":vec(m.gravity),"submitted_gravity":vec(effective),"force_y_exact_zero_at_zero_acceleration":effective.y==0.0,"opt":opt,"friction":friction,"disable_z":disable_z,"attractor":attractor,"parameters":parameters}))
func run():
	if RenderingServer.get_rendering_device()==null:
		quit(2)
		return
	make_case("zero_authored_2d",Vector3.ZERO,true,true,true)
	make_case("zero_authored_3d",Vector3.ZERO,true,true,false)
	make_case("sentinel_authored",Vector3(0,-0.000001,0),true,true,true)
	make_case("small_real_force",Vector3(0,-0.000002,0),true,true,true)
	make_case("ordinary",Vector3.ZERO,false,true,true)
	make_case("nonfriction",Vector3.ZERO,true,false,true)
	make_case("attractor",Vector3.ZERO,true,true,true,true)
	print("MATHDOT_DRAG_DIAG_DONE="+str(fail))
	quit(1 if fail else 0)
