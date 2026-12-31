@tool
extends EditorPlugin
const PROFILES={
 "alpha":{"scene":"res://alpha.tscn","root":"Gallery","target":"Meshes/Primary","control":"Meshes/Protected","lamp":"Lighting/Bulb"},
 "beta":{"scene":"res://beta.tscn","root":"Observatory","target":"Room/Pedestal","control":"Mirror","lamp":"Key"}}
var profile=""
var generation=0
var baseline={}
var sealed=false
var checks=0
var failures=0
func _enter_tree():
 call_deferred("test")
func expect(ok:bool,label:String):
 checks+=1
 if not ok:
  failures+=1
  push_error(label)
func invalidate():
 generation+=1
 baseline={}
func refuse(reason:String):
 return {"ok":false,"reason":reason}
func open_profile(p:String):
 if not PROFILES.has(p): return false
 profile=p
 invalidate()
 EditorInterface.open_scene_from_path(PROFILES[p].scene)
 for i in range(120):
  await get_tree().process_frame
  var r=EditorInterface.get_edited_scene_root()
  if is_instance_valid(r) and r.scene_file_path==PROFILES[p].scene: return true
 return false
func bindings():
 if sealed or not PROFILES.has(profile):return {}
 var p=PROFILES[profile]
 var root=EditorInterface.get_edited_scene_root()
 if not is_instance_valid(root) or root.scene_file_path!=p.scene or str(root.name)!=p.root or EditorInterface.is_playing_scene():return {}
 var t=root.get_node_or_null(NodePath(p.target))
 var c=root.get_node_or_null(NodePath(p.control))
 var l=root.get_node_or_null(NodePath(p.lamp))
 if not(t is MeshInstance3D and c is MeshInstance3D and l is OmniLight3D):return {}
 if t==c or t.owner!=root or c.owner!=root or l.owner!=root:return {}
 if not(t.material_override is StandardMaterial3D and c.material_override is StandardMaterial3D):return {}
 if t.get_script()!=null or c.get_script()!=null or l.get_script()!=null:return {}
 return {"root":root,"target":t,"control":c,"lamp":l}
func material_row(n:MeshInstance3D):
 var m=n.material_override
 return {"id":str(n.get_instance_id()),"material_id":str(m.get_instance_id()),"color":m.albedo_color,"roughness":m.roughness,"metallic":m.metallic,"material_path":m.resource_path}
func projection(b:Dictionary):
 if b.is_empty():return {}
 return {"profile":profile,"root_id":str(b.root.get_instance_id()),"target":material_row(b.target),"control":material_row(b.control),"lamp":{"id":str(b.lamp.get_instance_id()),"energy":b.lamp.light_energy}}
func capture():
 var p=projection(bindings())
 if p.is_empty():return refuse("not authorized selected scene")
 if p!=baseline:
  generation+=1
  baseline=p.duplicate(true)
 return {"ok":true,"token":profile+":"+p.root_id+":"+str(generation),"state":p.duplicate(true)}
func scalar(v,hi:float):
 return typeof(v)==TYPE_FLOAT and is_finite(v) and v>=0.0 and v<=hi
func valid_color(v):
 return typeof(v)==TYPE_COLOR and scalar(v.r,1.0) and scalar(v.g,1.0) and scalar(v.b,1.0) and scalar(v.a,1.0)
func apply(token:String,ops:Array):
 var s=capture()
 if not s.ok or token!=s.token:return refuse("stale or unavailable")
 if ops.is_empty() or ops.size()>4:return refuse("batch bound")
 var b=bindings()
 var before=s.state
 var seen={}
 var material=false
 var lamp=false
 var color=before.target.color
 var rough=before.target.roughness
 var metal=before.target.metallic
 var energy=before.lamp.energy
 for op in ops:
  if not op is Dictionary or op.size()!=4 or not op.has_all(["role","field","expected","value"]):return refuse("schema")
  if typeof(op.role)!=TYPE_STRING or typeof(op.field)!=TYPE_STRING:return refuse("schema")
  var key=op.role+":"+op.field
  if seen.has(key):return refuse("duplicate")
  seen[key]=true
  match key:
   "target:color":
    if not valid_color(op.value) or typeof(op.expected)!=TYPE_COLOR or op.expected!=color or op.value==color:return refuse("color invalid or stale")
    color=op.value;material=true
   "target:roughness":
    if not scalar(op.value,1.0) or typeof(op.expected)!=TYPE_FLOAT or op.expected!=rough or op.value==rough:return refuse("rough invalid or stale")
    rough=op.value;material=true
   "target:metallic":
    if not scalar(op.value,1.0) or typeof(op.expected)!=TYPE_FLOAT or op.expected!=metal or op.value==metal:return refuse("metal invalid or stale")
    metal=op.value;material=true
   "lamp:energy":
    if not scalar(op.value,16.0) or typeof(op.expected)!=TYPE_FLOAT or op.expected!=energy or op.value==energy:return refuse("energy invalid or stale")
    energy=op.value;lamp=true
   _:return refuse("unsupported role or field")
 var mgr=EditorInterface.get_editor_undo_redo()
 var old=b.target.material_override
 var replacement:StandardMaterial3D
 if lamp and PackedFloat32Array([energy])[0]!=energy:return refuse("energy storage precision")
 if material:
  replacement=old.duplicate(false)
  replacement.albedo_color=color
  replacement.roughness=rough
  replacement.metallic=metal
  if replacement==old or replacement.resource_path!="":return refuse("copy refusal")
  if replacement.albedo_color!=color or replacement.roughness!=rough or replacement.metallic!=metal:return refuse("material storage precision")
 mgr.create_action("Registered role fixture edit",UndoRedo.MERGE_DISABLE,b.root)
 if material:
  mgr.add_do_property(b.target,"material_override",replacement)
  mgr.add_undo_property(b.target,"material_override",old)
 if lamp:
  mgr.add_do_property(b.lamp,"light_energy",energy)
  mgr.add_undo_property(b.lamp,"light_energy",before.lamp.energy)
 mgr.commit_action()
 invalidate()
 var after=projection(bindings())
 if after.is_empty() or after.control!=before.control or after.target.color!=color or after.target.roughness!=rough or after.target.metallic!=metal or after.lamp.energy!=energy or (material and after.target.material_id==before.target.material_id):
  sealed=true
  return {"ok":false,"committed":true,"reason":"postcondition mismatch; service sealed"}
 return {"ok":true,"committed":true,"saved":false}
func shortcut(which:String):
 var ev=InputEventShortcut.new()
 ev.shortcut=EditorInterface.get_editor_settings().get_shortcut(which)
 EditorInterface.get_base_control().get_viewport().push_input(ev,false)
 await get_tree().process_frame
 await get_tree().process_frame
func edit(role:String,field:String,expected,value):
 return {"role":role,"field":field,"expected":expected,"value":value}
func finish():
 print("NATIVE_REGISTERED_ROLE_CHECKS=",checks," FAILED=",failures)
 get_tree().quit(0 if failures==0 else 1)
func test():
 var mgr=EditorInterface.get_editor_undo_redo()
 mgr.history_changed.connect(invalidate)
 mgr.version_changed.connect(invalidate)
 var source_a=FileAccess.get_sha256("res://alpha.tscn")
 var source_b=FileAccess.get_sha256("res://beta.tscn")
 var past_token=""
 expect(not await open_profile("unknown"),"unknown trusted profile refused")
 for pp in ["alpha","beta"]:
  var opened=await open_profile(pp)
  expect(opened,"open distinct registered scene "+pp)
  if not opened: finish();return
  var b=bindings()
  var s=capture()
  expect(s.ok,"capture "+pp)
  if not s.ok:finish();return
  var tok=s.token
  expect(capture().token==tok,"stable revision")
  expect(str(b.root.name)==PROFILES[pp].root,"original distinct root name")
  expect((b.target.mesh is BoxMesh if pp=="alpha" else b.target.mesh is SphereMesh),"distinct native meshes")
  var before=s.state
  var old=b.target.material_override
  var initial_energy=b.lamp.light_energy
  expect(old==b.control.material_override,"initial alias")
  var h=mgr.get_history_undo_redo(mgr.get_object_history_id(b.root))
  expect(h!=null,"native history")
  if h==null:finish();return
  var hv=h.get_version()
  var hc=h.get_history_count()
  var ops=[edit("target","color",before.target.color,Color(.5,.25,.5,1)),edit("target","roughness",before.target.roughness,.25),edit("target","metallic",before.target.metallic,.5),edit("lamp","energy",before.lamp.energy,2.0)]
  expect(not apply(tok,[ops[0],edit("lamp","energy",before.lamp.energy,17.0)]).ok,"invalid second op")
  expect(not apply(tok,[edit("control","color",before.control.color,Color(.5,.25,.5,1))]).ok,"protected role refused")
  expect(not apply(tok,[edit("target","roughness",before.target.roughness,1)]).ok,"wrong numeric type refused")
  expect(not apply(tok,[edit("target","metallic",before.target.metallic,NAN)]).ok,"nonfinite refused")
  expect(not apply(tok,[edit("target","roughness",before.target.roughness,.37)]).ok,"unrepresentable roughness refused before commit")
  expect(not apply(tok,[edit("lamp","energy",before.lamp.energy,2.37)]).ok,"unrepresentable energy refused before commit")
  expect(not apply(tok,[{"role":"target","field":"color","expected":before.target.color,"value":Color(.5,.25,.5,1),"path":"Meshes/Primary"}]).ok,"caller path refused")
  if pp=="beta":expect(not apply(past_token,ops).ok,"cross-profile token refused")
  expect(capture().token==tok and h.get_version()==hv and h.get_history_count()==hc and b.target.material_override==old,"invalid batches exact native state/history")
  var result=apply(tok,ops)
  expect(result.ok,"typed native commit "+str(result))
  if not result.ok:finish();return
  var changed=b.target.material_override
  expect(changed!=old and unchanged_control(b,before) and b.lamp.light_energy==2.0,"copy-on-write and light")
  expect(changed.albedo_color==Color(.5,.25,.5,1) and changed.roughness==.25 and changed.metallic==.5,"exact target fields")
  expect(h.get_version()==hv+1 and h.get_history_count()==hc+1,"one native scene history action")
  expect(not apply(tok,ops).ok,"stale revision refused")
  var committed_token=capture().token
  await shortcut("ui_undo")
  expect(b.target.material_override==old and b.control.material_override==old and b.lamp.light_energy==initial_energy,"actual native undo restores alias and energy")
  await shortcut("ui_redo")
  expect(b.target.material_override==changed and b.lamp.light_energy==2.0 and unchanged_control(b,before),"actual native redo restores replacement")
  expect(capture().token!=committed_token,"ABA undo-redo invalidates revision")
  var external=capture().token
  b.lamp.light_energy=4.0
  expect(not apply(external,[edit("target","roughness",.25,.375)]).ok,"direct external projected edit stale")
  b.lamp.light_energy=2.0
  await shortcut("ui_undo")
  expect(b.target.material_override==old and b.lamp.light_energy==initial_energy,"final native undo")
  past_token=capture().token
  expect(FileAccess.get_sha256("res://alpha.tscn")==source_a and FileAccess.get_sha256("res://beta.tscn")==source_b,"both source bytes unchanged")
 finish()
func unchanged_control(b:Dictionary,before:Dictionary):
 return material_row(b.control)==before.control
