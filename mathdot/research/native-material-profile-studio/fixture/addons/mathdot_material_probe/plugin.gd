@tool
extends EditorPlugin
const PATH="res://mathdot_material_fixture.tscn"
const REQ="res://.godot/material_probe_request.json"
const RES="res://.godot/material_probe_response.json"
const TEMP="res://.godot/material_probe_response.tmp"
var svc: Object
var target: MeshInstance3D
var control: MeshInstance3D
var lamp: OmniLight3D
var history: UndoRedo
var baseline: String
var baseline_other: String
var initial_material: Material
var initial_count: int
var phase := "initial"
const PROFILE_PATH="res://fixture-profile.txt"
const PROFILE_HASHES={"box_blue":"5ab5bee685aae932bd5f5bd592c10d779892378c226ca0242de2f44442ae91f1","sphere_amber":"5178c6b098a971862f412ecee9d1a6014569b1e08e8355428d4a1de9b8da4702"}
var profile_id:String
var initial_snapshot:Dictionary={}

func _enter_tree()->void:
	call_deferred("_serve")
func _unchanged()->bool:
	return FileAccess.get_file_as_string(PATH)==baseline and FileAccess.get_file_as_string("res://other.tscn")==baseline_other and FileAccess.get_file_as_string(PROFILE_PATH)==profile_id
func _snapshot()->Dictionary:
	var s:Dictionary=svc.capture()
	if not s.get("ok",false):
		return {"ok":false,"reason":"capture_failed"}
	var t=target.material_override
	var c=control.material_override
	var a:Color=t.albedo_color
	var ca:Color=c.albedo_color
	return {"ok":true,"token":s.token,"profile":profile_id,"scene_sha256":FileAccess.get_sha256(PATH),"geometry":target.mesh.get_class(),"color":[a.r,a.g,a.b,a.a],"roughness":t.roughness,"metallic":t.metallic,"energy":lamp.light_energy,"control_color":[ca.r,ca.g,ca.b,ca.a],"control_roughness":c.roughness,"control_metallic":c.metallic,"alias":t==c,"control_original":c==initial_material,"target_unsaved":t.resource_path.is_empty(),"history_count":history.get_history_count(),"history_version":history.get_version(),"initial_count":initial_count,"fixture_bytes_unchanged":_unchanged(),"phase":phase}
func _publish(seq:int,data:Dictionary)->void:
	var f=FileAccess.open(TEMP,FileAccess.WRITE)
	if f==null:
		get_tree().quit(3)
		return
	f.store_string(JSON.stringify({"seq":seq,"data":data}))
	f.close()
	if DirAccess.rename_absolute(ProjectSettings.globalize_path(TEMP),ProjectSettings.globalize_path(RES))!=OK:
		get_tree().quit(3)
func _number(x:Variant,hi:float)->bool:
	return (typeof(x)==TYPE_FLOAT or typeof(x)==TYPE_INT) and is_finite(float(x)) and x>=0 and x<=hi
func _op(row:Dictionary,field:String,value:Variant)->Dictionary:
	return {"id":row.id,"field":field,"expected":row[field],"value":value}
func _apply(q:Dictionary)->Dictionary:
	if q.size()!=7 or not q.has_all(["seq","op","token","color","roughness","metallic","energy"]):
		return {"ok":false,"reason":"schema"}
	if typeof(q.token)!=TYPE_STRING or q.token.length()!=32 or typeof(q.color)!=TYPE_ARRAY or q.color.size()!=4:
		return {"ok":false,"reason":"schema"}
	for x in q.color:
		if not _number(x,1.0):
			return {"ok":false,"reason":"color"}
	if not _number(q.roughness,1.0) or not _number(q.metallic,1.0) or not _number(q.energy,16.0):
		return {"ok":false,"reason":"range"}
	var s:Dictionary=svc.capture()
	if not s.get("ok",false):
		return {"ok":false,"reason":"capture_failed"}
	if phase!="initial" and q.token==s.token:
		return {"ok":false,"reason":"one_transaction_limit"}
	var t:Dictionary=s.nodes.Target
	var l:Dictionary=s.nodes.Lamp
	var a=Color(float(q.color[0]),float(q.color[1]),float(q.color[2]),float(q.color[3]))
	var ops=[_op(t,"color",a),_op(t,"roughness",float(q.roughness)),_op(t,"metallic",float(q.metallic)),_op(l,"energy",float(q.energy))]
	var r:Dictionary=svc.apply(q.token,ops)
	if r.get("ok",false):
		phase="committed"
	return {"ok":r.get("ok",false),"committed":r.get("committed",false),"saved":r.get("saved",false),"reason":r.get("reason",""),"snapshot":_snapshot()}
func _undo(q:Dictionary)->Dictionary:
	if q.size()!=3 or not q.has_all(["seq","op","token"]):
		return {"ok":false,"reason":"schema"}
	var s:Dictionary=svc.capture()
	if phase!="committed" or not s.get("ok",false) or q.token!=s.token:
		return {"ok":false,"reason":"undo_precondition"}
	var ev:=InputEventShortcut.new()
	ev.shortcut=EditorInterface.get_editor_settings().get_shortcut("ui_undo")
	EditorInterface.get_base_control().get_viewport().push_input(ev,false)
	await get_tree().process_frame
	await get_tree().process_frame
	phase="undone"
	var snap=_snapshot()
	return {"ok":snap.ok and snap.alias and snap.control_original and snap.energy==initial_snapshot.energy and snap.color==initial_snapshot.color and snap.roughness==initial_snapshot.roughness and snap.metallic==initial_snapshot.metallic and snap.fixture_bytes_unchanged,"snapshot":snap}
func _serve()->void:
	if not ClassDB.class_exists("MathdotEditorMaterialEdit"):
		get_tree().quit(1)
		return
	profile_id=FileAccess.get_file_as_string(PROFILE_PATH)
	if not PROFILE_HASHES.has(profile_id) or FileAccess.get_sha256(PATH)!=PROFILE_HASHES[profile_id]:
		get_tree().quit(7)
		return
	EditorInterface.open_scene_from_path(PATH)
	var root:Node
	for i in range(120):
		await get_tree().process_frame
		var r=EditorInterface.get_edited_scene_root()
		if is_instance_valid(r) and r.scene_file_path==PATH:
			root=r
			break
	if root==null:
		get_tree().quit(1)
		return
	svc=ClassDB.instantiate("MathdotEditorMaterialEdit")
	target=root.get_node("Target")
	control=root.get_node("Control")
	lamp=root.get_node("Lamp")
	initial_material=target.material_override
	baseline=FileAccess.get_file_as_string(PATH)
	baseline_other=FileAccess.get_file_as_string("res://other.tscn")
	var mgr=EditorInterface.get_editor_undo_redo()
	history=mgr.get_history_undo_redo(mgr.get_object_history_id(root))
	if history==null:
		get_tree().quit(1)
		return
	initial_count=history.get_history_count()
	initial_snapshot=_snapshot()
	_publish(0,initial_snapshot)
	var seq:=1
	var deadline=Time.get_ticks_msec()+120000
	while Time.get_ticks_msec()<deadline and seq<=24:
		await get_tree().create_timer(0.02).timeout
		if not FileAccess.file_exists(REQ):
			continue
		var raw=FileAccess.get_file_as_string(REQ)
		DirAccess.remove_absolute(ProjectSettings.globalize_path(REQ))
		var q=JSON.parse_string(raw) if raw.length()<=4096 else null
		if typeof(q)!=TYPE_DICTIONARY or q.get("seq",-1)!=seq:
			get_tree().quit(2)
			return
		var data:Dictionary
		match q.get("op",""):
			"read": data=_snapshot() if q.size()==2 else {"ok":false,"reason":"schema"}
			"apply": data=_apply(q)
			"undo": data=await _undo(q)
			"close":
				_publish(seq,{"ok":q.size()==2 and _unchanged(),"fixture_bytes_unchanged":_unchanged()})
				get_tree().quit(0)
				return
			_: data={"ok":false,"reason":"unknown"}
		_publish(seq,data)
		seq+=1
	get_tree().quit(4)
