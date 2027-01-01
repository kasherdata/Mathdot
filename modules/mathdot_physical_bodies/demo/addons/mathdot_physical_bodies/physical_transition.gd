class_name MathdotPhysicalTransition
extends Node
## Opt-in control of a native PhysicsBoneSimulator. Game movement is never written.
signal catch_step_requested(direction:Vector3,steps:int)
signal animation_recovery_requested(from_back:bool)
signal transition_finished(simulating:bool)
@export var simulator: PhysicalBoneSimulator3D
@export_range(.02,1.0,.01) var enter_seconds:=.18
@export_range(.05,2.0,.01) var recover_seconds:=.35
var from_value:=0.0
var target_value:=0.0
var travel:=0.0
var duration:=.18
var blending:=false
func _ready()->void:
	set_physics_process(false)
func begin_cosmetic_fall()->bool:
	if simulator==null:return false
	if not simulator.is_simulating_physics():
		simulator.influence=0.0
		simulator.physical_bones_start_simulation()
	_start(1.0,enter_seconds)
	return true
func request_stagger(direction:Vector3,steps:int=1)->void:
	if direction.length_squared()>1e-8:
		catch_step_requested.emit(direction.normalized(),clampi(steps,1,2))
func recover_from_animation(from_back:bool)->bool:
	if simulator==null or not simulator.is_simulating_physics():return false
	# Caller chooses the actual authored get-up animation and gameplay root.
	animation_recovery_requested.emit(from_back)
	_start(0.0,recover_seconds)
	return true
func _start(target:float,seconds:float)->void:
	from_value=simulator.influence
	target_value=target
	duration=maxf(.02,seconds)
	travel=0
	blending=true
	set_physics_process(true)
func _physics_process(delta:float)->void:
	travel=minf(duration,travel+delta)
	var t:=travel/duration
	var eased:=t*t*(3-2*t)
	simulator.influence=lerpf(from_value,target_value,eased)
	if travel>=duration:
		blending=false
		if target_value==0:
			simulator.physical_bones_stop_simulation()
		set_physics_process(false)
		transition_finished.emit(target_value>0)
