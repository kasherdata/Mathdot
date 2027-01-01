@tool
extends EditorPlugin
const COUNT := 256
const BYTES := 256 * 1024
var expected := {}
var callbacks := {}
var refs: Array[WeakRef] = []
var failures := 0
var enqueueing := false

func _enter_tree() -> void:
	call_deferred("_run")

func _on_preview(path: String, full: Texture2D, small: Texture2D, token: Variant) -> void:
	if enqueueing or not expected.has(token) or expected[token] != path or full != null or small != null:
		failures += 1
	callbacks[token] = int(callbacks.get(token, 0)) + 1
	if callbacks[token] != 1:
		failures += 1

func _run() -> void:
	if DisplayServer.get_name() != "headless":
		push_error("Require --headless for this regression")
		get_tree().quit(2)
		return
	var preview := EditorInterface.get_resource_previewer()
	print("PREVIEW_READY ", Time.get_ticks_usec(), " memory=", OS.get_static_memory_usage())
	await get_tree().create_timer(1.0).timeout
	enqueueing = true
	var token := 0
	for i in range(COUNT):
		var resource := Resource.new()
		var payload := PackedByteArray()
		payload.resize(BYTES)
		payload.fill(i % 251 + 1)
		resource.set_meta("payload", payload)
		var path := "ID:" + str(resource.get_instance_id())
		refs.append(weakref(resource))
		for repeat in range(2):
			expected[token] = path
			preview.queue_edited_resource_preview(resource, self, "_on_preview", token)
			token += 1
		resource = null
	for path in ["res://asset.tres", "res://asset.tres", "res://does_not_exist.tres"]:
		expected[token] = path
		preview.queue_resource_preview(path, self, "_on_preview", token)
		token += 1
	enqueueing = false
	print("PREVIEW_QUEUED ", token, " memory=", OS.get_static_memory_usage())
	await get_tree().create_timer(2.0).timeout
	var retained := 0
	for reference in refs:
		if reference.get_ref() != null:
			retained += 1
	for id in expected:
		if int(callbacks.get(id, 0)) != 1:
			failures += 1
	if retained > 0:
		failures += retained
	print("PREVIEW_RESULT callbacks=", callbacks.size(), " expected=", expected.size(), " retained=", retained, " failures=", failures, " memory=", OS.get_static_memory_usage())
	get_tree().quit(0 if failures == 0 else 1)
