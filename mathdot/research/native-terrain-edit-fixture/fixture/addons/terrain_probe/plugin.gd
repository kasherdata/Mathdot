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
	call_deferred("_test")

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

func apply(token: int, ops: Array) -> Dictionary:
	var s := selection()
	if sealed or s.is_empty() or prior.is_empty() or token != revision or prior != s.projection:
		return {"ok":false,"reason":"stale or ineligible"}
	if ops.is_empty() or ops.size() > 4:
		return {"ok":false,"reason":"batch bound"}
	var values: PackedFloat32Array = s.projection.data.duplicate()
	var seen := {}
	for op in ops:
		if not op is Dictionary or op.size() != 4:
			return {"ok":false,"reason":"schema"}
		if not op.has_all(["x","z","expected","height"]) or typeof(op.x)!=TYPE_INT or typeof(op.z)!=TYPE_INT or typeof(op.height)!=TYPE_FLOAT or typeof(op.expected)!=TYPE_FLOAT:
			return {"ok":false,"reason":"field types"}
		if op.x<0 or op.x>=4 or op.z<0 or op.z>=3 or not is_finite(op.height) or absf(op.height)>4.0:
			return {"ok":false,"reason":"cell range"}
		var i: int = op.z*4+op.x
		if seen.has(i) or op.expected != values[i]:
			return {"ok":false,"reason":"duplicate/stale cell"}
		seen[i] = true
		var q := PackedFloat32Array([op.height])[0]
		if q == values[i]:
			return {"ok":false,"reason":"no change"}
		values[i] = q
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
	return {"ok":ok,"committed":true,"saved":false,"sealed":sealed}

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

func finish() -> void:
	print("NATIVE_TERRAIN_CHECKS=",checks," FAILED=",failures)
	get_tree().quit(0 if failures == 0 else 1)

func _test() -> void:
	var root := await open_scene(FIXTURE)
	if root == null:
		expect(false,"open fixture")
		finish()
		return
	var target: CollisionShape3D = root.get_node("Target/Grid")
	var control: CollisionShape3D = root.get_node("Control/Grid")
	var original := target.shape as HeightMapShape3D
	var initial := original.map_data
	var bytes := FileAccess.get_file_as_bytes(FIXTURE)
	var other_bytes := FileAccess.get_file_as_bytes(OTHER)
	var mgr := EditorInterface.get_editor_undo_redo()
	var history := mgr.get_history_undo_redo(mgr.get_object_history_id(root))
	var s := capture()
	expect(s.ok and history != null,"capture native shape")
	if not s.ok or history == null:
		finish()
		return
	expect(target.shape == control.shape,"original shared shape")
	expect(s.data == initial,"snapshot values")
	expect(capture().revision==s.revision,"stable revision")
	var version := history.get_version()
	var count := history.get_history_count()
	var valid := {"x":1,"z":1,"expected":0.25,"height":1.25}
	var second := {"x":2,"z":1,"expected":0.5,"height":-0.5}
	expect(not apply(s.revision,[valid,{"x":4,"z":1,"expected":0.0,"height":1.0}]).ok,"bad second cell")
	expect(not apply(s.revision,[valid,valid]).ok,"duplicate cell")
	expect(not apply(s.revision,[{"x":1,"z":1,"expected":0.25,"height":NAN}]).ok,"NaN")
	expect(not apply(s.revision,[{"x":1,"z":1,"expected":0.25,"height":1}]).ok,"integer height")
	expect(not apply(s.revision,[{"x":1,"z":1,"expected":0.0,"height":1.0}]).ok,"bad cell precondition")
	expect(not apply(s.revision,[{"x":1,"z":1,"expected":0.25,"height":5.0}]).ok,"height bound")
	expect(target.shape==original and original.map_data==initial,"invalid batch no mutation")
	expect(history.get_version()==version and history.get_history_count()==count,"invalid batch no history")
	var res := apply(s.revision,[valid,second])
	expect(res.ok and res.committed and not res.saved,"native commit")
	if not res.ok:
		print(res)
		finish()
		return
	var changed := target.shape as HeightMapShape3D
	var expected := initial.duplicate()
	expected[5]=1.25
	expected[6]=-0.5
	expect(changed != original and changed.resource_path.is_empty(),"copy on write detached")
	expect(changed.map_data==expected and changed.map_width==4 and changed.map_depth==3,"native map geometry exact")
	var native_data = PhysicsServer3D.shape_get_data(changed.get_rid())
	print("PHYSICS_NATIVE_DATA=",native_data)
	expect(native_data is Dictionary and native_data.get("heights",PackedFloat32Array())==expected and native_data.get("width",0)==4 and native_data.get("depth",0)==3 and native_data.get("min_height")==-0.5 and native_data.get("max_height")==1.25,"physics server height data exact")
	expect(control.shape==original and original.map_data==initial,"control untouched")
	expect(history.get_version()==version+1 and history.get_history_count()==count+1,"one native undo action")
	expect(not apply(s.revision,[valid]).ok,"old revision refused")
	var before_undo := capture()
	await shortcut("ui_undo")
	expect(target.shape==original and control.shape==original,"stock undo restores alias")
	await shortcut("ui_redo")
	expect(target.shape==changed and changed.map_data==expected and control.shape==original,"stock redo exact reference")
	expect(not apply(before_undo.revision,[{"x":0,"z":0,"expected":0.0,"height":0.5}]).ok,"undo/redo invalidates prior token even on identical projection")
	s=capture()
	var altered := changed.map_data
	altered[0]=0.5
	changed.map_data=altered
	expect(not apply(s.revision,[{"x":0,"z":0,"expected":0.0,"height":1.0}]).ok,"direct intervening change refused")
	changed.map_data=expected
	s=capture()
	await open_scene(OTHER)
	expect(not capture().ok,"wrong scene refuses capture")
	expect(not apply(s.revision,[valid]).ok,"wrong scene refuses write")
	expect(FileAccess.get_file_as_bytes(FIXTURE)==bytes and FileAccess.get_file_as_bytes(OTHER)==other_bytes,"scene bytes untouched")
	finish()
