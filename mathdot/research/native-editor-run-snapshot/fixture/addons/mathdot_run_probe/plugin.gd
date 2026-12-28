@tool
extends EditorPlugin

var service
var checks := 0
var failed := 0

func _enter_tree() -> void:
	call_deferred("_test")

func expect(condition: bool, text: String) -> void:
	checks += 1
	if not condition:
		failed += 1
		push_error(text)

func capture() -> Dictionary:
	return service.capture()

func ids(snapshot: Dictionary) -> Array:
	var result := []
	for row in snapshot.get("instances", []):
		result.append(row.id)
	return result

func matched_ids(snapshot: Dictionary) -> Array:
	var result := []
	for row in snapshot.get("instances", []):
		if row.debugger_status == "reported_pid_match":
			result.append(row.id)
	return result

func mark(role: String, stage: String) -> bool:
	return FileAccess.file_exists("user://" + role + "_" + stage + ".txt")

func wait_marks(first: String, stage: String, second: String, second_stage: String, limit_ms: int) -> bool:
	var deadline := Time.get_ticks_msec() + limit_ms
	while Time.get_ticks_msec() < deadline:
		if mark(first,stage) and mark(second,second_stage):
			return true
		await get_tree().create_timer(0.1).timeout
	return false

func _test() -> void:
	if not ClassDB.class_exists("MathdotEditorRunSnapshot"):
		push_error("native run observer absent")
		get_tree().quit(1)
		return
	service = ClassDB.instantiate("MathdotEditorRunSnapshot")
	var idle := capture()
	expect(idle.get("ok", false) and idle.get("tracked_launch_count", -1) == 0, "idle snapshot")
	expect(not idle.get("editor_playing", true), "initial idle indicator")
	# This test is intentionally confined to a fresh throwaway project.
	for role in ["short", "long"]:
		for stage in ["started", "finished"]:
			if mark(role,stage):
				push_error("fixture markers already exist; use fresh fixture")
				get_tree().quit(1)
				return
	EditorInterface.open_scene_from_path("res://game.tscn")
	for i in range(20):
		await get_tree().process_frame
	EditorInterface.play_main_scene()
	var observed := {}
	var deadline := Time.get_ticks_msec()+15000
	while Time.get_ticks_msec()<deadline:
		observed = capture()
		if observed.get("ok",false) and observed.get("tracked_launch_count",0)==2:
			break
		await get_tree().create_timer(.1).timeout
	expect(observed.get("ok",false) and observed.get("tracked_launch_count",0)==2, "editor has two tracked launch records")
	var original := ids(observed)
	expect(original.size()==2 and original[0]!=original[1], "distinct opaque identities")
	expect(observed.get("editor_playing",false), "editor playing")
	for row in observed.get("instances",[]):
		expect(row.tracking == "editor_launch_record" and not row.has("pid"), "only advisory tracking, raw process identifier absent")
	var connected := await wait_marks("short","started","long","started",15000)
	expect(connected,"both independent fixture game processes started")
	if connected:
		var active := capture()
		expect(ids(active)==original,"launch identities remain stable")
		expect(matched_ids(active).size()==2,"both fixture debugger sessions connected")
		print("DISPOSABLE_BOTH_STARTED_STATUS=", active)
	var short_completed := await wait_marks("short","finished","long","started",12000)
	expect(short_completed and not mark("long","finished"), "short process completes while long still running")
	var remaining := capture()
	var disconnect_deadline := Time.get_ticks_msec()+3000
	while matched_ids(remaining).size() != 1 and Time.get_ticks_msec() < disconnect_deadline:
		await get_tree().create_timer(.1).timeout
		remaining = capture()
	var kept := ids(remaining)
	expect(remaining.get("ok",false) and not kept.is_empty(), "observer continues while second fixture runs")
	expect(kept.all(func(id): return id in original), "survivor identities not replaced")
	expect(matched_ids(remaining)==[original[1]], "only longer game remains debugger-connected")
	print("DISPOSABLE_AFTER_SHORT_STATUS=", remaining)
	var long_completed := await wait_marks("long","finished","short","finished",15000)
	expect(long_completed,"long fixture independently completes")
	EditorInterface.stop_playing_scene()
	for i in range(10):
		await get_tree().process_frame
	var stopped := capture()
	expect(stopped.get("ok",false) and stopped.get("tracked_launch_count",-1)==0, "stock stop clears launch records")
	expect(not stopped.get("editor_playing",true), "stock stop clears editor playing")
	# Relaunch through the same editor, with new run identities, using only fixed fixture paths.
	for role in ["short", "long"]:
		for stage in ["started", "finished"]:
			var marker := ProjectSettings.globalize_path("user://" + role + "_" + stage + ".txt")
			if FileAccess.file_exists(marker):
				DirAccess.remove_absolute(marker)
	EditorInterface.play_main_scene()
	var again := {}
	var again_deadline := Time.get_ticks_msec()+15000
	while Time.get_ticks_msec()<again_deadline:
		again=capture()
		if again.get("ok",false) and again.get("tracked_launch_count",0)==2:
			break
		await get_tree().create_timer(.1).timeout
	var new_ids := ids(again)
	expect(new_ids.size()==2 and new_ids[0]!=new_ids[1], "relaunch has two distinct IDs")
	expect(new_ids.all(func(id): return not id in original), "relaunch IDs never reused")
	expect(again.get("epoch","") == idle.get("epoch",""), "observer session remains stable across relaunch")
	expect(await wait_marks("short","started","long","started",15000), "relaunch actually started both games")
	EditorInterface.stop_playing_scene()
	for i in range(10):
		await get_tree().process_frame
	expect(capture().get("tracked_launch_count",-1)==0, "second stock stop clears records")
	print("NATIVE_EDITOR_RUN_CHECKS=", checks, " FAILED=", failed)
	get_tree().quit(0 if failed==0 else 1)
