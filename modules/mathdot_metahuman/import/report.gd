@tool
class_name MathdotCharacterReport
extends RefCounted
func read_report(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {"error":"Manifest missing"}
	var data=JSON.parse_string(FileAccess.get_file_as_string(path))
	if not data is Dictionary or data.get("schema")!="mathdot.character.export.v1":
		return {"error":"Unsupported manifest"}
	var records:Array=data.get("records",[])
	var result:Array[String]=[]
	var problems:=0
	for record in records:
		var status:=str(record.get("status","unknown"))
		var source:=str(record.get("source",""))
		var role:=str(record.get("role",""))
		if record.has("file"):
			var rel:=str(record.file.get("path",""))
			if rel.is_absolute_path() or rel.begins_with("res:") or rel.begins_with("user:") or ".." in rel.replace("\\","/").split("/") or ":" in rel or "\\" in rel:
				status="unsafe relative path"
			else:
				var payload:=path.get_base_dir().path_join(rel)
				if not FileAccess.file_exists(payload):
					status="missing file"
				elif FileAccess.get_sha256(payload)!=str(record.file.get("sha256","")):
					status="checksum mismatch"
		if status not in ["exported","copied","not_present"]:
			problems+=1
		result.append(role+" | "+status+" | "+source+" | "+str(record.get("reason",""))+" | "+str(record.get("steps","")))
	return {"records":result,"problems":problems,"complete":false}

# Explicit capture from an existing authored scene. This preserves every current surface override
# and instance transform by source_id; unmapped resources are reported on build.
func capture_designer_overrides(authored: PackedScene) -> Dictionary:
	var result:Dictionary={}
	if authored==null:
		return result
	var root:=authored.instantiate()
	for n in root.get_children():
		if n is MeshInstance3D and n.has_meta("source_id") and n.mesh!=null:
			var surfaces:Dictionary={}
			for i in n.mesh.get_surface_count():
				if n.get_surface_override_material(i)!=null:
					surfaces[i]=n.get_surface_override_material(i)
			result[str(n.get_meta("source_id"))]={"transform":n.transform,"surface_materials":surfaces}
	root.free()
	return result

