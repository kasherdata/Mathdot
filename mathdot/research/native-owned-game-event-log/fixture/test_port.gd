extends Node
const COMMAND := "res://.godot/mathdot_live_command.json"
const STATE := "res://.godot/mathdot_live_state.json"
const TEMP := "res://.godot/mathdot_live_state.tmp"
const MAX_BYTES := 4096
const MAX_SEQ := 32
const MAX_ACTIVE_TICKS := 600
const MAX_WALL_MS := 120000
var game: Node
var session := ""
var status := "ready"
var completed_seq := 0
var in_flight_seq := 0
var step_end_tick := 0
var settling := false
var confirmed_hash := ""
var confirmed_semantic_hash := ""
var last_mail := ""
var last_rejection := ""
var rejection_count := 0
var opened_ms := 0
var last_publish_ms := 0
var done := false
var capture_count:=0
var capture_seq:=0
var last_capture: Variant=null
var last_capture_ms:=-1000

func _ready() -> void:
	if not game.live_test_enabled() or ProjectSettings.get_setting("application/config/name") != "Mathdot Disposable Typed Game Probe" or FileAccess.file_exists(COMMAND) or FileAccess.file_exists(STATE) or FileAccess.file_exists(TEMP):
		get_tree().quit(2)
		return
	session=Crypto.new().generate_random_bytes(16).hex_encode()
	if session.length()!=32:
		get_tree().quit(2)
		return
	opened_ms=Time.get_ticks_msec()
	issue("idle")
	confirmed_hash=observe_hash(game.observe_test(),0)
	if game.semantic_events_enabled:
		confirmed_semantic_hash=semantic_digest()
	if not publish():
		terminate("fault",3)

func issue(action: String) -> void:
	Input.action_release("fixture_left")
	Input.action_release("fixture_right")
	if action=="left":
		Input.action_press("fixture_left")
	elif action=="right":
		Input.action_press("fixture_right")

func state_canonical(o: Dictionary,t: int) -> String:
	return JSON.stringify([t,o.x,o.y,o.score,o.wall_contacts,o.coin_x,o.wall_x],"",true,true)

func observe_hash(o: Dictionary,t: int) -> String:
	return state_canonical(o,t).sha256_text()

# Game state, event list and checkpoint names are fixed and small.
func semantic_rows(s: Dictionary) -> Array:
	var events: Array=[]
	var checks: Array=[]
	for e in s.events:
		events.append([e.id,e.kind,e.tick])
	for c in s.checkpoints:
		checks.append([c.name,c.status])
	return [events,checks]

func semantic_digest() -> String:
	return JSON.stringify(semantic_rows(game.semantic_event_state()),"",true,true).sha256_text()

func semantic_payload(tick: int,state_hash: String) -> Dictionary:
	var s: Dictionary=game.semantic_event_state()
	var rows:=semantic_rows(s)
	var canonical:=JSON.stringify([1,"coin_corridor_events_v1",session,tick,completed_seq,state_hash,rows[0],rows[1]],"",true,true)
	return {"schema":1,"profile":"coin_corridor_events_v1","events":s.events,"checkpoints":s.checkpoints,"canonical":canonical,"sha256":canonical.sha256_text()}

func publish() -> bool:
	var tick: int=game.live_tick_count()
	var o: Dictionary=game.observe_test()
	var message: Dictionary={"schema":1,"session":session,"status":status,"completed_seq":completed_seq,"in_flight_seq":in_flight_seq,"tick":tick,"observation":o,"state_hash":observe_hash(o,tick),"state_canonical":state_canonical(o,tick),"last_rejection":last_rejection,"rejection_count":rejection_count,"capture_seq":capture_seq,"last_capture":last_capture,"published_ms":int(Time.get_unix_time_from_system()*1000.0)}
	if game.semantic_events_enabled:
		message["semantic_events"]=semantic_payload(tick,message.state_hash)
	var payload=JSON.stringify(message,"",true,true)
	if payload.to_utf8_buffer().size()>MAX_BYTES:
		return false
	var f=FileAccess.open(TEMP,FileAccess.WRITE)
	if not f:
		return false
	f.store_string(payload)
	f.flush()
	var err=f.get_error()
	f.close()
	if err!=OK or DirAccess.rename_absolute(ProjectSettings.globalize_path(TEMP),ProjectSettings.globalize_path(STATE))!=OK:
		return false
	last_publish_ms=Time.get_ticks_msec()
	return true

func terminate(next_status: String,code: int) -> void:
	if done:
		return
	done=true
	issue("idle")
	game.cancel_live_ticks()
	status=next_status
	in_flight_seq=0
	publish()
	get_tree().quit(code)

func reject(reason: String) -> void:
	last_rejection=reason
	rejection_count+=1
	if rejection_count>=64:
		terminate("fault",2)
	elif not publish():
		terminate("fault",3)

func integer_in(v: Variant,lo: int,hi: int) -> bool:
	return typeof(v) in [TYPE_INT,TYPE_FLOAT] and is_finite(v) and v>=lo and v<=hi and v==floorf(v)

func raw_hash(raw: PackedByteArray) -> String:
	var h:=HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(raw)
	return h.finish().hex_encode()

func poll() -> void:
	if not FileAccess.file_exists(COMMAND):
		last_mail=""
		return
	var f=FileAccess.open(COMMAND,FileAccess.READ)
	if not f:
		return
	var length=f.get_length()
	if length<1 or length>MAX_BYTES:
		f.close()
		if last_mail!="invalid-size":
			last_mail="invalid-size"
			reject("command_size")
		return
	var raw=f.get_buffer(length)
	f.close()
	if raw.size()!=length:
		return
	var hash=raw_hash(raw)
	if hash==last_mail:
		return
	last_mail=hash
	var command: Variant=JSON.parse_string(raw.get_string_from_utf8())
	if typeof(command)!=TYPE_DICTIONARY or not integer_in(command.get("schema"),1,1) or typeof(command.get("session"))!=TYPE_STRING or not integer_in(command.get("seq"),1,MAX_SEQ) or typeof(command.get("verb"))!=TYPE_STRING:
		reject("command_schema")
		return
	if command.session!=session:
		reject("stale_session")
		return
	if command.seq!=completed_seq+1:
		reject("unexpected_sequence")
		return
	if status!="ready":
		reject("busy")
		return
	if command.verb=="stop":
		if command.size()!=4:
			reject("command_schema")
			return
		completed_seq=int(command.seq)
		last_rejection=""
		terminate("stopped",0)
		return
	if command.verb=="capture":
		if command.size()!=4 or command.seq>=MAX_SEQ or capture_count>=4 or Time.get_ticks_msec()-last_capture_ms<500:
			reject("capture_bound_or_schema")
			return
		in_flight_seq=int(command.seq)
		status="capturing"
		last_rejection=""
		capture_count+=1
		last_capture_ms=Time.get_ticks_msec()
		if not publish():
			terminate("fault",3)
			return
		call_deferred("_complete_capture",in_flight_seq)
		return
	if command.verb!="step" or command.size()!=6 or typeof(command.get("action"))!=TYPE_STRING or command.action not in ["left","right","idle"] or not integer_in(command.get("ticks"),1,120):
		reject("command_schema")
		return
	var ticks=int(command.ticks)
	if command.seq>=MAX_SEQ or game.live_tick_count()+ticks>MAX_ACTIVE_TICKS:
		reject("session_budget")
		return
	if not game.begin_live_ticks(ticks):
		terminate("fault",2)
		return
	in_flight_seq=int(command.seq)
	step_end_tick=game.live_tick_count()+ticks
	status="busy"
	settling=false
	last_rejection=""
	issue(command.action)
	if not publish():
		terminate("fault",3)

func _complete_capture(seq: int) -> void:
	var outcome: Dictionary=await game.capture_live_viewport(session,game.live_tick_count())
	if done or status!="capturing" or in_flight_seq!=seq:
		return
	if observe_hash(game.observe_test(),game.live_tick_count())!=confirmed_hash or (game.semantic_events_enabled and semantic_digest()!=confirmed_semantic_hash):
		terminate("fault",2)
		return
	last_capture=outcome
	capture_seq=seq
	completed_seq=seq
	in_flight_seq=0
	status="ready"
	if not publish():
		terminate("fault",3)

func _physics_process(_delta: float) -> void:
	if done:
		return
	if Time.get_ticks_msec()-opened_ms>MAX_WALL_MS:
		terminate("expired",2)
		return
	if status=="busy" and game.live_remaining()==0:
		if not settling:
			issue("idle")
			settling=true
		else:
			if game.live_tick_count()!=step_end_tick:
				terminate("fault",2)
				return
			completed_seq=in_flight_seq
			in_flight_seq=0
			status="ready"
			settling=false
			confirmed_hash=observe_hash(game.observe_test(),game.live_tick_count())
			if game.semantic_events_enabled:
				confirmed_semantic_hash=semantic_digest()
			if not publish():
				terminate("fault",3)
				return
	if status=="ready" and (observe_hash(game.observe_test(),game.live_tick_count())!=confirmed_hash or (game.semantic_events_enabled and semantic_digest()!=confirmed_semantic_hash)):
		terminate("fault",2)
		return
	poll()
	if not done and Time.get_ticks_msec()-last_publish_ms>=500:
		if not publish():
			terminate("fault",3)
