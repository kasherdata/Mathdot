@tool
extends EditorPlugin

# Fixed synthetic owner-project transcript. TextEdit has no BBCode or event dispatch.
const TRANSCRIPT := "res://owner_transcript.txt"
const MAX_BYTES := 65536
var panel: TextEdit
var checks := 0
var failures: Array[String] = []

func _enter_tree() -> void:
	call_deferred("_load_view")

func _exit_tree() -> void:
	if is_instance_valid(panel):
		remove_control_from_bottom_panel(panel)
		panel.queue_free()
		panel = null

func expect(ok: bool, label: String) -> bool:
	checks += 1
	if not ok:
		failures.append(label)
	return ok

func report(enabled: bool, value: String, sha: String, test: bool) -> void:
	if test:
		print("OWNED_CHAT_EDITOR_VIEW=" + JSON.stringify({"enabled": enabled, "checks": checks, "failures": failures, "panel": is_instance_valid(panel), "text": value, "sha256": sha}))
		get_tree().quit(0 if failures.is_empty() else 1)

func _load_view() -> void:
	var test: bool = ProjectSettings.get_setting("mathdot/chat_fixture/test", false) == true
	var enabled = ProjectSettings.get_setting("mathdot/chat_fixture/enabled", false)
	if enabled != true:
		expect(panel == null, "disabled has no owner panel")
		report(false, "", "", test)
		return
	var expected = ProjectSettings.get_setting("mathdot/chat_fixture/transcript_sha256", "")
	if not expect(typeof(expected) == TYPE_STRING and expected.length() == 64, "trusted transcript digest"):
		report(true, "", "", test)
		return
	var f := FileAccess.open(TRANSCRIPT, FileAccess.READ)
	if not expect(f != null, "fixed transcript available"):
		report(true, "", "", test)
		return
	if not expect(f.get_length() > 0 and f.get_length() <= MAX_BYTES, "bounded transcript"):
		f.close()
		report(true, "", "", test)
		return
	var value := f.get_as_text()
	f.close()
	var sha := value.sha256_text()
	if not expect(sha == expected and FileAccess.get_sha256(TRANSCRIPT) == expected, "verified exact owner snapshot"):
		report(true, "", sha, test)
		return
	panel = TextEdit.new()
	panel.name = "MathdotOwnedChatTranscript"
	panel.editable = false
	panel.text = value
	panel.custom_minimum_size = Vector2(320, 120)
	add_control_to_bottom_panel(panel, "Owned Agent Chat (read only)")
	if DisplayServer.get_name() != "headless":
		make_bottom_panel_item_visible(panel)
	await get_tree().process_frame
	expect(is_instance_valid(panel) and panel.is_inside_tree(), "native owner editor control attached")
	expect(not panel.editable, "read only control")
	expect(panel.text == value and panel.text.sha256_text() == expected, "native control displays exact transcript")
	report(true, panel.text, sha, test)
