extends Node2D

const SPEED := 120.0

var playing := false
var dice := 0

@onready var player: CharacterBody2D = $Player


func _ready() -> void:
	dice = randi_range(1, 1000000)
	$Start.pressed.connect(func() -> void: playing = true)
	$Coin.body_entered.connect(_on_coin)


func _on_coin(_body: Node2D) -> void:
	Score.coins += 1
	$Coin.queue_free()


func _physics_process(_delta: float) -> void:
	player.velocity.x = Input.get_axis(&"go_left", &"go_right") * SPEED if playing else 0.0
	player.move_and_slide()
