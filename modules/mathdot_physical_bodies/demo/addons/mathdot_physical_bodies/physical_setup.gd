@tool
extends RefCounted
## Original, opt-in game mannequin setup around Godot's native physical bones.
## Uses explicit authored/unit-scale skeleton poses; not anatomical simulation.
static func setup(skeleton: Skeleton3D, bone_names: Array[StringName], layer: int=2, mask: int=1) -> PhysicalBoneSimulator3D:
	if skeleton==null or not skeleton.is_inside_tree() or bone_names.is_empty():return null
	if not skeleton.global_transform.basis.get_scale().is_equal_approx(Vector3.ONE):return null
	for child in skeleton.get_children():
		if child is PhysicalBoneSimulator3D:return null # never replace existing rig
	var chosen:Dictionary={}
	for name_id in bone_names:
		var id:=skeleton.find_bone(name_id)
		if id<0:return null
		chosen[id]=true
	var roots:=0
	for id in chosen.keys():
		if not chosen.has(skeleton.get_bone_parent(id)):roots+=1
	if roots!=1:return null # require connected selected hierarchy
	var sim:=PhysicalBoneSimulator3D.new()
	sim.name="MathdotPhysicalSimulator"
	sim.influence=0.0
	skeleton.add_child(sim)
	for i in skeleton.get_bone_count():
		if not chosen.has(i):continue
		var bone:=PhysicalBone3D.new()
		bone.name="Physical_"+str(skeleton.get_bone_name(i))
		bone.set("bone_name",skeleton.get_bone_name(i))
		var axis:=Vector3.ZERO
		for child_idx in skeleton.get_bone_children(i):
			if chosen.has(child_idx):
				axis=skeleton.get_bone_rest(child_idx).origin
				break
		if axis.length()<.025:
			var p:=skeleton.get_bone_rest(i).origin
			axis=Vector3.UP*.15 if p.length()<.025 else p.normalized()*clampf(p.length()*.5,.08,.18)
		var length:=axis.length()
		var radius:=clampf(length*.19,.035,.12)
		var shape:=CapsuleShape3D.new()
		shape.radius=radius
		shape.height=maxf(2*radius,length*.88)
		bone.body_offset=Transform3D(Basis(Quaternion(Vector3.UP,axis.normalized())),axis*.5)
		bone.joint_offset=bone.body_offset.affine_inverse()
		var parent:=skeleton.get_bone_parent(i)
		bone.joint_type=PhysicalBone3D.JOINT_TYPE_CONE if parent>=0 and chosen.has(parent) else PhysicalBone3D.JOINT_TYPE_NONE
		if bone.joint_type==PhysicalBone3D.JOINT_TYPE_CONE:
			bone.set("joint_constraints/swing_span",36.0)
			bone.set("joint_constraints/twist_span",24.0)
		bone.mass=clampf(length*4.0,.3,3.0)
		bone.linear_damp=4.0
		bone.angular_damp=6.0
		bone.can_sleep=true
		bone.collision_layer=layer;bone.collision_mask=mask
		var c:=CollisionShape3D.new()
		c.name="BodyShape";c.shape=shape
		bone.add_child(c)
		sim.add_child(bone)
		if bone.get_bone_id()!=i:
			skeleton.remove_child(sim);sim.queue_free();return null
	return sim

static func canonical_names(skeleton:Skeleton3D)->Array[StringName]:
	# Deliberately refuse unrecognized rigs rather than guessing arbitrary anatomy.
	var groups:=[["pelvis","hips"],["chest","spine2","spine1","upperchest"],["head"],["larm","leftarm","leftupperarm"],["lforearm","leftforearm","leftlowerarm"],["rarm","rightarm","rightupperarm"],["rforearm","rightforearm","rightlowerarm"],["lthigh","leftthigh","leftupperleg"],["lshin","leftshin","leftlowerleg"],["rthigh","rightthigh","rightupperleg"],["rshin","rightshin","rightlowerleg"]]
	var selected:Array[StringName]=[]
	for aliases in groups:
		var match_id:=-1
		for i in skeleton.get_bone_count():
			var name_id:=str(skeleton.get_bone_name(i)).to_lower().replace("_","").replace("-","").replace(" ","")
			if name_id in aliases:
				if match_id>=0:return []
				match_id=i
		if match_id<0:return []
		selected.append(skeleton.get_bone_name(match_id))
	return selected
