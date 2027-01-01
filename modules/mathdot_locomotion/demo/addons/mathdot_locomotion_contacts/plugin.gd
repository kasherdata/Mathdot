@tool
extends EditorPlugin
const Baker=preload("res://contact_baker.gd")
var box:VBoxContainer
var fields:Dictionary={}
var result:Label
func _enter_tree()->void:
 box=VBoxContainer.new()
 box.name="Foot Contacts"
 var title:=Label.new()
 title.text="Bake visual foot contacts from animation"
 box.add_child(title)
 for pair in [["Skeleton path","Skeleton"],["Player path","Player"],["Clip","walk"],["Left foot","foot_l"],["Right foot","foot_r"],["Nominal m/s","1.3"],["Output res path","res://walk_foot_contacts.tres"]]:
  var label:=Label.new()
  label.text=pair[0]
  box.add_child(label)
  var field:=LineEdit.new()
  field.text=pair[1]
  box.add_child(field)
  fields[pair[0]]=field
 var button:=Button.new()
 button.text="Bake and save contacts"
 box.add_child(button)
 button.pressed.connect(bake)
 result=Label.new()
 result.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
 box.add_child(result)
 add_control_to_dock(DOCK_SLOT_RIGHT_BL,box)
func _exit_tree()->void:
 if is_instance_valid(box):
  remove_control_from_docks(box)
  box.free()
func value(label:String)->String:return fields[label].text
func bake()->void:
 var scene:=EditorInterface.get_edited_scene_root()
 if scene==null:
  result.text="Open the edited scene first."
  return
 var sk:=scene.get_node_or_null(NodePath(value("Skeleton path"))) as Skeleton3D
 var player:=scene.get_node_or_null(NodePath(value("Player path"))) as AnimationPlayer
 if sk==null or player==null or not player.has_animation(value("Clip")):
  result.text="Paths must be relative to scene root; clip must exist."
  return
 var anim_root:=player.get_node_or_null(player.root_node)
 var destination:=value("Output res path")
 if anim_root==null or not destination.begins_with("res://") or not destination.ends_with(".tres") or ResourceLoader.exists(destination) or FileAccess.file_exists(destination):
  result.text="Choose a new .tres project path (existing data not overwritten)."
  return
 if not value("Nominal m/s").is_valid_float():
  result.text="Enter a valid nominal speed."
  return
 var metadata:=Baker.bake(sk,player.get_animation(value("Clip")),str(anim_root.get_path_to(sk)),PackedStringArray([value("Left foot"),value("Right foot")]),value("Nominal m/s").to_float())
 if metadata==null:
  result.text="Contact extraction refused; check rig and metadata."
  return
 var status:=ResourceSaver.save(metadata,destination)
 var counts:=Vector2i.ZERO
 for mask in metadata.flags:
  if mask&1:counts.x+=1
  if mask&2:counts.y+=1
 result.text="Saved %s — L/R %s / %d samples; inspect and tune before using."%[destination,str(counts),metadata.flags.size()] if status==OK else "Save failed: "+error_string(status)

