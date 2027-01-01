extends RefCounted
const Reference = preload("res://reference.gd")
const NAMES = ["pelvis","spine","head","upper_l","lower_l","upper_r","lower_r","thigh_l","shin_l","foot_l","thigh_r","shin_r","foot_r"]
const CLIPS = ["idle","walk","run","sprint","attack","hit"]
const PARENTS = [-1,0,1,1,3,1,5,0,7,8,0,10,11]
const REST = [Vector3(0,0.92,0),Vector3(0,0.25,0),Vector3(0,0.39,0),Vector3(-0.23,0.24,0),Vector3(-0.28,0,0),Vector3(0.23,0.24,0),Vector3(0.28,0,0),Vector3(-0.13,-0.04,0),Vector3(0,-0.4,0),Vector3(0,-0.37,0),Vector3(0.13,-0.04,0),Vector3(0,-0.4,0),Vector3(0,-0.37,0)]
static func sample_pose(c: int,b: int,t: float) -> Dictionary:
 var phase := TAU*t
 var speed := float(c)
 var angle := 0.05*sin(phase+0.3*b)
 if c > 0 and c < 4:
  var sign_value := -1.0 if b in [3,4,10,11,12] else 1.0
  angle = sign_value*(0.16+0.13*c)*sin(phase + (0.5 if b in [4,6,8,11] else 0.0))
 elif c == 4:
  angle = 0.45*sin(phase+0.25*b)
 elif c == 5:
  angle = -0.38*sin(phase+0.17*b)
 var p: Vector3 = REST[b]
 if b == 0: p += Vector3(0.01*sin(phase),0.015*speed*cos(phase),0.015*speed)
 var q := Quaternion(Vector3.RIGHT,angle)*Quaternion(Vector3.UP,0.06*speed+0.07*cos(phase+0.19*b))
 return {"p":p,"q":q,"s":Vector3.ONE+Vector3(0.005,0.004,0.002)*sin(phase)}
static func clip_library() -> AnimationLibrary:
 var lib := AnimationLibrary.new()
 for c in CLIPS.size():
  var clip := Animation.new()
  clip.length = 1
  clip.loop_mode = Animation.LOOP_LINEAR
  for b in NAMES.size():
   var ptrack := clip.add_track(Animation.TYPE_POSITION_3D)
   var qtrack := clip.add_track(Animation.TYPE_ROTATION_3D)
   var strack := clip.add_track(Animation.TYPE_SCALE_3D)
   for channel in [ptrack,qtrack,strack]: clip.track_set_path(channel,NodePath("Skeleton:"+NAMES[b]))
   for f in 61:
    var t := f/60.0
    var p := sample_pose(c,b,t)
    clip.position_track_insert_key(ptrack,t,p.p)
    clip.rotation_track_insert_key(qtrack,t,p.q)
    clip.scale_track_insert_key(strack,t,p.s)
  lib.add_animation(CLIPS[c],clip)
 return lib
static func build_mesh(sk: Skeleton3D) -> ArrayMesh:
 var mesh := ArrayMesh.new()
 for group in 2:
  var mat := StandardMaterial3D.new()
  mat.albedo_color = Color(0.16,0.29,0.36) if group == 0 else Color(0.56,0.36,0.16)
  var tool := SurfaceTool.new()
  tool.begin(Mesh.PRIMITIVE_TRIANGLES)
  tool.set_material(mat)
  for b in NAMES.size():
   if b%2 != group: continue
   var box := BoxMesh.new()
   box.size = Vector3(0.32,0.25,0.25) if b < 3 else Vector3(0.18,0.31,0.18)
   var arrays := box.get_mesh_arrays()
   var pos: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
   var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
   var inds: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
   var bind := sk.get_bone_global_rest(b)
   for i in inds:
    tool.set_normal(bind.basis * normals[i])
    tool.set_bones(PackedInt32Array([b,0,0,0]))
    tool.set_weights(PackedFloat32Array([1,0,0,0]))
    tool.add_vertex(bind*pos[i])
  tool.index()
  var output := tool.commit_to_arrays()
  var all_indices: PackedInt32Array = output[Mesh.ARRAY_INDEX]
  var lod := PackedInt32Array()
  for i in range(0,all_indices.size()-2,6):
   lod.append(all_indices[i]);lod.append(all_indices[i+1]);lod.append(all_indices[i+2])
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,output,[],{4.0:lod})
  mesh.surface_set_material(group, mat)
 return mesh
static func add_rig(parent: Node,ref_mode: bool,tree_mode: bool,lib: AnimationLibrary,shared_mesh: ArrayMesh = null,shared_skin: Skin = null,bone_subset: PackedStringArray = PackedStringArray(NAMES), gait_mode: bool = false, path_mode: bool = false, motion_mode: bool = false) -> Dictionary:
 var actor := Node3D.new()
 parent.add_child(actor)
 var sk := Skeleton3D.new()
 sk.name = "Skeleton"
 actor.add_child(sk)
 sk.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
 for b in NAMES.size():
  sk.add_bone(NAMES[b])
  sk.set_bone_parent(b,PARENTS[b])
  sk.set_bone_rest(b,Transform3D(Basis.IDENTITY,REST[b]))
  sk.set_bone_pose_position(b,REST[b])
 var player := AnimationPlayer.new()
 player.name = "Player"
 actor.add_child(player)
 player.root_node = NodePath("..")
 player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
 player.add_animation_library("",lib)
 var tree: AnimationTree = null
 var playback: AnimationNodeStateMachinePlayback = null
 if tree_mode:
  tree = AnimationTree.new()
  actor.add_child(tree)
  tree.anim_player = tree.get_path_to(player)
  tree.root_node = NodePath("..")
  tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
  var machine := AnimationNodeStateMachine.new()
  for name_value in lib.get_animation_list():
   var node := AnimationNodeAnimation.new()
   node.animation = name_value
   machine.add_node(name_value,node)
  tree.tree_root = machine
  tree.active = true
  playback = tree.get("parameters/playback")
 var mod: SkeletonModifier3D
 if ref_mode: mod = preload("res://motion_reference.gd").new() if motion_mode else preload("res://path_reference.gd").new() if path_mode else preload("res://gait_reference.gd").new() if gait_mode else Reference.new()
 else:
  if not ClassDB.class_exists("MathdotLocomotion3D"):
   actor.queue_free()
   return {}
  mod = ClassDB.instantiate("MathdotLocomotion3D") as SkeletonModifier3D
 sk.add_child(mod)
 if not mod.call("configure",bone_subset):
  actor.queue_free()
  return {}
 var instance := MeshInstance3D.new()
 actor.add_child(instance)
 instance.skeleton = instance.get_path_to(sk)
 instance.mesh = build_mesh(sk) if shared_mesh == null else shared_mesh
 instance.skin = sk.create_skin_from_rest_transforms() if shared_skin == null else shared_skin
 var r := {"actor":actor,"sk":sk,"player":player,"tree":tree,"playback":playback,"mod":mod,"mesh":instance,"tree_mode":tree_mode}
 start(r,"idle",0)
 return r
static func start(r: Dictionary, name_value: String, phase: float) -> void:
 if r.tree_mode:
  r.playback.start(name_value,true)
  r.tree.advance(0.0)
  # state machine starts anew (phase ignored); authored state selection remains meaningful.
 else:
  r.player.play(name_value,0.0)
  r.player.seek(phase,true)
static func advance(r: Dictionary,dt: float) -> void:
 if r.tree_mode: r.tree.advance(dt)
 else: r.player.advance(dt)
 r.sk.advance(dt)
static func snapshot(r: Dictionary) -> Array[Dictionary]:
 var sk: Skeleton3D = r.sk
 var out: Array[Dictionary] = []
 for b in sk.get_bone_count():
  out.append({"p":sk.get_bone_pose_position(b),"q":sk.get_bone_pose_rotation(b),"s":sk.get_bone_pose_scale(b)})
 return out

