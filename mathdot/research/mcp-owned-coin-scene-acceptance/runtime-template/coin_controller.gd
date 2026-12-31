extends Node
## Trusted prewritten game rules; NOT authored through MCP.
## Fixed scene/resource names only, loaded from an independently staged, hash-verified
## saved owned-scene artifact. No arbitrary scene/script/command/path entrypoint.
const SCENE="res://mathdot_owned_scene.tscn"
const EXPECTED="res://expected_entries.json"
const LIMIT=20.0
const SPEED=120.0
enum Mode { MENU,PLAY,WIN,LOSE }
var mode:Mode=Mode.MENU
var loaded:Node
var arena:Node2D
var player:CharacterBody2D
var spawn:Vector2
var coins:Array[Polygon2D]=[]
var taken:Array[bool]=[false,false,false]
var score=0
var locked_hits=0
var wall_contacts=0
var deadline:Timer
var status_label:Label
var objective_label:Label
var hint:Label
var button:Button
var exit_visual:Polygon2D
var reason=""
var frozen=LIMIT
var valid_geometry=false
var geometry_error=""
var source_sha=""

func vec2(a:Array)->Vector2:
	return Vector2(float(a[0]),float(a[1]))

func exact_rect(p:Polygon2D,extent:Vector2)->bool:
	var h=extent*.5
	return p.polygon==PackedVector2Array([-h,Vector2(h.x,-h.y),h,Vector2(-h.x,h.y)])

func read_owned_tree()->bool:
	var manifest=JSON.parse_string(FileAccess.get_file_as_string(EXPECTED))
	if not manifest is Array or manifest.size()!=16:
		geometry_error="fixed descriptor manifest"
		return false
	var receipt=JSON.parse_string(FileAccess.get_file_as_string("res://trusted_receipt.json"))
	if not receipt is Dictionary or receipt.get("schema")!=1 or receipt.get("saved_nodes")!=16 or typeof(receipt.get("scene_sha256"))!=TYPE_STRING:
		geometry_error="trusted save receipt unavailable"
		return false
	source_sha=FileAccess.get_sha256(SCENE)
	if source_sha!=receipt.scene_sha256:
		geometry_error="saved scene hash mismatch"
		return false
	# The trusted host checked full resource-free packed scene storage before native save.
	# Additional conservative textual gate BEFORE loading; only the fixed owned artifact is admitted.
	var raw=FileAccess.get_file_as_string(SCENE)
	for forbidden in ["[ext_resource","[sub_resource","[connection","script =","instance=","instance =","groups=","groups ="]:
		if raw.contains(forbidden):
			geometry_error="unexpected resource/script/connection declaration"
			return false
	var packed=ResourceLoader.load(SCENE,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE_DEEP) as PackedScene
	if packed==null:
		geometry_error="saved scene load failure"
		return false
	loaded=packed.instantiate()
	if loaded==null or loaded.name!="MathdotOwnedScene" or loaded.get_class()!="Node" or loaded.get_script()!=null or loaded.get_child_count()!=1:
		geometry_error="not owned root"
		return false
	var nodes:Array[Node]=[]
	var kinds={"group":"Node","node2d":"Node2D","rect2d":"Polygon2D","control":"Control","label":"Label","button":"Button"}
	for i in range(16):
		var e:Dictionary=manifest[i]
		var parent:Node=loaded if int(e.parent)==-1 else nodes[int(e.parent)]
		var n=parent.get_node_or_null(NodePath(e.name))
		if n==null or n.get_class()!=kinds[e.kind] or n.get_script()!=null or n.owner!=loaded:
			geometry_error="native node type/owner/identity: "+str(e.name)
			return false
		var children=0
		for other in manifest:
			if other.parent==i:children+=1
		if n.get_child_count()!=children:
			geometry_error="unexpected children: "+str(e.name)
			return false
		if e.kind=="node2d" and n.position!=vec2(e.position):
			geometry_error="native node position"
			return false
		if e.kind=="rect2d":
			var col=Color(float(e.color[0]),float(e.color[1]),float(e.color[2]),float(e.color[3]))
			if n.position!=vec2(e.position) or not exact_rect(n,vec2(e.size)) or not n.color.is_equal_approx(col):
				geometry_error="native visual geometry differs: "+str(e.name)
				return false
		if e.kind in ["control","label","button"]:
			if n.position.distance_to(vec2(e.position))>.001 or n.size.distance_to(vec2(e.size))>.001:
				geometry_error="native UI geometry differs: "+str(e.name)
				return false
			if e.kind in ["label","button"] and n.text!=e.text:
				geometry_error="native UI text differs: "+str(e.name)
				return false
		nodes.append(n)
	arena=nodes[1]
	status_label=nodes[12]
	objective_label=nodes[13]
	button=nodes[14]
	hint=nodes[15]
	return true

func extent(p:Polygon2D)->Vector2:
	return p.polygon[2]-p.polygon[0]

func shape_for(size:Vector2)->CollisionShape2D:
	var n=CollisionShape2D.new()
	var rect=RectangleShape2D.new()
	rect.size=size
	n.shape=rect
	return n

func attach_visual(body:Node2D,p:Polygon2D)->void:
	body.position=p.position
	arena.add_child(body)
	p.reparent(body,false)
	p.position=Vector2.ZERO
	body.add_child(shape_for(extent(p)))

func wall_from(p:Polygon2D)->void:
	var b=StaticBody2D.new()
	b.collision_layer=1
	b.collision_mask=1
	attach_visual(b,p)

func boundary(at:Vector2,size:Vector2)->void:
	var b=StaticBody2D.new()
	b.position=at
	b.collision_layer=1
	b.collision_mask=1
	b.add_child(shape_for(size))
	arena.add_child(b)

func area_from(p:Polygon2D)->Area2D:
	var a=Area2D.new()
	a.collision_layer=0
	a.collision_mask=1
	attach_visual(a,p)
	return a

func add_key(name:StringName,k:Key)->void:
	if not InputMap.has_action(name):
		InputMap.add_action(name)
		var e=InputEventKey.new()
		e.physical_keycode=k
		InputMap.action_add_event(name,e)

func _ready()->void:
	valid_geometry=read_owned_tree()
	if not valid_geometry:
		push_error("COIN_OWNED_GEOMETRY_FAIL "+geometry_error)
		if is_instance_valid(loaded):loaded.free()
		get_tree().quit(2)
		return
	add_child(loaded)
	# Existing saved scene supplies every visual/control instance. Only trusted
	# controller assembles collision/areas, event rules, input map and Timer.
	var floor_poly=arena.get_node("Floor") as Polygon2D
	var h=extent(floor_poly)*.5
	var c=floor_poly.position
	boundary(c+Vector2(-h.x-5,0),Vector2(10,2*h.y+20))
	boundary(c+Vector2(h.x+5,0),Vector2(10,2*h.y+20))
	boundary(c+Vector2(0,-h.y-5),Vector2(2*h.x+20,10))
	boundary(c+Vector2(0,h.y+5),Vector2(2*h.x+20,10))
	wall_from(arena.get_node("Wall") as Polygon2D)
	var p=arena.get_node("Player") as Polygon2D
	spawn=p.position
	player=CharacterBody2D.new()
	player.motion_mode=CharacterBody2D.MOTION_MODE_FLOATING
	player.collision_layer=1
	player.collision_mask=1
	attach_visual(player,p)
	for i in range(3):
		var coin=arena.get_node("Coin%d"%(i+1)) as Polygon2D
		coins.append(coin)
		var a=area_from(coin)
		a.body_entered.connect(_collect.bind(i))
	var hazard=area_from(arena.get_node("Hazard") as Polygon2D)
	hazard.body_entered.connect(_hazard)
	exit_visual=arena.get_node("Exit") as Polygon2D
	var exit_area=area_from(exit_visual)
	exit_area.body_entered.connect(_exit)
	add_key("coin_left",KEY_LEFT)
	add_key("coin_right",KEY_RIGHT)
	add_key("coin_up",KEY_UP)
	add_key("coin_down",KEY_DOWN)
	add_key("coin_start",KEY_ENTER)
	add_key("coin_restart",KEY_R)
	deadline=Timer.new()
	deadline.one_shot=true
	deadline.process_callback=Timer.TIMER_PROCESS_PHYSICS
	add_child(deadline)
	deadline.timeout.connect(_timeout)
	button.focus_mode=Control.FOCUS_NONE
	button.pressed.connect(start_game)
	update_hud()

func start_game()->void:
	if mode==Mode.PLAY:return
	deadline.stop()
	mode=Mode.PLAY
	reason=""
	score=0
	locked_hits=0
	wall_contacts=0
	taken=[false,false,false]
	for coin in coins:coin.show()
	player.position=spawn
	player.velocity=Vector2.ZERO
	frozen=LIMIT
	hint.text="Collect all 3 before the exit."
	button.text="START"
	button.hide()
	deadline.start(LIMIT)
	update_hud()

func _input(event:InputEvent)->void:
	if mode!=Mode.PLAY and (event.is_action_pressed("coin_start") or event.is_action_pressed("coin_restart")):
		start_game()
		get_viewport().set_input_as_handled()

func _physics_process(_delta:float)->void:
	if mode!=Mode.PLAY:return
	player.velocity=Input.get_vector("coin_left","coin_right","coin_up","coin_down")*SPEED
	player.move_and_slide()
	if player.get_slide_collision_count()>0:
		wall_contacts+=1
	update_hud()

func _collect(body:Node2D,index:int)->void:
	if mode!=Mode.PLAY or body!=player or taken[index]:return
	taken[index]=true
	score+=1
	coins[index].hide()
	hint.text="All coins collected! Reach exit." if score==3 else "Coin collected."
	update_hud()

func _hazard(body:Node2D)->void:
	if mode==Mode.PLAY and body==player:finish(Mode.LOSE,"hazard")

func _exit(body:Node2D)->void:
	if mode!=Mode.PLAY or body!=player:return
	if score==3:
		finish(Mode.WIN,"three_coins_exit")
	else:
		locked_hits+=1
		hint.text="Exit locked: collect all 3 coins."
		update_hud()

func _timeout()->void:
	if mode==Mode.PLAY:finish(Mode.LOSE,"timeout")

func finish(outcome:Mode,why:String)->void:
	if mode!=Mode.PLAY:return
	frozen=0.0 if why=="timeout" else deadline.time_left
	deadline.stop()
	player.velocity=Vector2.ZERO
	mode=outcome
	reason=why
	button.text="RESTART"
	button.show()
	hint.text="VICTORY" if outcome==Mode.WIN else ("TIME EXPIRED" if why=="timeout" else "HAZARD HIT")
	update_hud()

func remaining()->float:
	return deadline.time_left if mode==Mode.PLAY else frozen

func update_hud()->void:
	status_label.text="Coins %d / 3 | Time %.1f"%[score,remaining()]
	objective_label.text="Exit open." if score==3 else "Collect 3 coins, then reach the green exit."

func snapshot()->Dictionary:
	return {"geometry_verified":valid_geometry,"source_sha":source_sha,"mode":Mode.keys()[mode],"score":score,"taken":taken.duplicate(),"coin_visible":[coins[0].visible,coins[1].visible,coins[2].visible],"x":player.position.x,"y":player.position.y,"wall_contacts":wall_contacts,"locked_hits":locked_hits,"reason":reason,"remaining":remaining(),"timer_running":not deadline.is_stopped(),"status":status_label.text,"objective":objective_label.text,"hint":hint.text,"button_visible":button.visible,"button_text":button.text}
