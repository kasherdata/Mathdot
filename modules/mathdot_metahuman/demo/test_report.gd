extends SceneTree
const Report=preload("../import/report.gd")
func _initialize():
	var p="user://mathdot_character_report_fixture.json"
	var payload="user://mathdot_character_report_payload.bin"
	var f=FileAccess.open(payload,FileAccess.WRITE)
	f.store_string("original synthetic payload")
	f.close()
	f=FileAccess.open(p,FileAccess.WRITE)
	f.store_string(JSON.stringify({"schema":"mathdot.character.export.v1","records":[
		{"role":"head","status":"exported","file":{"path":"mathdot_character_report_payload.bin","sha256":FileAccess.get_sha256(payload)}},
		{"role":"body","status":"exported","file":{"path":"missing.bin","sha256":""}},
		{"role":"dna","status":"manual","reason":"missing"},
		{"role":"hair","status":"exported","file":{"path":"../other","sha256":""}}]}))
	f.close()
	var r=Report.new().read_report(p)
	var ok=r.problems==3 and r.records.size()==4 and not r.complete
	print("REPORT checks=",3," ok=",ok)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(p))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(payload))
	quit(0 if ok else 1)

