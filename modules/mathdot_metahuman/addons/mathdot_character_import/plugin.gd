@tool
extends EditorPlugin
const Report=preload("../../import/report.gd")
const Assembler=preload("../../import/assemble_scene.gd")
var panel: VBoxContainer
var manifest: LineEdit
var configuration: LineEdit
var result: TextEdit

func _enter_tree():
	panel=VBoxContainer.new()
	panel.name="Character Import"
	manifest=LineEdit.new()
	manifest.placeholder_text="res://exports/manifest.json"
	configuration=LineEdit.new()
	configuration.placeholder_text="res://character_import_config.json"
	var inspect_button:=Button.new()
	inspect_button.text="Review export manifest"
	inspect_button.pressed.connect(_inspect_manifest)
	var build_button:=Button.new()
	build_button.text="Build new character scene"
	build_button.pressed.connect(_build_character)
	result=TextEdit.new()
	result.editable=false
	result.custom_minimum_size=Vector2(240,400)
	for node in [manifest,inspect_button,configuration,build_button,result]:
		panel.add_child(node)
	add_control_to_dock(DOCK_SLOT_RIGHT_UL,panel)

func _exit_tree():
	if is_instance_valid(panel):
		remove_control_from_docks(panel)
		panel.free()

func _inspect_manifest():
	var data=Report.new().read_report(manifest.text)
	if data.has("error"):
		result.text=data.error
		return
	result.text="Unresolved records: "+str(data.problems)+"\n"+"\n".join(data.records)

func _build_character():
	if not FileAccess.file_exists(configuration.text):
		result.text="Configuration missing"
		return
	var cfg=JSON.parse_string(FileAccess.get_file_as_string(configuration.text))
	if not cfg is Dictionary:
		result.text="Invalid configuration"
		return
	var path:=str(cfg.get("output",""))
	if not path.begins_with("res://") or path.get_extension()!="tscn" or ".." in path.split("/") or FileAccess.file_exists(path):
		result.text="Choose a new res:// .tscn output; no overwrite"
		return
	var parts:Array=[]
	for part in cfg.get("parts",[]):
		var resource=load(str(part.get("scene","")))
		if not resource is PackedScene:
			result.text="Missing imported part scene"
			return
		parts.append({"scene":resource,"id":part.get("id",""),"skeleton_path":part.get("skeleton_path","")})
	var overrides:Dictionary={}
	if cfg.has("authored_previous_scene"):
		var prior=load(cfg.authored_previous_scene)
		if not prior is PackedScene:
			result.text="Previous designer scene missing"
			return
		overrides=Report.new().capture_designer_overrides(prior)
	var importer=Assembler.new()
	var output=importer.build(parts,cfg.get("aliases",{}),overrides)
	if output.is_empty():
		result.text=importer.last_error
		return
	var packed:=PackedScene.new()
	var ok:=packed.pack(output.root)
	if ok==OK:
		ok=ResourceSaver.save(packed,path)
	output.root.free()
	result.text=("Saved "+path if ok==OK else "Save failed "+str(ok))+"\n"+"\n".join(output.report)

