extends SceneTree
const SCENE = "res://main.tscn"
const SCRIPT = "res://main.gd"
const RESOURCE = "res://proof.tres"

func _initialize() -> void:
	call_deferred("_validate")

func _validate() -> void:
	var issues: Array = []
	var deps: Array[String] = []
	for raw in ResourceLoader.get_dependencies(SCENE):
		# Native dependency strings may include type or UID plus fallback path.
		var parts = raw.split("::")
		var dep_path := ""
		for p in parts:
			if p.begins_with("res://"):
				dep_path = p
		if dep_path.is_empty() or dep_path not in [SCRIPT,RESOURCE]:
			issues.append({"severity":"error","code":"UNEXPECTED_DEPENDENCY","resource":SCENE})
			continue
		deps.append(dep_path)
		if not ResourceLoader.exists(dep_path):
			issues.append({"severity":"error","code":"MISSING_DEPENDENCY","resource":dep_path})
	deps.sort()
	var expected_deps: Array[String] = [SCRIPT,RESOURCE]
	expected_deps.sort()
	if deps != expected_deps:
		issues.append({"severity":"error","code":"DECLARED_DEPENDENCY_MISMATCH","resource":SCENE})
	var script_ok := false
	var loaded_script = ResourceLoader.load(SCRIPT,"GDScript",ResourceLoader.CACHE_MODE_IGNORE)
	if loaded_script is GDScript and loaded_script.can_instantiate():
		script_ok = true
	else:
		issues.append({"severity":"error","code":"SCRIPT_PARSE_OR_LOAD","resource":SCRIPT})
	var resource_ok := false
	if ResourceLoader.exists(RESOURCE):
		var curve = ResourceLoader.load(RESOURCE,"Curve",ResourceLoader.CACHE_MODE_IGNORE)
		resource_ok = curve is Curve and curve.point_count==2 and is_equal_approx(curve.sample(0.0),0.25) and is_equal_approx(curve.sample(1.0),0.75)
		if not resource_ok:
			issues.append({"severity":"error","code":"RESOURCE_CONTENT","resource":RESOURCE})
	else:
		issues.append({"severity":"error","code":"MISSING_REQUIRED_RESOURCE","resource":RESOURCE})
	var action_ok := InputMap.has_action("fixture_jump")
	if not action_ok:
		issues.append({"severity":"warning","code":"MISSING_INPUT_ACTION","resource":"fixture_jump"})
	var event_ok := false
	if action_ok:
		var events=InputMap.action_get_events("fixture_jump")
		event_ok = events.size()==1 and events[0] is InputEventKey and events[0].physical_keycode==32 and is_equal_approx(InputMap.action_get_deadzone("fixture_jump"),0.5)
		if not event_ok:
			issues.append({"severity":"warning","code":"INPUT_BINDING_MISMATCH","resource":"fixture_jump"})
	var errors:=0
	for issue in issues:
		if issue.severity=="error":
			errors+=1
	var scene_ok := false
	var scene_load_skipped:=errors>0
	if not scene_load_skipped:
		var scene = ResourceLoader.load(SCENE,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE)
		if scene is PackedScene:
			var inst = scene.instantiate()
			if inst != null:
				scene_ok = inst.name=="ValidationFixture" and inst.curve is Curve and inst.get_script() is GDScript
				inst.free()
		if not scene_ok:
			issues.append({"severity":"error","code":"SCENE_LOAD_OR_STRUCTURE","resource":SCENE})
	errors=0
	var warnings:=0
	for issue in issues:
		if issue.severity=="error":
			errors+=1
		else:
			warnings+=1
	var report={"schema":1,"revision":"mathdot-project-validation-v1","dependencies":deps,"script_ok":script_ok,"resource_ok":resource_ok,"input_action_ok":action_ok,"input_binding_ok":event_ok,"scene_ok":scene_ok,"scene_load_skipped":scene_load_skipped,"errors":errors,"warnings":warnings,"issues":issues}
	print("PROJECT_VALIDATION_REPORT=",JSON.stringify(report))
	quit(0 if errors==0 else 2)
