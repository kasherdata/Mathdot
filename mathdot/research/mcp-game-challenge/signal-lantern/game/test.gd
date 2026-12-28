extends SceneTree
const MAIN=preload("res://main.tscn")
var game:Control
var failures:Array[String]=[]
var checks=0
var trace=[]
func _initialize()->void:
	call_deferred("run")
func check(ok:bool,why:String)->void:
	checks+=1
	if not ok:
		failures.append(why)
		push_error(why)
func snap(label:String)->Dictionary:
	var s=game.snapshot()
	trace.append({"event":label,"state":s})
	print("SIGNAL_STATE=",JSON.stringify(trace[-1]))
	return s
func frames(n:int)->void:
	for i in range(n):
		await physics_frame
		await process_frame
func key(k:Key,echo:bool=false)->void:
	var down=InputEventKey.new()
	down.physical_keycode=k
	down.keycode=k
	down.pressed=true
	down.echo=echo
	Input.parse_input_event(down)
	Input.flush_buffered_events()
	await process_frame
	var up=InputEventKey.new()
	up.physical_keycode=k
	up.keycode=k
	up.pressed=false
	Input.parse_input_event(up)
	Input.flush_buffered_events()
	await process_frame
func clean_start(s:Dictionary)->bool:
	return s.mode=="PLAY" and s.round==0 and s.misses==0 and s.cycles==0 and s.phase=="QUIET" and s.active==-1 and s.pulse==0.0 and s.events==0 and s.deadline_running and s.signal_running and s.remaining>24.75 and s.remaining<=25.0 and s.reason=="" and not s.button_visible and s.feedback=="Get ready."
func wait_active(index:int)->bool:
	for i in range(180):
		var s=game.snapshot()
		if s.mode!="PLAY":return false
		if s.phase=="ACTIVE":
			return s.active==index and s.pulse>=.55 and s.pulse<=1.0
		await physics_frame
		await process_frame
	return false
func win_from_start()->void:
	for i in [0,2,1]:
		check(await wait_active(i),"correct signal appears in ordered phase")
		var pre=game.snapshot()
		await key([KEY_1,KEY_2,KEY_3][i])
		var after=game.snapshot()
		check(after.round==pre.round+1 and after.events==pre.events+1,"valid input increments exactly once")
func terminal_stable(before:Dictionary)->void:
	await key(KEY_1)
	await key(KEY_2)
	await frames(12)
	var after=game.snapshot()
	check(before==after,"terminal gameplay input/timers/pulse frozen")
	check(not after.deadline_running and not after.signal_running and after.active==-1 and after.pulse==0.0 and after.button_visible and after.button_text.begins_with("RESTART"),"terminal feedback/restart and native timers")
func run()->void:
	game=MAIN.instantiate()
	root.add_child(game)
	await process_frame
	var m=snap("native menu")
	check(m.mode=="MENU" and m.button_visible and m.button_text.begins_with("START") and not m.deadline_running and not m.signal_running,"menu and controls ready")
	await key(KEY_ENTER)
	var first=snap("start by Enter")
	check(clean_start(first),"fresh native start")
	await key(KEY_1)
	var early=snap("early key")
	check(early.round==0 and early.misses==1 and early.events==1 and early.phase=="QUIET","early press misses, no score")
	check(await wait_active(0),"first active lantern shape/number")
	await key(KEY_2)
	var wrong=snap("wrong active key")
	check(wrong.round==0 and wrong.misses==2 and wrong.phase=="QUIET","wrong active key misses")
	check(await wait_active(0),"retry active lantern")
	await key(KEY_1)
	var hit=snap("first correct")
	check(hit.round==1 and hit.events==3 and hit.misses==2 and hit.active==-1,"first correct exactly once")
	await key(KEY_1,true)
	check(game.snapshot().round==1 and game.snapshot().events==3 and game.snapshot().misses==2,"held key echo ignored")
	for i in [2,1]:
		check(await wait_active(i),"next signal")
		await key([KEY_1,KEY_2,KEY_3][i])
	var won=snap("win after two mistakes")
	check(won.mode=="WIN" and won.round==3 and won.misses==2 and won.reason=="three_correct","win after three correct")
	await terminal_stable(won)
	await key(KEY_R)
	var again=snap("restart from win")
	check(clean_start(again),"win restart clears all semantic and visual state")
	await key(KEY_A)
	check(game.snapshot().events==0,"unmapped input ignored")
	for i in range(3):
		await key(KEY_1)
	var lost=snap("three early misses")
	check(lost.mode=="LOSE" and lost.round==0 and lost.misses==3 and lost.reason=="three_misses","three misses loss")
	await terminal_stable(lost)
	await key(KEY_ENTER)
	check(clean_start(snap("restart from loss")),"loss restart clears state")
	await win_from_start()
	var clean_win=snap("clean second win")
	check(clean_win.mode=="WIN" and clean_win.round==3 and clean_win.misses==0 and clean_win.reason=="three_correct","restart permits clean win")
	await key(KEY_R)
	check(clean_start(snap("restart for no-input timeout")),"restart again")
	for i in range(1650):
		if game.snapshot().mode!="PLAY":break
		await physics_frame
		await process_frame
	var expired=snap("no-input timeout")
	check(expired.mode=="LOSE" and expired.reason=="timeout" and expired.round==0 and expired.misses==0 and expired.events==0 and expired.remaining==0.0 and expired.cycles>0,"actual deadline loss; no input never wins")
	await terminal_stable(expired)
	await key(KEY_R)
	check(clean_start(snap("restart from timeout")),"timeout restart clears all state")
	print("SIGNAL_RESULT=",JSON.stringify({"checks":checks,"failures":failures,"passes":failures.is_empty(),"trace_count":trace.size()}))
	quit(0 if failures.is_empty() else 1)
