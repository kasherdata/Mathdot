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
const MODEL="res://generated_triangle.gltf"
const IMPORT_OBS="res://.godot/material_import_observation.json"
const IMPORT_TMP="res://.godot/material_import_observation.tmp"
var fs: EditorFileSystem
var import_phase:="idle"
var import_start_count:=0
var import_finish_count:=0
var native_blocked_actual:=0
var ready_verified:=false
var initial_version:=0
var active_capture_ok:=false
var apply_attempts:=0

func _enter_tree()->void:
	call_deferred("_serve")
func _unchanged()->bool:
	return FileAccess.get_file_as_string(PATH)==baseline and FileAccess.get_file_as_string("res://other.tscn")==baseline_other
func _snapshot()->Dictionary:
	var s:Dictionary=svc.capture()
	if not s.get("ok",false):
		return {"ok":false,"reason":"capture_failed"}
	var t=target.material_override
	var c=control.material_override
	var a:Color=t.albedo_color
	var ca:Color=c.albedo_color
	return {"ok":true,"token":s.token,"color":[a.r,a.g,a.b,a.a],"roughness":t.roughness,"metallic":t.metallic,"energy":lamp.light_energy,"control_color":[ca.r,ca.g,ca.b,ca.a],"control_roughness":c.roughness,"control_metallic":c.metallic,"alias":t==c,"control_original":c==initial_material,"target_unsaved":t.resource_path.is_empty(),"history_count":history.get_history_count(),"history_version":history.get_version(),"initial_count":initial_count,"fixture_bytes_unchanged":_unchanged(),"phase":phase}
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
	if fs.is_scanning() or fs.is_importing() or import_phase!="ready":
		if fs.is_scanning() or fs.is_importing():
			native_blocked_actual+=1
		return {"ok":false,"committed":false,"reason":"import_barrier"}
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
	apply_attempts+=1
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
	return {"ok":snap.ok and snap.alias and snap.control_original and snap.energy==1.0 and snap.fixture_bytes_unchanged,"snapshot":snap}
func _serve()->void:
	if not ClassDB.class_exists("MathdotEditorMaterialEdit"):
		get_tree().quit(1)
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
	initial_version=history.get_version()
	fs=EditorInterface.get_resource_filesystem()
	fs.resources_reimporting.connect(_import_start)
	fs.resources_reimported.connect(_import_finish)
	for i in range(1200):
		if not fs.is_scanning() and not fs.is_importing():
			break
		await get_tree().create_timer(.025).timeout
	if fs.is_scanning() or fs.is_importing():
		get_tree().quit(5)
		return
	_publish(0,_snapshot())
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
			"start_import":
				if q.size()!=2 or import_phase!="idle" or fs.is_scanning() or fs.is_importing():
					data={"ok":false}
				else:
					import_phase="pending"
					_publish_import()
					call_deferred("_run_import")
					data={"ok":true}
			"import_status": data=_import_observation() if q.size()==2 else {"ok":false}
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

func _import_observation()->Dictionary:
	return {"phase":import_phase,"scanning":fs.is_scanning(),"importing":fs.is_importing(),"starts":import_start_count,"finishes":import_finish_count,"native_blocked_actual":native_blocked_actual,"verified":ready_verified,"active_capture_ok":active_capture_ok,"apply_attempts":apply_attempts,"snapshot":_snapshot()}
func _publish_import()->void:
	var f=FileAccess.open(IMPORT_TMP,FileAccess.WRITE)
	if not f:
		get_tree().quit(6)
		return
	f.store_string(JSON.stringify(_import_observation()))
	f.close()
	if DirAccess.rename_absolute(ProjectSettings.globalize_path(IMPORT_TMP),ProjectSettings.globalize_path(IMPORT_OBS))!=OK:
		get_tree().quit(6)
func _import_start(paths:PackedStringArray)->void:
	if MODEL not in paths:
		return
	import_phase="importing"
	import_start_count+=1
	var s=_snapshot()
	active_capture_ok=s.ok and s.alias and s.history_count==initial_count and s.history_version==initial_version and (fs.is_scanning() or fs.is_importing())
	var refused=_apply({"seq":0,"op":"apply","token":s.token,"color":[.75,.25,.5,1],"roughness":.125,"metallic":.75,"energy":2.0})
	if refused.get("reason","")!="import_barrier" or apply_attempts!=0:
		push_error("native active importer barrier failed")
		get_tree().quit(6)
		return
	_publish_import()
func _import_finish(paths:PackedStringArray)->void:
	if MODEL not in paths:
		return
	import_finish_count+=1
	import_phase="verifying"
	_publish_import()
func _run_import()->void:
	if FileAccess.file_exists(MODEL) or FileAccess.file_exists(MODEL+".import"):
		get_tree().quit(6)
		return
	var f=FileAccess.open(MODEL,FileAccess.WRITE)
	if not f:
		get_tree().quit(6)
		return
	f.store_string(grid_gltf(256))
	f.close()
	fs.scan()
	var deadline=Time.get_ticks_msec()+30000
	while Time.get_ticks_msec()<deadline:
		if import_finish_count>0 and not fs.is_scanning() and not fs.is_importing():
			break
		await get_tree().create_timer(.01).timeout
	if fs.is_scanning() or fs.is_importing() or import_start_count!=1 or import_finish_count!=1:
		get_tree().quit(6)
		return
	ready_verified=fs.get_file_type(MODEL)=="PackedScene" and FileAccess.file_exists(MODEL+".import") and check_mesh()
	var s=_snapshot()
	if not ready_verified or not active_capture_ok or native_blocked_actual<1 or apply_attempts!=0 or not s.ok or not s.alias or s.history_count!=initial_count or s.history_version!=initial_version:
		push_error("native import verification failed")
		get_tree().quit(6)
		return
	import_phase="ready"
	_publish_import()
func grid_gltf(n: int) -> String:
	var verts=(n+1)*(n+1)
	var indexes=n*n*6
	var off=verts*12
	var data:=PackedByteArray()
	data.resize(off+indexes*4)
	for y in range(n+1):
		for x in range(n+1):
			var k=(y*(n+1)+x)*12
			data.encode_float(k,float(x)/float(n))
			data.encode_float(k+4,float(y)/float(n))
			data.encode_float(k+8,0.0)
	var cursor=off
	for y in range(n):
		for x in range(n):
			var a=y*(n+1)+x
			var b=a+1
			var c=a+n+1
			var d=c+1
			for idx in [a,b,c,b,d,c]:
				data.encode_u32(cursor,idx)
				cursor+=4
	return JSON.stringify({"asset":{"version":"2.0","generator":"Mathdot synthetic grid"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0,"name":"SyntheticGrid"}],"meshes":[{"primitives":[{"attributes":{"POSITION":0},"indices":1,"mode":4}]}],"buffers":[{"byteLength":data.size(),"uri":"data:application/octet-stream;base64,"+Marshalls.raw_to_base64(data)}],"bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":off,"target":34962},{"buffer":0,"byteOffset":off,"byteLength":indexes*4,"target":34963}],"accessors":[{"bufferView":0,"componentType":5126,"count":verts,"type":"VEC3","min":[0,0,0],"max":[1,1,0]},{"bufferView":1,"componentType":5125,"count":indexes,"type":"SCALAR","min":[0],"max":[verts-1]}]})
func use_grid() -> bool:
	return true
func check_mesh() -> bool:
	var packed=ResourceLoader.load(MODEL,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE)
	if not packed is PackedScene:
		return false
	var root=packed.instantiate()
	if not root:
		return false
	var pending: Array[Node]=[root]
	var found:=false
	var walked:=0
	while not pending.is_empty() and walked<32:
		var n=pending.pop_back()
		walked+=1
		if n is MeshInstance3D and n.mesh is ArrayMesh and n.mesh.get_surface_count()==1:
			var arrays=n.mesh.surface_get_arrays(0)
			var v: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var ix=arrays[Mesh.ARRAY_INDEX]
			if n.mesh.surface_get_primitive_type(0)==Mesh.PRIMITIVE_TRIANGLES:
				if use_grid():
					var indexed=ix!=null and ix.size()>0
					var index_count=ix.size() if indexed else v.size()
					if index_count==393216:
						var area:=0.0
						var valid:=true
						for i in range(0,index_count,3):
							var a=ix[i] if indexed else i
							var b=ix[i+1] if indexed else i+1
							var c=ix[i+2] if indexed else i+2
							if mini(a,mini(b,c))<0 or maxi(a,maxi(b,c))>=v.size():
								valid=false
								break
							area+=(v[b]-v[a]).cross(v[c]-v[a]).length()*.5
						found=valid and absf(area-1.0)<.01
				elif v.size()==3 and (ix==null or ix.size()==0 or ix.size()==3):
					found=absf((v[1]-v[0]).cross(v[2]-v[0]).length()*.5-.5)<.001
		for child in n.get_children():
			pending.append(child)
	root.free()
	return found
