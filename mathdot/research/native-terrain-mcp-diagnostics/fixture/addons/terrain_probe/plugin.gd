@tool
extends EditorPlugin

const FIXTURE = "res://terrain_fixture.tscn"
const OTHER = "res://other.tscn"
var checks := 0
var failures := 0
var revision := 0
var prior: Dictionary = {}
var sealed := false

func _enter_tree() -> void:
	var mgr := EditorInterface.get_editor_undo_redo()
	mgr.history_changed.connect(_invalidate)
	mgr.version_changed.connect(_invalidate)
	scene_changed.connect(_scene_changed)
	call_deferred("_serve")

func _invalidate() -> void:
	prior = {}
	revision += 1

func _scene_changed(_root: Node) -> void:
	_invalidate()

func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(label)

func selection() -> Dictionary:
	var root := EditorInterface.get_edited_scene_root()
	if root == null or root.scene_file_path != FIXTURE or root.name != "TerrainFixture" or EditorInterface.is_playing_scene():
		return {}
	var target := root.get_node_or_null("Target/Grid") as CollisionShape3D
	var control := root.get_node_or_null("Control/Grid") as CollisionShape3D
	if target == null or control == null or target.owner != root or control.owner != root:
		return {}
	if not target.shape is HeightMapShape3D or not control.shape is HeightMapShape3D:
		return {}
	var a := target.shape as HeightMapShape3D
	var b := control.shape as HeightMapShape3D
	if a.map_width != 4 or a.map_depth != 3 or b.map_width != 4 or b.map_depth != 3:
		return {}
	var data := a.map_data
	var ctrl := b.map_data
	if data.size() != 12 or ctrl.size() != 12:
		return {}
	for x in data:
		if not is_finite(x) or absf(x) > 4.0:
			return {}
	for x in ctrl:
		if not is_finite(x) or absf(x) > 4.0:
			return {}
	var mgr := EditorInterface.get_editor_undo_redo()
	var history := mgr.get_history_undo_redo(mgr.get_object_history_id(root))
	if history == null:
		return {}
	var projection := {"root":root.get_instance_id(), "target":target.get_instance_id(),
			"control":control.get_instance_id(), "shape":a.get_instance_id(),
			"control_shape":b.get_instance_id(), "data":data, "control_data":ctrl,
			"history":history.get_version()}
	return {"projection":projection,"target":target,"control":control,"shape":a,"root":root}

func capture() -> Dictionary:
	if sealed:
		return {"ok":false}
	var s := selection()
	if s.is_empty():
		prior = {}
		revision += 1
		return {"ok":false}
	if s.projection != prior:
		revision += 1
		prior = s.projection.duplicate(true)
	return {"ok":true,"revision":revision,"data":prior.data.duplicate()}

# Pure batch planner. Every operation is validated against the same current
# data snapshot; a separately supplied changed-only batch must be resubmitted.
# Never commits, alters revision, or mutates the original Resource.
func plan_cells(s: Dictionary, ops: Array) -> Dictionary:
	if ops.is_empty() or ops.size() > 4:
		return {"ok":false,"reason":"batch bound","diagnostics":[],"changed_only":[]}
	var current: PackedFloat32Array = s.projection.data
	var values: PackedFloat32Array = current.duplicate()
	var counts: Dictionary = {}
	for op in ops:
		if not op is Dictionary or op.size() != 4:
			return {"ok":false,"reason":"schema","diagnostics":[],"changed_only":[]}
		if not op.has_all(["x","z","expected","height"]) or typeof(op.x)!=TYPE_INT or typeof(op.z)!=TYPE_INT or typeof(op.height)!=TYPE_FLOAT or typeof(op.expected)!=TYPE_FLOAT:
			return {"ok":false,"reason":"field types","diagnostics":[],"changed_only":[]}
		if op.x<0 or op.x>=4 or op.z<0 or op.z>=3 or not is_finite(op.height) or absf(op.height)>4.0 or not is_finite(op.expected) or absf(op.expected)>4.0:
			return {"ok":false,"reason":"cell range","diagnostics":[],"changed_only":[]}
		var i: int = op.z*4+op.x
		counts[i] = int(counts.get(i,0))+1
	var diagnostics: Array[Dictionary] = []
	var changed: Array[Dictionary] = []
	var conflict := false
	var no_change := false
	for op in ops:
		var i: int = op.z*4+op.x
		var q: float = PackedFloat32Array([op.height])[0]
		var status := "READY"
		# All occurrences of a duplicate are marked, not just the second.
		if int(counts[i])>1:
			status = "DUPLICATE"
			conflict = true
		elif op.expected != current[i]:
			status = "EXPECTED_MISMATCH"
			conflict = true
		elif q == current[i]:
			status = "NO_CHANGE"
			no_change = true
		else:
			values[i] = q
			changed.append({"x":op.x,"z":op.z,"expected":op.expected,"height":op.height})
		diagnostics.append({"x":op.x,"z":op.z,"expected":op.expected,"current":current[i],
			"requested_height":op.height,"stored_height":q,"status":status})
	# Suggest a newly authored proposal only for no-op-only failures. Conflicts
	# require reread/review, never automatic omission. Empty/all-ready have no
	# suggestion. Preserve original isolated refusal reason strings.
	var reason := "duplicate/stale cell" if conflict else ("no change" if no_change else "")
	var suggested: Array[Dictionary] = []
	if no_change and not conflict and not changed.is_empty():
		suggested = changed
	return {"ok":reason.is_empty(),"reason":reason,"diagnostics":diagnostics,
		"changed_only":suggested,"values":values}

func guarded_plan(token: int, ops: Array) -> Dictionary:
	var s := selection()
	if sealed or s.is_empty() or prior.is_empty() or token != revision or prior != s.projection:
		return {"ok":false,"reason":"stale or ineligible","diagnostics":[],"changed_only":[]}
	return plan_cells(s,ops)

func apply(token: int, ops: Array) -> Dictionary:
	var s := selection()
	if sealed or s.is_empty() or prior.is_empty() or token != revision or prior != s.projection:
		return {"ok":false,"reason":"stale or ineligible","diagnostics":[],"changed_only":[]}
	var plan := plan_cells(s,ops)
	if not plan.ok:
		return {"ok":false,"reason":plan.reason,"diagnostics":plan.diagnostics,"changed_only":plan.changed_only}
	var values: PackedFloat32Array = plan.values
	var replacement: HeightMapShape3D = s.shape.duplicate(false)
	if replacement == null or replacement == s.shape or not replacement.resource_path.is_empty():
		return {"ok":false,"reason":"detached shape unavailable"}
	replacement.map_data = values
	if replacement.map_data != values:
		return {"ok":false,"reason":"native data mismatch"}
	var mgr := EditorInterface.get_editor_undo_redo()
	mgr.create_action("Fixture terrain height edit", UndoRedo.MERGE_DISABLE, s.target)
	mgr.add_do_property(s.target,"shape",replacement)
	mgr.add_undo_property(s.target,"shape",s.shape)
	mgr.commit_action()
	prior = {}
	revision += 1
	# This fixture verifies postconditions and reports failure, does not attempt automatic rollback.
	var after := selection()
	var ok: bool = not after.is_empty() and after.shape == replacement and after.projection.data == values and after.projection.control_shape == s.projection.control_shape and after.projection.control_data == s.projection.control_data
	if not ok:
		sealed = true
	return {"ok":ok,"committed":true,"saved":false,"sealed":sealed,"diagnostics":plan.diagnostics,"changed_only":[]}

func open_scene(path: String) -> Node:
	EditorInterface.open_scene_from_path(path)
	for i in range(120):
		await get_tree().process_frame
		var root := EditorInterface.get_edited_scene_root()
		if is_instance_valid(root) and root.scene_file_path == path:
			return root
	return null

func shortcut(action: String) -> void:
	var ev := InputEventShortcut.new()
	ev.shortcut = EditorInterface.get_editor_settings().get_shortcut(action)
	EditorInterface.get_base_control().get_viewport().push_input(ev,false)
	await get_tree().process_frame
	await get_tree().process_frame


const REQ="res://.godot/terrain_probe_request.json"
const RES="res://.godot/terrain_probe_response.json"
const TEMP="res://.godot/terrain_probe_response.tmp"
var phase := "initial"
var initial_shape: HeightMapShape3D
var initial_values: PackedFloat32Array
var history: UndoRedo
var baseline: PackedByteArray
var baseline_other: PackedByteArray

func unchanged() -> bool:
	return FileAccess.get_file_as_bytes(FIXTURE)==baseline and FileAccess.get_file_as_bytes(OTHER)==baseline_other

func snapshot() -> Dictionary:
	var s:=selection()
	var c:=capture()
	if s.is_empty() or not c.ok:
		return {"ok":false,"reason":"ineligible"}
	var native_data:Dictionary=PhysicsServer3D.shape_get_data(s.shape.get_rid())
	return {"ok":true,"token":c.revision,"heights":Array(s.projection.data),"control_heights":Array(s.projection.control_data),"alias":s.target.shape==s.control.shape,"control_original":s.control.shape==initial_shape,"target_unsaved":s.shape.resource_path.is_empty(),"physics_heights":Array(native_data.heights),"width":native_data.width,"depth":native_data.depth,"min_height":native_data.min_height,"max_height":native_data.max_height,"history_count":history.get_history_count(),"history_version":history.get_version(),"phase":phase,"fixture_bytes_unchanged":unchanged()}

func publish(seq:int,data:Dictionary)->void:
	var f:=FileAccess.open(TEMP,FileAccess.WRITE)
	if f==null:
		get_tree().quit(3)
		return
	f.store_string(JSON.stringify({"seq":seq,"data":data}))
	f.close()
	if DirAccess.rename_absolute(ProjectSettings.globalize_path(TEMP),ProjectSettings.globalize_path(RES))!=OK:
		get_tree().quit(3)

func num(v:Variant)->bool:
	return (typeof(v)==TYPE_INT or typeof(v)==TYPE_FLOAT) and is_finite(float(v))

func integer(v:Variant)->bool:
	return num(v) and float(v)==floorf(float(v))

func terrain_request(q:Dictionary, preflight:bool)->Dictionary:
	if q.size()!=4 or not q.has_all(["seq","op","token","cells"]) or not integer(q.token) or not q.cells is Array or q.cells.is_empty() or q.cells.size()>4:
		return {"ok":false,"reason":"schema","diagnostics":[],"changed_only":[]}
	var before:=snapshot()
	if not before.ok or q.token!=before.token:
		return {"ok":false,"committed":false,"saved":false,"eligible_for_apply":false,"reason":"stale","diagnostics":[],"changed_only":[],"snapshot":before}
	if phase!="initial":
		return {"ok":false,"committed":false,"saved":false,"eligible_for_apply":false,"reason":"one_transaction_limit","diagnostics":[],"changed_only":[],"snapshot":before}
	var ops:Array=[]
	for c in q.cells:
		if not c is Dictionary or c.size()!=4 or not c.has_all(["x","z","expected","height"]) or not integer(c.x) or not integer(c.z) or not num(c.expected) or not num(c.height):
			return {"ok":false,"reason":"cell_schema","diagnostics":[],"changed_only":[]}
		if c.x<0 or c.x>3 or c.z<0 or c.z>2 or absf(c.expected)>4 or absf(c.height)>4:
			return {"ok":false,"reason":"cell_range","diagnostics":[],"changed_only":[]}
		ops.append({"x":int(c.x),"z":int(c.z),"expected":float(c.expected),"height":float(c.height)})
	if preflight:
		var plan:=guarded_plan(int(q.token),ops)
		return {"ok":plan.ok,"eligible_for_apply":plan.ok,"committed":false,"saved":false,"reason":plan.reason,
			"diagnostics":plan.diagnostics,"changed_only":plan.changed_only,"snapshot":snapshot()}
	var r:=apply(int(q.token),ops)
	if r.get("committed",false):
		phase="committed" if r.ok else "sealed"
	return {"ok":r.ok,"committed":r.get("committed",false),"saved":false,"reason":r.get("reason",""),
		"diagnostics":r.get("diagnostics",[]),"changed_only":r.get("changed_only",[]),"snapshot":snapshot()}

func undo_request(q:Dictionary)->Dictionary:
	if q.size()!=3 or not q.has_all(["seq","op","token"]) or not integer(q.token):
		return {"ok":false,"reason":"schema"}
	var s:=snapshot()
	if phase!="committed" or not s.ok or q.token!=s.token:
		return {"ok":false,"reason":"undo_precondition"}
	await shortcut("ui_undo")
	phase="undone"
	var after:=snapshot()
	return {"ok":after.ok and after.alias and after.control_original and after.heights==Array(initial_values) and after.physics_heights==Array(initial_values) and after.fixture_bytes_unchanged,"snapshot":after}

func _serve()->void:
	var root:=await open_scene(FIXTURE)
	if root==null:
		get_tree().quit(1)
		return
	var s:=selection()
	if s.is_empty():
		get_tree().quit(1)
		return
	initial_shape=s.shape
	initial_values=initial_shape.map_data.duplicate()
	history=EditorInterface.get_editor_undo_redo().get_history_undo_redo(EditorInterface.get_editor_undo_redo().get_object_history_id(root))
	baseline=FileAccess.get_file_as_bytes(FIXTURE)
	baseline_other=FileAccess.get_file_as_bytes(OTHER)
	publish(0,snapshot())
	var seq:=1
	var deadline:=Time.get_ticks_msec()+120000
	while Time.get_ticks_msec()<deadline and seq<=24:
		await get_tree().create_timer(0.02).timeout
		if not FileAccess.file_exists(REQ):
			continue
		var raw:=FileAccess.get_file_as_string(REQ)
		DirAccess.remove_absolute(ProjectSettings.globalize_path(REQ))
		var q=JSON.parse_string(raw) if raw.length()<=4096 else null
		if typeof(q)!=TYPE_DICTIONARY or q.get("seq",-1)!=seq:
			get_tree().quit(2)
			return
		var data:Dictionary
		match q.get("op",""):
			"read": data=snapshot() if q.size()==2 else {"ok":false,"reason":"schema"}
			"preflight": data=terrain_request(q,true)
			"apply": data=terrain_request(q,false)
			"undo": data=await undo_request(q)
			"close":
				publish(seq,{"ok":q.size()==2 and unchanged(),"fixture_bytes_unchanged":unchanged()})
				get_tree().quit(0)
				return
			_: data={"ok":false,"reason":"unknown"}
		publish(seq,data)
		seq+=1
	get_tree().quit(4)
