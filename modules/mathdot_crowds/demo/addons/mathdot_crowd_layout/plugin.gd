@tool
extends EditorPlugin
const LAYOUT=preload("res://layout.gd")
var dock:VBoxContainer
var mode:OptionButton
var enabled:CheckButton
var weight:SpinBox
func _enter_tree():
	dock=VBoxContainer.new()
	dock.name="Crowd Layout"
	var label:=Label.new()
	label.text="Select a Crowd Layout. Alt+click places markers on its local Y=0 plane."
	label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	dock.add_child(label)
	mode=OptionButton.new()
	for n in ["Path waypoint","Stall viewing","Conversation","Seat","Density"]:
		mode.add_item(n)
	dock.add_child(mode)
	weight=SpinBox.new();weight.min_value=0;weight.max_value=20;weight.value=1
	dock.add_child(weight)
	enabled=CheckButton.new();enabled.text="Paint";dock.add_child(enabled)
	add_control_to_dock(DOCK_SLOT_RIGHT_UL,dock)
func _exit_tree():
	remove_control_from_docks(dock);dock.queue_free()
func _handles(object:Object)->bool:
	return object is Node3D and object.get_script()==LAYOUT
func _forward_3d_gui_input(camera:Camera3D,event:InputEvent)->int:
	if not enabled.button_pressed or not event is InputEventMouseButton or not event.pressed or event.button_index!=MOUSE_BUTTON_LEFT or not event.alt_pressed:return AFTER_GUI_INPUT_PASS
	var selected:=get_editor_interface().get_selection().get_selected_nodes()
	if selected.size()!=1 or not _handles(selected[0]):return AFTER_GUI_INPUT_PASS
	var node:Node3D=selected[0]
	var a:=node.to_local(camera.project_ray_origin(event.position))
	var b:=node.global_transform.basis.inverse()*camera.project_ray_normal(event.position)
	if absf(b.y)<.00001:return AFTER_GUI_INPUT_PASS
	var t:=-a.y/b.y
	if t<0:return AFTER_GUI_INPUT_PASS
	var p:=a+t*b
	if maxf(absf(p.x),absf(p.z))>node.half_extent:return AFTER_GUI_INPUT_PASS
	var marker:=Marker3D.new()
	marker.name="CrowdMarker"
	marker.position=p
	marker.set_meta("crowd_kind",mode.selected)
	marker.set_meta("crowd_weight",weight.value)
	var ur:=get_undo_redo()
	ur.create_action("Paint crowd marker")
	ur.add_do_method(node,"add_child",marker,true)
	ur.add_do_property(marker,"owner",get_editor_interface().get_edited_scene_root())
	ur.add_undo_method(node,"remove_child",marker)
	ur.add_do_reference(marker)
	ur.commit_action()
	return AFTER_GUI_INPUT_STOP
