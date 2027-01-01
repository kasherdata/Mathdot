extends SceneTree
## Headless GDScript API and resource round-trip check. Also a red test of
## official Godot without the opt-in properties.

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	if not ClassDB.class_has_method("BaseMaterial3D", "set_metallic_f82_color"):
		push_error("Missing opt-in F82 material API (expected on official Godot)")
		quit(2)
		return
	var assertions := 0
	for material: BaseMaterial3D in [StandardMaterial3D.new(), ORMMaterial3D.new()]:
		if material.get("metallic_f82_enabled") != false:
			_fail("Existing material should start disabled")
			return
		assertions += 1
		material.set("metallic_f82_color", Color(-0.2, 0.4, 1.2, 0.3))
		if not Color(material.get("metallic_f82_color")).is_equal_approx(Color(0.0, 0.4, 1.0, 1.0)):
			_fail("Color must clamp RGB and discard alpha")
			return
		assertions += 1
		material.set("metallic_f82_enabled", true)
		if material.get("metallic_f82_enabled") != true:
			_fail("Opt-in property must be writable")
			return
		assertions += 1
		var path := "user://f82_api_" + material.get_class() + ".tres"
		if ResourceSaver.save(material, path) != OK:
			_fail("Failed to save material")
			return
		assertions += 1
		var loaded := ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE) as BaseMaterial3D
		if loaded == null or loaded.get("metallic_f82_enabled") != true or not Color(loaded.get("metallic_f82_color")).is_equal_approx(Color(0.0, 0.4, 1.0, 1.0)):
			_fail("Opt-in and edge color must survive resource round-trip")
			return
		assertions += 1
	print("PASS: ", assertions, " public GDScript material API assertions")
	quit(0)

func _fail(message: String) -> void:
	push_error(message)
	quit(1)
