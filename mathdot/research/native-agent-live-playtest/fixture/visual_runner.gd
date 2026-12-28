extends Node
const GAME=preload("res://game.tscn")
func _ready() -> void:
	var viewport:=SubViewport.new()
	viewport.size=Vector2i(640,360)
	viewport.world_2d=World2D.new()
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	add_child(viewport)
	var game=GAME.instantiate()
	viewport.add_child(game)
	var camera:=Camera2D.new()
	viewport.add_child(camera)
	camera.position=Vector2(25,0)
	camera.zoom=Vector2(6,6)
	camera.enabled=true
