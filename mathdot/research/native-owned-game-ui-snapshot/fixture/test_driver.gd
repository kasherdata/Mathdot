extends Node
enum Action { IDLE, LEFT, RIGHT }
var game: Node
const PLAN = [{"action":Action.RIGHT,"ticks":30},{"action":Action.LEFT,"ticks":5},{"action":Action.IDLE,"ticks":4}]
var session: String
var tick := 0
var plan_index := 0
var ticks_left := 0
var current_action := Action.IDLE
var observations: Array[Dictionary] = []
var failures: Array[String] = []
var checks := 0
var done := false
var active_plan: Array = PLAN.duplicate(true)
var dynamic_plan := false
var assert_pickup := false
func validate_plan(plan: Array) -> bool:
	if plan.is_empty() or plan.size()>8:
		return false
	var total:=0
	for row in plan:
		if typeof(row)!=TYPE_DICTIONARY or row.size()!=2 or not row.has("action") or not row.has("ticks"):
			return false
		if typeof(row.action)!=TYPE_INT or typeof(row.ticks)!=TYPE_INT:
			return false
		if row.action<Action.IDLE or row.action>Action.RIGHT or row.ticks<1 or row.ticks>120:
			return false
		total+=row.ticks
	return total<=240
func expect(ok: bool, label: String) -> void:
	checks+=1
	if not ok:
		failures.append(label)
func _ready() -> void:
	session=Crypto.new().generate_random_bytes(16).hex_encode()
	expect(session.length()==32,"runtime_session")
	expect(validate_plan(PLAN),"typed_plan_valid")
	expect(not validate_plan([{"action":7,"ticks":1}]),"unknown_action_rejected")
	expect(not validate_plan([{"action":Action.LEFT,"ticks":0}]),"zero_ticks_rejected")
	expect(not validate_plan([{"action":Action.LEFT,"ticks":1,"method":"extra"}]),"unknown_field_rejected")
	if "--fixture-plan" in OS.get_cmdline_user_args():
		var plan_file := FileAccess.open("res://.godot/mathdot_test_plan.json",FileAccess.READ)
		if plan_file == null or plan_file.get_length()>16384:
			_invalid_plan()
			return
		var raw: Variant=JSON.parse_string(plan_file.get_as_text())
		plan_file.close()
		if typeof(raw)!=TYPE_DICTIONARY or raw.size()!=3 or raw.get("schema")!=1 or typeof(raw.get("steps"))!=TYPE_ARRAY or typeof(raw.get("assert_pickup"))!=TYPE_BOOL:
			_invalid_plan()
			return
		var steps: Array=[]
		for step in raw.steps:
			# JSON numbers enter Godot as floats. Refuse nonintegral values before conversion.
			if typeof(step)!=TYPE_DICTIONARY or step.size()!=2 or not step.has("action") or not step.has("ticks"):
				_invalid_plan()
				return
			if typeof(step.action) not in [TYPE_INT,TYPE_FLOAT] or typeof(step.ticks) not in [TYPE_INT,TYPE_FLOAT]:
				_invalid_plan()
				return
			if not is_finite(step.action) or not is_finite(step.ticks) or step.action<0 or step.action>2 or step.ticks<1 or step.ticks>120 or step.action!=floorf(step.action) or step.ticks!=floorf(step.ticks):
				_invalid_plan()
				return
			steps.append({"action":int(step.action),"ticks":int(step.ticks)})
		if not validate_plan(steps):
			_invalid_plan()
			return
		active_plan=steps
		dynamic_plan=true
		assert_pickup=raw.assert_pickup
func _invalid_plan() -> void:
	done=true
	issue(Action.IDLE)
	print("NATIVE_TOY_RESULT=",JSON.stringify({"session":session,"checks":checks,"failures":["invalid_plan"],"observations":[]}))
	get_tree().quit(2)
func issue(action: int) -> void:
	Input.action_release("fixture_left")
	Input.action_release("fixture_right")
	if action==Action.LEFT:
		Input.action_press("fixture_left")
	elif action==Action.RIGHT:
		Input.action_press("fixture_right")
func record() -> void:
	var row: Dictionary=game.observe_test()
	row["session"]=session
	row["tick"]=tick
	row["action"]=current_action
	observations.append(row)
func _physics_process(_delta: float) -> void:
	if done:
		return
	if ticks_left==0:
		if tick>0:
			record()
		if plan_index==active_plan.size():
			finish()
			return
		var step: Dictionary=active_plan[plan_index]
		current_action=step.action
		ticks_left=step.ticks
		plan_index+=1
		issue(current_action)
	ticks_left-=1
	tick+=1
func finish() -> void:
	done=true
	issue(Action.IDLE)
	if dynamic_plan:
		expect(observations.size()==active_plan.size(),"all_requested_observations")
		var cumulative:=0
		var valid:=true
		for i in range(mini(observations.size(),active_plan.size())):
			cumulative+=active_plan[i].ticks
			valid=valid and observations[i].tick==cumulative and observations[i].action==active_plan[i].action and observations[i].session==session
		expect(valid,"typed_action_order_and_runtime_identity")
		if assert_pickup:
			expect(not observations.is_empty() and observations.back().score==1,"pickup_reachable_once")
		game.finish_test({"session":session,"checks":checks,"failures":failures,"observations":observations})
		return
	expect(observations.size()==3,"three_observations")
	if observations.size()==3:
		var a=observations[0]
		var b=observations[1]
		var c=observations[2]
		expect(a.tick==30 and b.tick==35 and c.tick==39,"fixed_ticks")
		expect(a.action==Action.RIGHT and b.action==Action.LEFT and c.action==Action.IDLE,"action_order")
		expect(a.session==session and b.session==session and c.session==session,"stable_runtime_identity")
		expect(a.x>31.0 and a.x<35.0 and a.wall_contacts>0,"native_wall_collision")
		expect(absf((a.x-b.x)-10.0)<0.1,"native_left_movement")
		expect(absf(c.x-b.x)<0.001,"native_idle")
		expect(absf(a.y)<0.001 and absf(b.y)<0.001 and absf(c.y)<0.001,"native_axis_constraint")
		expect(a.score==1 and b.score==1 and c.score==1,"pickup_reachable_once")
	game.finish_test({"session":session,"checks":checks,"failures":failures,"observations":observations})
