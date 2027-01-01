extends RefCounted
# What tests may do in this game, and what they see of it.


func actions() -> Dictionary:
	return {
		"press_start": {},
		"walk": {"direction": ["left", "right"]},
		"stop": {},
		"teleport": {"x": [0, 280]},
	}


func start(play: RefCounted) -> void:
	play.open("res://main.tscn")


# Called before every restart, for what lives outside the scene.
func reset() -> void:
	Engine.get_main_loop().root.get_node("Score").coins = 0


func act(play: RefCounted, action: String, args: Dictionary) -> void:
	match action:
		"press_start":
			play.click(play.scene.get_node("Start"))
		"walk":
			play.release(&"go_left")
			play.release(&"go_right")
			play.hold("go_" + args["direction"])
		"stop":
			play.release(&"go_left")
			play.release(&"go_right")
		"teleport":
			play.scene.player.position.x = args["x"]


func observe(play: RefCounted) -> Dictionary:
	return {
		"playing": play.scene.playing,
		"coins": Engine.get_main_loop().root.get_node("Score").coins,
		"at": play.scene.player.position,
		"blocked": play.scene.player.is_on_wall(),
		"dice": play.scene.dice,
	}
