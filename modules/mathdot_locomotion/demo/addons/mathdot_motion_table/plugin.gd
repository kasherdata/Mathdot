@tool
extends EditorPlugin
const Baker=preload("res://motion_baker.gd")
var box:VBoxContainer
var fields:Dictionary={}
var specs:TextEdit
var result:Label
func _enter_tree()->void:
 box=VBoxContainer.new()
 box.name="Motion Match Table"
 var title:=Label.new();title.text="Bake motion feature table from ordinary clips";box.add_child(title)
 for pair in [["Skeleton path","Skeleton"],["Player path","Player"],["Pelvis","pelvis"],["Left foot","foot_l"],["Right foot","foot_r"],["Sample Hz","30"],["Output resource","res://motion_match_table.tres"]]:
  var label:=Label.new();label.text=pair[0];box.add_child(label)
  var field:=LineEdit.new();field.text=pair[1];box.add_child(field);fields[pair[0]]=field
 var instructions:=Label.new()
 instructions.text="CSV per clip: name, local velocity X,Z, eligible Y/N, protected Y/N, in-place Y/N"
 instructions.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
 box.add_child(instructions)
 specs=TextEdit.new()
 specs.custom_minimum_size=Vector2(200,130)
 specs.text="idle,0,0,Y,N,Y\nwalk,0,-1.3,Y,N,Y\nrun,0,-2.7,Y,N,Y\nsprint,0,-4.6,Y,N,Y\nattack,0,0,N,Y,Y"
 box.add_child(specs)
 var button:=Button.new();button.text="Bake and save new table";box.add_child(button);button.pressed.connect(bake)
 result=Label.new();result.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;box.add_child(result)
 add_control_to_dock(DOCK_SLOT_RIGHT_BL,box)
func _exit_tree()->void:
 if is_instance_valid(box):remove_control_from_docks(box);box.free()
func value(label:String)->String:return fields[label].text
func bake()->void:
 var scene:=EditorInterface.get_edited_scene_root()
 if scene==null:result.text="Open a rig scene.";return
 var sk:=scene.get_node_or_null(NodePath(value("Skeleton path"))) as Skeleton3D
 var player:=scene.get_node_or_null(NodePath(value("Player path"))) as AnimationPlayer
 var output:=value("Output resource")
 if sk==null or player==null or not output.begins_with("res://") or not output.ends_with(".tres") or FileAccess.file_exists(output) or ResourceLoader.exists(output):
  result.text="Check scene paths and choose a new .tres (existing resources not overwritten).";return
 if not value("Sample Hz").is_valid_float():result.text="Enter valid sample rate.";return
 var rows:Array[Dictionary]=[]
 for line in specs.text.split("\n",false):
  var fields_value:=line.split(",")
  if fields_value.size()!=6:result.text="Each clip needs six CSV columns.";return
  for i in fields_value.size():fields_value[i]=fields_value[i].strip_edges()
  if not player.has_animation(fields_value[0]) or not fields_value[1].is_valid_float() or not fields_value[2].is_valid_float():result.text="Unknown clip or invalid velocity: "+fields_value[0];return
  if fields_value[3] not in ["Y","N"] or fields_value[4] not in ["Y","N"] or fields_value[5] not in ["Y","N"]:result.text="Use Y or N for marker columns.";return
  rows.append({"name":fields_value[0],"animation":player.get_animation(fields_value[0]),"nominal_velocity":Vector3(fields_value[1].to_float(),0,fields_value[2].to_float()),"eligible":fields_value[3]=="Y","protected":fields_value[4]=="Y","in_place":fields_value[5]=="Y"})
 var anim_root:=player.get_node_or_null(player.root_node)
 if anim_root==null:result.text="Invalid animation evaluation root.";return
 var table:=Baker.bake(sk,rows,str(anim_root.get_path_to(sk)),PackedStringArray([value("Pelvis"),value("Left foot"),value("Right foot")]),value("Sample Hz").to_float())
 if table==null:result.text="Bake refused; check bounds, tracks and rig.";return
 var status:=ResourceSaver.save(table,output)
 result.text="Saved %d rows. Inspect and tune the features/contact masks before gameplay."%table.row_count() if status==OK else "Save failed: "+error_string(status)

