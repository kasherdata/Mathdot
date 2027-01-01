@tool
extends EditorPlugin
const BAKE=preload("res://bake_voice.gd")
var dock:VBoxContainer
var source:LineEdit
var cues:LineEdit
var dest:LineEdit
var status:Label
func _enter_tree():
 dock=VBoxContainer.new();dock.name="Living Faces Bake"
 source=LineEdit.new();source.placeholder_text="res://voice.wav";dock.add_child(source)
 cues=LineEdit.new();cues.placeholder_text="Optional res://timed_cues.json";dock.add_child(cues)
 dest=LineEdit.new();dest.placeholder_text="New res://voice_bake.json";dock.add_child(dest)
 var button=Button.new();button.text="Bake voice (editor only)";dock.add_child(button);button.pressed.connect(bake)
 status=Label.new();status.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;dock.add_child(status)
 add_control_to_dock(DOCK_SLOT_RIGHT_UL,dock)
func _exit_tree():
 if dock:remove_control_from_docks(dock);dock.queue_free()
func bake():
 var wav=load(source.text) as AudioStreamWAV
 var rows=[]
 if not cues.text.is_empty():
  var j=JSON.parse_string(FileAccess.get_file_as_string(cues.text))
  if not j is Dictionary:status.text="Invalid timed cue JSON";return
  if j.has("mouthCues"):
   var converted=BAKE.import_rhubarb(j)
   if not converted.ok:status.text=converted.error;return
   rows=converted.cues
  elif j.get("cues",null) is Array:rows=j.cues
  else:status.text="Missing cues or mouthCues";return
 var result=BAKE.bake(wav,rows)
 if not result.ok:status.text=result.error;return
 if BAKE.save_bake(dest.text,result):
  status.text="Saved "+result.mode;get_editor_interface().get_resource_filesystem().scan()
 else:status.text="Output must be a new res:// JSON path."
