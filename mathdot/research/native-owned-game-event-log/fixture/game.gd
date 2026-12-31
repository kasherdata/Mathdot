extends Node2D
const ANCHORS = preload("res://mathdot_position_fixture.tscn")
const DRIVER = preload("res://test_driver.gd")
const LIVE_DRIVER=preload("res://test_port.gd")
var player: CharacterBody2D
var score := 0
var contacts := 0
var picked := false
var coin_x: float
var wall_x: float
var live_mode:=false
var live_budget:=0
var live_ticks:=0
var semantic_events_enabled:=false
var semantic_events: Array[Dictionary]=[]
var coin_visual: Polygon2D
const CAPTURE_PATH := "res://.godot/mathdot_test_capture.json"
const CAPTURE_LIMIT := 1048576
func rectangle(w: float,h: float) -> CollisionShape2D:
	var n:=CollisionShape2D.new()
	var shape:=RectangleShape2D.new()
	shape.size=Vector2(w,h)
	n.shape=shape
	return n
func box_visual(w: float,h: float,color: Color) -> Polygon2D:
	var poly:=Polygon2D.new()
	poly.polygon=PackedVector2Array([Vector2(-w/2,-h/2),Vector2(w/2,-h/2),Vector2(w/2,h/2),Vector2(-w/2,h/2)])
	poly.color=color
	return poly

func _ready() -> void:
	var anchors=ANCHORS.instantiate()
	coin_x=anchors.get_node("A").position.x
	wall_x=anchors.get_node("B").position.x
	anchors.free()
	var backdrop:=box_visual(200,100,Color(0.09,0.14,0.20))
	backdrop.z_index=-10
	add_child(backdrop)
	player=CharacterBody2D.new()
	player.motion_mode=CharacterBody2D.MOTION_MODE_FLOATING
	player.collision_layer=1
	player.collision_mask=1
	player.add_child(rectangle(8,8))
	player.add_child(box_visual(8,8,Color(0.2,0.65,0.9)))
	add_child(player)
	var wall:=StaticBody2D.new()
	wall.position=Vector2(wall_x,0)
	wall.collision_layer=1
	wall.collision_mask=1
	wall.add_child(rectangle(6,80))
	wall.add_child(box_visual(6,80,Color(0.5,0.52,0.6)))
	add_child(wall)
	var coin:=Area2D.new()
	coin.position=Vector2(coin_x,0)
	coin.collision_layer=0
	coin.collision_mask=1
	var collision:=CollisionShape2D.new()
	var circle:=CircleShape2D.new()
	circle.radius=3
	collision.shape=circle
	coin.add_child(collision)
	coin_visual=Polygon2D.new()
	var circle_vertices:=PackedVector2Array()
	for i in range(20):
		circle_vertices.append(Vector2.from_angle(TAU*float(i)/20.0)*3.0)
	coin_visual.polygon=circle_vertices
	coin_visual.color=Color(0.95,0.72,0.18)
	coin.add_child(coin_visual)
	coin.body_entered.connect(_on_coin)
	add_child(coin)
	live_mode="--fixture-live-test" in OS.get_cmdline_user_args()
	semantic_events_enabled=live_mode and "--fixture-semantic-events" in OS.get_cmdline_user_args()
	if semantic_events_enabled:
		_record_semantic_event("session_started",0)
	var driver=LIVE_DRIVER.new() if live_mode else DRIVER.new()
	driver.game=self
	driver.process_physics_priority=-100
	add_child(driver)
func _on_coin(body: Node2D) -> void:
	if body==player and not picked:
		picked=true
		score+=1
		coin_visual.visible=false
		if semantic_events_enabled:
			_record_semantic_event("pickup_collected",live_ticks)
func _physics_process(_delta: float) -> void:
	if live_mode and live_budget<=0:
		return
	player.velocity=Vector2(Input.get_axis("fixture_left","fixture_right")*120,0)
	player.move_and_slide()
	if player.get_slide_collision_count()>0:
		contacts+=1
		if semantic_events_enabled and contacts==1:
			_record_semantic_event("wall_contact_first",live_ticks+1)
	if live_mode:
		live_budget-=1
		live_ticks+=1
func begin_live_ticks(ticks: int) -> bool:
	if not live_mode or live_budget!=0 or ticks<1 or ticks>120 or live_ticks+ticks>600:
		return false
	live_budget=ticks
	return true
func live_remaining() -> int:
	return live_budget
func live_tick_count() -> int:
	return live_ticks
func cancel_live_ticks() -> void:
	live_budget=0
func live_test_enabled() -> bool:
	return live_mode
func observe_test() -> Dictionary:
	return {"x":player.position.x,"y":player.position.y,"score":score,"wall_contacts":contacts,"coin_x":coin_x,"wall_x":wall_x}

# Explicit game-owned semantic contract; no arbitrary event names or values.
func _record_semantic_event(kind: String,tick: int) -> void:
	if not semantic_events_enabled or not kind in ["session_started","pickup_collected","wall_contact_first"] or semantic_events.size()>=3 or tick<0 or tick>600:
		return
	for e in semantic_events:
		if e.kind==kind:
			return
	semantic_events.append({"id":semantic_events.size()+1,"kind":kind,"tick":tick})

func semantic_event_state() -> Dictionary:
	if not semantic_events_enabled:
		return {}
	var pickup_tick:=-1
	var wall_tick:=-1
	for e in semantic_events:
		if e.kind=="pickup_collected":
			pickup_tick=int(e.tick)
		elif e.kind=="wall_contact_first":
			wall_tick=int(e.tick)
	var order:="pending"
	if wall_tick>=0:
		if pickup_tick<0 or pickup_tick>wall_tick:
			order="failed"
		elif pickup_tick==wall_tick:
			order="indeterminate"
		else:
			order="passed"
	elif pickup_tick>=0:
		order="passed"
	var pickup:="pending"
	if picked and score==1 and pickup_tick>=0:
		pickup="passed"
	elif picked or score!=0 or pickup_tick>=0:
		pickup="failed"
	var obstacle:="passed" if contacts>0 and wall_tick>=0 else "pending"
	if (contacts>0)!=(wall_tick>=0):
		obstacle="failed"
	return {"events":semantic_events.duplicate(true),"checkpoints":[{"name":"pickup_collected_once","status":pickup},{"name":"wall_contact_seen","status":obstacle},{"name":"pickup_before_first_wall","status":order}]}

func finish_test(result: Dictionary) -> void:
	set_physics_process(false)
	if not "--fixture-visual" in OS.get_cmdline_user_args():
		print("NATIVE_TOY_RESULT=",JSON.stringify(result))
		get_tree().quit(0 if result.failures.is_empty() else 1)
		return
	result["gpu_ms"]=null
	result["renderer_cpu_ms"]=null
	if DisplayServer.get_name().to_lower()=="headless":
		result["capture"]="unavailable_headless"
		_finish_capture(result,2)
		return
	var adapter_type:=RenderingServer.get_video_adapter_type()
	if RenderingServer.get_rendering_device()==null or not adapter_type in [RenderingDevice.DEVICE_TYPE_DISCRETE_GPU,RenderingDevice.DEVICE_TYPE_INTEGRATED_GPU]:
		result["capture"]="unavailable_hardware_gpu"
		_finish_capture(result,2)
		return
	var viewport:=get_viewport() as SubViewport
	if viewport==null or viewport.size!=Vector2i(640,360):
		result["capture"]="unavailable_test_viewport"
		_finish_capture(result,2)
		return
	RenderingServer.viewport_set_measure_render_time(viewport.get_viewport_rid(),true)
	for i in range(8):
		await RenderingServer.frame_post_draw
	var gpu:=RenderingServer.viewport_get_measured_render_time_gpu(viewport.get_viewport_rid())
	var cpu:=RenderingServer.viewport_get_measured_render_time_cpu(viewport.get_viewport_rid())
	result["gpu_ms"]=gpu if gpu>0.0 and is_finite(gpu) else null
	result["renderer_cpu_ms"]=cpu if cpu>0.0 and is_finite(cpu) else null
	var img:=viewport.get_texture().get_image()
	if img==null or img.is_empty() or img.get_width()!=640 or img.get_height()!=360:
		result["capture"]="invalid_image"
		_finish_capture(result,3)
		return
	var colors:={}
	for i in range(16):
		for j in range(9):
			colors[img.get_pixel(i*40+20,j*40+20).to_html()]=true
	if colors.size()<2:
		result["capture"]="uniform_image"
		_finish_capture(result,3)
		return
	var png:=img.save_png_to_buffer()
	if png.is_empty() or png.size()>CAPTURE_LIMIT:
		result["capture"]="invalid_png_size"
		_finish_capture(result,3)
		return
	var hash:=HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(png)
	var artifact:={"schema":1,"session":result.session,"tick":result.observations.back().tick,"published_ms":int(Time.get_unix_time_from_system()*1000.0),"width":640,"height":360,"png_sha256":hash.finish().hex_encode(),"png_base64":Marshalls.raw_to_base64(png)}
	var file:=FileAccess.open(CAPTURE_PATH+".tmp",FileAccess.WRITE)
	if file==null:
		result["capture"]="publication_failed"
		_finish_capture(result,3)
		return
	file.store_string(JSON.stringify(artifact))
	file.flush()
	var write_error:=file.get_error()
	file.close()
	if write_error!=OK or DirAccess.rename_absolute(ProjectSettings.globalize_path(CAPTURE_PATH+".tmp"),ProjectSettings.globalize_path(CAPTURE_PATH))!=OK:
		result["capture"]="publication_failed"
		_finish_capture(result,3)
		return
	result["capture"]="recorded"
	result["png_sha256"]=artifact.png_sha256
	_finish_capture(result,0 if result.failures.is_empty() else 1)

func _finish_capture(result: Dictionary,code: int) -> void:
	print("NATIVE_TOY_RESULT=",JSON.stringify(result))
	get_tree().quit(code)

# A one-shot image of this fixture's own SubViewport while live motion is gated.
# No desktop or editor capture, no game termination, no arbitrary file argument.
func capture_live_viewport(session: String,tick: int) -> Dictionary:
	var result:={"status":"unavailable","gpu_ms":null,"renderer_cpu_ms":null,"tick":tick}
	if not live_mode or live_budget!=0:
		result.status="unavailable_not_idle"
		return result
	if DisplayServer.get_name().to_lower()=="headless":
		result.status="unavailable_headless"
		return result
	var adapter_type:=RenderingServer.get_video_adapter_type()
	if RenderingServer.get_rendering_device()==null or not adapter_type in [RenderingDevice.DEVICE_TYPE_DISCRETE_GPU,RenderingDevice.DEVICE_TYPE_INTEGRATED_GPU]:
		result.status="unavailable_hardware_gpu"
		return result
	var viewport:=get_viewport() as SubViewport
	if viewport==null or viewport.size!=Vector2i(640,360):
		result.status="unavailable_test_viewport"
		return result
	RenderingServer.viewport_set_measure_render_time(viewport.get_viewport_rid(),true)
	for i in range(8):
		await RenderingServer.frame_post_draw
	var gpu:=RenderingServer.viewport_get_measured_render_time_gpu(viewport.get_viewport_rid())
	var cpu:=RenderingServer.viewport_get_measured_render_time_cpu(viewport.get_viewport_rid())
	result.gpu_ms=gpu if gpu>0.0 and is_finite(gpu) else null
	result.renderer_cpu_ms=cpu if cpu>0.0 and is_finite(cpu) else null
	var img:=viewport.get_texture().get_image()
	if img==null or img.is_empty() or img.get_width()!=640 or img.get_height()!=360:
		result.status="invalid_image"
		return result
	var colors:={}
	for i in range(16):
		for j in range(9):
			colors[img.get_pixel(i*40+20,j*40+20).to_html()]=true
	if colors.size()<2:
		result.status="uniform_image"
		return result
	var png:=img.save_png_to_buffer()
	if png.is_empty() or png.size()>CAPTURE_LIMIT:
		result.status="invalid_png_size"
		return result
	var hash:=HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(png)
	var sha:=hash.finish().hex_encode()
	var artifact:={"schema":1,"session":session,"tick":tick,"published_ms":int(Time.get_unix_time_from_system()*1000.0),"width":640,"height":360,"png_sha256":sha,"png_base64":Marshalls.raw_to_base64(png)}
	var f:=FileAccess.open(CAPTURE_PATH+".tmp",FileAccess.WRITE)
	if f==null:
		result.status="publication_failed"
		return result
	f.store_string(JSON.stringify(artifact))
	f.flush()
	var err:=f.get_error()
	f.close()
	if err!=OK or DirAccess.rename_absolute(ProjectSettings.globalize_path(CAPTURE_PATH+".tmp"),ProjectSettings.globalize_path(CAPTURE_PATH))!=OK:
		result.status="publication_failed"
		return result
	result.status="recorded"
	result["png_sha256"]=sha
	return result
