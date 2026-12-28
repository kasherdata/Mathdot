@tool
extends RefCounted
const MODEL := "res://generated_triangle.gltf"
const IMPORT_ID := "import_grid"
var fs: EditorFileSystem
var svc
var import_state := "idle"
var generation := 0
var starts := 0
var finishes := 0
var blocked_import := 0
var blocked_actual := 0
var blocked_game := 0
var apply_attempts := 0
var dispatching := false
var fatal_error := false
var jobs: Array[Dictionary] = []

func _init(p_fs: EditorFileSystem, p_svc) -> void:
	fs=p_fs
	svc=p_svc

func begin_import() -> bool:
	if import_state!="idle" or fs.is_scanning() or fs.is_importing() or FileAccess.file_exists(MODEL) or FileAccess.file_exists(MODEL+".import"):
		return false
	import_state="pending"
	return true

func note_start(paths: PackedStringArray) -> void:
	if MODEL in paths and import_state in ["pending","importing","verifying"]:
		starts+=1
		import_state="importing"

func note_finish(paths: PackedStringArray) -> void:
	if MODEL in paths and import_state=="importing":
		finishes+=1
		import_state="verifying"

func complete_import(verified: bool) -> bool:
	if fs.is_scanning() or fs.is_importing():
		return false
	if not verified or import_state!="verifying" or starts<1 or finishes!=starts:
		import_state="failed"
		return false
	generation+=1
	import_state="ready"
	return true

func enqueue_pair(token: String, node_id: String) -> bool:
	if import_state!="importing" or not jobs.is_empty() or token.is_empty() or not node_id.is_valid_int() or node_id.to_int()<=0:
		return false
	for i in range(2):
		jobs.append({"id":"move_first" if i==0 else "move_stale", "status":"queued", "token":token, "expected_generation":generation+1, "ops":[{"id":node_id,"expected":Vector2(1,2),"position":Vector2(12,13) if i==0 else Vector2(20,21)}]})
	return true

func pump() -> void:
	if dispatching:
		return
	for job in jobs:
		if job.status!="queued":
			continue
		if fs.is_scanning() or fs.is_importing():
			blocked_actual+=1
			blocked_import+=1
			return
		if import_state=="failed" or fatal_error:
			job.status="blocked_failed"
			continue
		if import_state!="ready":
			blocked_import+=1
			return
		if EditorInterface.is_playing_scene():
			blocked_game+=1
			return
		if job.expected_generation!=generation:
			job.status="stale"
			continue
		dispatching=true
		var current: Dictionary=svc.capture()
		if not current.get("ok",false) or current.get("token","")!=job.token:
			job.status="stale"
			dispatching=false
			return
		apply_attempts+=1
		var result: Dictionary=svc.apply(job.token,job.ops)
		if result.get("ok",false) and result.get("committed",false) and not result.get("saved",false) and result.get("edited_count",0)==1:
			job.status="done"
		elif result.get("committed",false) or result.get("saved",false):
			job.status="unexpected_commit"
			fatal_error=true
		else:
			job.status="refused"
		dispatching=false
		return

func status() -> Dictionary:
	var public_jobs: Array[Dictionary]=[]
	for job in jobs:
		public_jobs.append({"id":job.id,"status":job.status,"expected_generation":job.expected_generation})
	return {"import":{"id":IMPORT_ID,"status":import_state,"generation":generation,"starts":starts,"finishes":finishes},"jobs":public_jobs,"blocked_import":blocked_import,"blocked_actual":blocked_actual,"blocked_game":blocked_game,"apply_attempts":apply_attempts,"fatal_error":fatal_error}
