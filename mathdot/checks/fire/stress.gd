extends Node3D
## Starts, changes and frees many fires, and counts what stays behind.
##   godot --path mathdot/checks/fire stress.tscn

const Kit := preload("res://kit.gd")
var turn := 0
var textures := 0
var wave := 1


func _ready() -> void:
	Kit.build(self, false)
	Kit.obstacles(self, "wall", "mesh")
	Kit.camera(self, Vector3.ZERO, 17.0)


func _process(_delta: float) -> void:
	turn += 1
	if turn > 32:
		if turn == 40:
			var now := int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED))
			print("Wave %d: texture memory %d with no fire left" % [wave, now])
			wave += 1
			turn = 0
			if wave == 4:
				get_tree().quit(0 if now == textures else 1)
			textures = now
		return
	for old: Node in get_tree().get_nodes_in_group(&"fires"):
		if randf() < 0.5 or turn == 32:
			old.queue_free()
		else:
			old.call(&"restart")
			old.set(&"cell_size", randf_range(0.08, 0.2))
			old.set(&"lift", randf_range(0.0, 10.0))
			old.set(&"collision_mask", randi() % 2)
			old.set(&"heat_haze", float(randi() % 2))
	if turn < 32:
		var fire := ClassDB.instantiate(&"MathdotFire3D") as Node3D
		fire.call(&"apply_preset", turn % 7)
		fire.set(&"cell_size", 0.15)
		fire.set(&"warm_up", 0.1)
		fire.set(&"collision_mask", turn % 2)
		fire.set(&"heat_haze", float(turn % 3 == 0))
		fire.add_to_group(&"fires")
		add_child(fire)
		fire.position = Vector3(randf_range(-4, 4), 0, randf_range(-3, 3))
