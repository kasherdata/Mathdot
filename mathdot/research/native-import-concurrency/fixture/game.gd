extends Node
var ticks := 0
var body: CharacterBody2D
func marker(path: String,text: String) -> void:
	var f=FileAccess.open(path,FileAccess.WRITE)
	if f:
		f.store_string(text)
		f.close()
func _ready() -> void:
	body=CharacterBody2D.new()
	body.motion_mode=CharacterBody2D.MOTION_MODE_FLOATING
	add_child(body)
	marker("user://import_probe_started.txt","started")
	print("IMPORT_GAME_STARTED")
func _physics_process(_delta: float) -> void:
	ticks+=1
	body.velocity=Vector2(60 if int(ticks/60.0)%2==0 else -60,0)
	body.move_and_slide()
	if ticks%15==0:
		marker("user://import_probe_heartbeat.txt",str(ticks))
	if ticks>=3600:
		marker("user://import_probe_finished.txt","finished")
		get_tree().quit()
