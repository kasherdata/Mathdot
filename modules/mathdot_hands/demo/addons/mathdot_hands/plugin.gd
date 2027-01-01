@tool
extends EditorPlugin
const Baker=preload("res://addons/mathdot_hands/baker.gd")
var panel:VBoxContainer
var profile_path:LineEdit
var frame_path:LineEdit
var output_path:LineEdit
var result:Label
func _enter_tree()->void:
 panel=VBoxContainer.new();panel.name="Grip Baker"
 var title:=Label.new();title.text="Select the MeshInstance3D grip region.";panel.add_child(title)
 profile_path=LineEdit.new();profile_path.placeholder_text="res://authored_profile.tres";panel.add_child(profile_path)
 frame_path=LineEdit.new();frame_path.placeholder_text="Wrist Node3D path from scene root";panel.add_child(frame_path)
 output_path=LineEdit.new();output_path.placeholder_text="res://new_baked_profile.tres";panel.add_child(output_path)
 var button:=Button.new();button.text="Bake grip profile (editor only)";panel.add_child(button);button.pressed.connect(_bake)
 result=Label.new();result.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;panel.add_child(result)
 add_control_to_dock(DOCK_SLOT_RIGHT_UL,panel)
func _exit_tree()->void:
 if panel:remove_control_from_docks(panel);panel.queue_free()
func _bake()->void:
 var selected:=EditorInterface.get_selection().get_selected_nodes()
 var root:=EditorInterface.get_edited_scene_root()
 if selected.size()!=1 or not selected[0] is MeshInstance3D or root==null:result.text="Select one grip-region mesh.";return
 var p:=output_path.text
 if not p.begins_with("res://") or not p.ends_with(".tres") or FileAccess.file_exists(p):result.text="Choose a new res:// .tres destination, never overwrite.";return
 var profile:Resource=ResourceLoader.load(profile_path.text) if ResourceLoader.exists(profile_path.text) else null
 var frame:=root.get_node_or_null(NodePath(frame_path.text)) as Node3D
 var r:=Baker.bake(selected[0],frame,profile)
 if not r.ok:result.text=r.error;return
 var error:=ResourceSaver.save(r.resource,p)
 if error==OK:result.text="Saved baked profile. Inspect contact and clearance before assigning.";EditorInterface.get_resource_filesystem().scan()
 else:result.text="Save failed: %s"%error
