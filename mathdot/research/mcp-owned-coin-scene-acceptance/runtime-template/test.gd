extends SceneTree
const CONTROLLER=preload("res://coin_controller.gd")
var game:Node
var failures:Array[String]=[]
var checks=0
var traces=[]
func _initialize()->void:
	call_deferred("run")
func check(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failures.append(label)
		push_error(label)
func snap(label:String)->Dictionary:
	var s=game.snapshot()
	traces.append({"event":label,"state":s})
	print("OWNED_COIN_STATE=",JSON.stringify(traces[-1]))
	return s
func frames(n:int)->void:
	for i in range(n):
		await physics_frame
		await process_frame
func input_key(k:Key,down:bool)->void:
	var e=InputEventKey.new()
	e.physical_keycode=k
	e.keycode=k
	e.pressed=down
	Input.parse_input_event(e)
	Input.flush_buffered_events()
func key(k:Key)->void:
	input_key(k,true)
	await process_frame
	input_key(k,false)
	await process_frame
func move(k:Key,n:int)->void:
	input_key(k,true)
	await frames(n)
	input_key(k,false)
	await frames(3)
func reset_ok(s:Dictionary)->bool:
	return s.mode=="PLAY" and s.score==0 and s.taken==[false,false,false] and s.coin_visible==[true,true,true] and absf(s.x-140)<.01 and absf(s.y-270)<.01 and s.wall_contacts==0 and s.locked_hits==0 and s.reason=="" and s.timer_running and s.remaining>19.75 and s.remaining<=20 and not s.button_visible
func terminal_frozen(before:Dictionary)->void:
	await move(KEY_LEFT,8)
	check(game.snapshot()==before,"terminal native state frozen")
	check(not before.timer_running and before.button_visible and before.button_text=="RESTART","terminal timer stopped and authored button available")
func wait_loss()->void:
	for i in range(1250):
		if game.snapshot().mode!="PLAY":break
		await physics_frame
		await process_frame
func run()->void:
	game=CONTROLLER.new()
	root.add_child(game)
	await process_frame
	if not game.valid_geometry:
		quit(2)
		return
	var initial=snap("actual saved owned scene menu")
	check(initial.geometry_verified and initial.source_sha.length()==64 and initial.mode=="MENU" and initial.button_visible and initial.button_text=="START" and not initial.timer_running,"saved owned scene loaded and exact 16 descriptors verified, menu")
	await key(KEY_ENTER)
	check(reset_ok(snap("start")),"start native input clean")
	await move(KEY_RIGHT,50)
	check(snap("coin1").score==1,"first actual area pickup")
	await move(KEY_LEFT,12)
	await move(KEY_RIGHT,12)
	check(snap("repeat coin area").score==1,"same coin cannot count twice")
	await move(KEY_RIGHT,100)
	var wall=snap("wall blocks direct route")
	check(wall.x>410 and wall.x<420 and wall.wall_contacts>0 and wall.score==1,"actual native wall collision prevents crossing")
	await move(KEY_UP,65)
	await move(KEY_RIGHT,12)
	check(snap("coin2 detour").score==2,"second pickup via legal detour")
	await move(KEY_RIGHT,109)
	await move(KEY_DOWN,65)
	var third=snap("coin3")
	check(third.score==3 and third.taken==[true,true,true] and third.coin_visible==[false,false,false] and third.objective=="Exit open.","three actual pickups unlock exit and hide authored visuals")
	await move(KEY_RIGHT,70)
	var won=snap("win")
	check(won.mode=="WIN" and won.reason=="three_coins_exit" and won.score==3,"legitimate route wins")
	await terminal_frozen(won)
	await key(KEY_R)
	check(reset_ok(snap("restart from win")),"win restart restores layout/state/timer")
	await move(KEY_UP,65)
	await move(KEY_RIGHT,330)
	await move(KEY_DOWN,65)
	var locked=snap("early exit")
	check(locked.mode=="PLAY" and locked.score<3 and locked.locked_hits>0 and locked.hint.begins_with("Exit locked"),"exit cannot win before three coins")
	await wait_loss()
	var timeout_locked=snap("locked exit timeout")
	check(timeout_locked.mode=="LOSE" and timeout_locked.reason=="timeout" and timeout_locked.score<3 and timeout_locked.remaining==0.0,"actual 20s timer loses after locked exit")
	await terminal_frozen(timeout_locked)
	await key(KEY_ENTER)
	check(reset_ok(snap("restart from timeout")),"timeout restart")
	await move(KEY_DOWN,45)
	await move(KEY_RIGHT,260)
	var hazard=snap("hazard loss")
	check(hazard.mode=="LOSE" and hazard.reason=="hazard" and hazard.score<3,"actual hazard area causes loss")
	await terminal_frozen(hazard)
	await key(KEY_R)
	check(reset_ok(snap("restart from hazard")),"hazard restart restores original")
	await wait_loss()
	var idle=snap("no input timeout")
	check(idle.mode=="LOSE" and idle.reason=="timeout" and idle.score==0 and idle.remaining==0.0 and idle.taken==[false,false,false],"no input cannot win; actual deadline")
	await terminal_frozen(idle)
	await key(KEY_R)
	check(reset_ok(snap("final restart")),"final restart clean")
	print("OWNED_COIN_RESULT=",JSON.stringify({"checks":checks,"failures":failures,"passes":failures.is_empty(),"trace_count":traces.size(),"source_sha":initial.source_sha}))
	quit(0 if failures.is_empty() else 1)
