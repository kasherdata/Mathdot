extends Control
## Original tiny signal puzzle. Source fallback, no MCP endpoint.

enum Mode { MENU, PLAY, WIN, LOSE }
enum Phase { QUIET, ACTIVE, COOLDOWN }
const SEQUENCE: Array[int] = [0, 2, 1]
const KEYS: Array[Key] = [KEY_1, KEY_2, KEY_3]
const NAMES: Array[String] = ["CIRCLE", "SQUARE", "TRIANGLE"]
const LANTERN_COLORS: Array[Color] = [Color("#f4b35c"), Color("#80d6e8"), Color("#a7dd8b")]
const LIMIT=25.0
const QUIET_TIME=.75
const ACTIVE_TIME=1.15
const COOLDOWN_TIME=.35
var mode:Mode=Mode.MENU
var phase:Phase=Phase.QUIET
var round_index=0
var misses=0
var signal_cycles=0
var terminal_reason=""
var feedback="Watch the signal. Press its number when it lights."
var frozen_time=LIMIT
var deadline:Timer
var signal_timer:Timer
var action_button:Button
var event_count=0

func _ready()->void:
	for i in range(3):
		add_key_action("lantern_%d"%(i+1),KEYS[i])
	add_key_action("lantern_start",KEY_ENTER)
	add_key_action("lantern_restart",KEY_R)
	deadline=Timer.new()
	deadline.one_shot=true
	deadline.process_callback=Timer.TIMER_PROCESS_PHYSICS
	add_child(deadline)
	deadline.timeout.connect(_on_deadline)
	signal_timer=Timer.new()
	signal_timer.one_shot=true
	signal_timer.process_callback=Timer.TIMER_PROCESS_PHYSICS
	add_child(signal_timer)
	signal_timer.timeout.connect(_on_signal_timeout)
	action_button=Button.new()
	action_button.text="START  [ENTER]"
	action_button.position=Vector2(355,430)
	action_button.size=Vector2(250,58)
	action_button.focus_mode=Control.FOCUS_NONE
	action_button.add_theme_font_size_override("font_size",20)
	add_child(action_button)
	action_button.pressed.connect(_on_action_button)
	queue_redraw()

func add_key_action(name:StringName,key:Key)->void:
	if not InputMap.has_action(name):
		InputMap.add_action(name)
		var ev=InputEventKey.new()
		ev.physical_keycode=key
		InputMap.action_add_event(name,ev)

func _on_action_button()->void:
	if mode!=Mode.PLAY:
		start_game()

func start_game()->void:
	if mode==Mode.PLAY:
		return
	deadline.stop()
	signal_timer.stop()
	mode=Mode.PLAY
	phase=Phase.QUIET
	round_index=0
	misses=0
	signal_cycles=0
	terminal_reason=""
	frozen_time=LIMIT
	feedback="Get ready."
	event_count=0
	action_button.text="START  [ENTER]"
	action_button.hide()
	deadline.start(LIMIT)
	signal_timer.start(QUIET_TIME)
	queue_redraw()

func _input(event:InputEvent)->void:
	if event is InputEventKey and event.echo:
		return
	if mode!=Mode.PLAY:
		if event.is_action_pressed("lantern_start") or event.is_action_pressed("lantern_restart"):
			start_game()
			get_viewport().set_input_as_handled()
		return
	for i in range(3):
		if event.is_action_pressed("lantern_%d"%(i+1)):
			activate(i)
			get_viewport().set_input_as_handled()
			return

func activate(i:int)->void:
	if mode!=Mode.PLAY:
		return
	event_count+=1
	if phase==Phase.ACTIVE and i==SEQUENCE[round_index]:
		round_index+=1
		feedback="Correct. Signal received."
		if round_index==SEQUENCE.size():
			finish(Mode.WIN,"three_correct")
			return
	else:
		misses+=1
		feedback="Too soon. Wait for the pulse." if phase!=Phase.ACTIVE else "Wrong lantern. Watch its number and shape."
		if misses>=3:
			finish(Mode.LOSE,"three_misses")
			return
	# A key press closes the current attempt. No repeated presses can score it.
	phase=Phase.QUIET
	signal_timer.start(QUIET_TIME)
	queue_redraw()

func _on_signal_timeout()->void:
	if mode!=Mode.PLAY:
		return
	match phase:
		Phase.QUIET:
			phase=Phase.ACTIVE
			signal_cycles+=1
			feedback="NOW! Press %d - %s."%[SEQUENCE[round_index]+1,NAMES[SEQUENCE[round_index]]]
			signal_timer.start(ACTIVE_TIME)
		Phase.ACTIVE:
			phase=Phase.COOLDOWN
			feedback="Signal faded. Wait for its next pulse."
			signal_timer.start(COOLDOWN_TIME)
		Phase.COOLDOWN:
			phase=Phase.QUIET
			feedback="Get ready."
			signal_timer.start(QUIET_TIME)
	queue_redraw()

func _on_deadline()->void:
	if mode==Mode.PLAY:
		finish(Mode.LOSE,"timeout")

func finish(outcome:Mode,why:String)->void:
	if mode!=Mode.PLAY:
		return
	frozen_time=0.0 if why=="timeout" else deadline.time_left
	deadline.stop()
	signal_timer.stop()
	mode=outcome
	phase=Phase.QUIET
	terminal_reason=why
	feedback="All three signals received." if outcome==Mode.WIN else ("Time expired." if why=="timeout" else "Three misses.")
	action_button.text="RESTART  [R / ENTER]"
	action_button.show()
	queue_redraw()

func remaining()->float:
	return deadline.time_left if mode==Mode.PLAY else frozen_time

func active_index()->int:
	return SEQUENCE[round_index] if mode==Mode.PLAY and phase==Phase.ACTIVE and round_index<3 else -1

func pulse()->float:
	if active_index()<0:
		return 0.0
	var progress=clampf(1.0-signal_timer.time_left/ACTIVE_TIME,0.0,1.0)
	# Deterministic animation driven by the real native signal Timer.
	return .55+.45*sin(progress*PI)

func snapshot()->Dictionary:
	return {"mode":Mode.keys()[mode],"phase":Phase.keys()[phase],"round":round_index,"misses":misses,"cycles":signal_cycles,"active":active_index(),"pulse":pulse(),"remaining":remaining(),"events":event_count,"deadline_running":not deadline.is_stopped(),"signal_running":not signal_timer.is_stopped(),"reason":terminal_reason,"feedback":feedback,"button_visible":action_button.visible,"button_text":action_button.text}

func _process(_delta:float)->void:
	queue_redraw()

func caption(x:float,y:float,s:String,font_size:int=18,color:Color=Color("#e8e8ec"))->void:
	draw_string(ThemeDB.fallback_font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_LEFT,-1,font_size,color)

func lantern_shape(index:int,center:Vector2,r:float,col:Color)->void:
	match index:
		0: draw_circle(center,r,col)
		1: draw_rect(Rect2(center-Vector2.ONE*r,Vector2.ONE*r*2),col)
		2: draw_colored_polygon(PackedVector2Array([center+Vector2(0,-r*1.15),center+Vector2(r,r*.85),center+Vector2(-r,r*.85)]),col)

func _draw()->void:
	draw_rect(Rect2(Vector2.ZERO,Vector2(960,540)),Color("#172331"))
	draw_rect(Rect2(24,20,912,500),Color("#202f41"))
	caption(46,65,"SIGNAL LANTERN",34,Color("#f7d995"))
	caption(47,92,"A three-signal timing puzzle",19)
	if mode==Mode.MENU:
		caption(47,132,"Press the number of the lit lantern. Shape and number identify each signal.",18)
		caption(47,158,"Three correct signals win. Three wrong or early presses, or 25 seconds, lose.",18)
	elif mode==Mode.PLAY:
		caption(48,132,"SIGNALS   %d / 3       MISSES   %d / 3       TIME   %.1f s"%[round_index,misses,remaining()],23)
	else:
		caption(48,132,"VICTORY" if mode==Mode.WIN else "SIGNAL LOST",30,Color("#a7dd8b") if mode==Mode.WIN else Color("#ff9a90"))
		caption(48,164,"Signals %d / 3     Misses %d / 3     Time %.1f s"%[round_index,misses,remaining()],18)
	for i in range(3):
		var c=Vector2(200.0+280.0*i,266)
		var lit=active_index()==i
		var base=LANTERN_COLORS[i]
		draw_rect(Rect2(c-Vector2(105,95),Vector2(210,190)),Color("#14202c"))
		if lit:
			draw_rect(Rect2(c-Vector2(108,98),Vector2(216,196)),base,false,3.0)
			draw_circle(c,61+pulse()*9.0,Color(base.r,base.g,base.b,.15+pulse()*.2))
		draw_rect(Rect2(c+Vector2(-17,-83),Vector2(34,13)),Color("#7b8490"))
		lantern_shape(i,c,43,base.lerp(Color.WHITE,pulse()*.35) if lit else base.darkened(.66))
		caption(c.x-63,c.y+83,"%d  %s"%[i+1,NAMES[i]],19,Color.WHITE if lit else Color("#9eacbb"))
		if lit:
			caption(c.x-94,c.y-67,"ACTIVE",16,Color.WHITE)
	caption(48,405,feedback,21,Color("#f7d995"))
	if mode==Mode.PLAY:
		caption(48,461,"1 / 2 / 3 = activate matching lantern   |   Wait for the visible pulse",17)
