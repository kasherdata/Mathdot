@tool
class_name MathdotVisualLengthGuard
extends SkeletonModifier3D
## Optional cosmetic pose projection after the simulator, not a physics correction.
@export var simulator:PhysicalBoneSimulator3D
@export var protect_only:Array[StringName]=[]
var last_error:=0.0
var samples:=0
func _process_modification() -> void:
	if simulator==null or not simulator.is_simulating_physics() or simulator.influence<.999:return
	var s:=get_skeleton()
	if s==null:return
	last_error=0.0
	for i in s.get_bone_count():
		if s.get_bone_parent(i)<0:continue # preserve simulated pelvis and game root
		if not protect_only.is_empty() and s.get_bone_name(i) not in protect_only:continue
		var rest:=s.get_bone_rest(i).origin
		s.set_bone_pose_position(i,rest)
		last_error=maxf(last_error,s.get_bone_pose_position(i).distance_to(rest))
		samples+=1
