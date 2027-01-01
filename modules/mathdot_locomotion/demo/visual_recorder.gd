extends RefCounted
# Record evaluated bone poses after all existing modifiers, before restoration.
# Never touches the pose; offline film applies exported skin matrices to the original mesh.
class Witness extends SkeletonModifier3D:
 var sink:Callable
 func _process_modification_with_delta(delta:float)->void:
  if delta>0 and sink.is_valid():sink.call()
var files:Array[FileAccess]=[]
var owner_node:Node3D
static func vec(v:Vector3)->Array:return [v.x,v.y,v.z]
static func matrix(t:Transform3D)->Array:return [vec(t.basis.x),vec(t.basis.y),vec(t.basis.z),vec(t.origin)]
func attach(demo:Node3D,actors:Array[Dictionary],prefix:String)->void:
 owner_node=demo
 for i in actors.size():
  var actor:=actors[i]
  var f:=FileAccess.open(prefix+"_%d.jsonl"%i,FileAccess.WRITE)
  if f==null:push_error("Unable to open visual record");continue
  files.append(f)
  var mesh:Mesh=actor.mesh.mesh
  var skin:Skin=actor.mesh.skin
  var surfaces:Array=[]
  for s in mesh.get_surface_count():
   var a:Array=mesh.surface_get_arrays(s)
   var vertices:Array=[]
   for v in a[Mesh.ARRAY_VERTEX]:vertices.append(vec(v))
   var mat:StandardMaterial3D=mesh.surface_get_material(s)
   var color:=mat.albedo_color
   surfaces.append({"v":vertices,"i":Array(a[Mesh.ARRAY_INDEX]),"b":Array(a[Mesh.ARRAY_BONES]),"w":Array(a[Mesh.ARRAY_WEIGHTS]),"color":[color.r,color.g,color.b]})
  var binds:Array=[]
  for b in skin.get_bind_count():binds.append({"bone":skin.get_bind_bone(b),"matrix":matrix(skin.get_bind_pose(b))})
  f.store_line(JSON.stringify({"surfaces":surfaces,"binds":binds,"names":Array(preload("res://fixture.gd").NAMES)}))
  var w:=Witness.new();w.sink=capture.bind(actor,i);actor.sk.add_child(w)
func capture(actor:Dictionary,i:int)->void:
 var f:=files[i]
 var sk:Skeleton3D=actor.sk
 var m:SkeletonModifier3D=actor.mod
 var poses:Array=[]
 for b in sk.get_bone_count():poses.append(matrix(sk.get_bone_global_pose(b)))
 var data:Dictionary={"t":owner_node.elapsed,"actor":matrix(actor.mesh.global_transform),"sk":matrix(sk.global_transform),"poses":poses}
 if m.has_method("get_locked_mask"):
  data.mask=m.call("get_locked_mask");data.bad=m.call("get_unreachable_mask")
  data.targets=[vec(m.call("get_lock_target",0)),vec(m.call("get_lock_target",1))]
 if m.has_method("get_path_mode"):
  data.mode=m.call("get_path_mode");data.step=m.call("get_path_step_serial");data.side=m.call("get_path_step_foot");data.progress=m.call("get_path_step_progress")
 if owner_node.get("states")!=null:
  var state:Dictionary=owner_node.states[i]
  data.name=state.name;data.selected=state.selected;data.clip_time=state.time;data.statuses=state.statuses.duplicate()
 var camera:=owner_node.get_viewport().get_camera_3d()
 if camera!=null:data.camera=matrix(camera.global_transform)
 f.store_line(JSON.stringify(data))
 f.flush()
