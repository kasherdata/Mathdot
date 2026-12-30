extends Node3D
## Makes the pictures that cards.gd plays: 64 pictures of a flame in one sheet, a
## puff of smoke and a spark. That is how most games draw fire. The flame is one of
## MathdotFire3D seen from the front, so both sides of the comparison start equal.
##   godot --path mathdot/checks/fire --resolution 128x128 --fixed-fps 24 bake_cards.tscn

const SIDE := 128
var sheet := Image.create(SIDE * 8, SIDE * 8, false, Image.FORMAT_RGBA8)
var count := -30


func _ready() -> void:
	DirAccess.make_dir_absolute("res://cards")
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color.BLACK
	add_child(world)
	var view := Camera3D.new()
	view.projection = Camera3D.PROJECTION_ORTHOGONAL
	view.size = 1.0
	add_child(view)
	view.position = Vector3(0, 0.42, 5)
	var fire := ClassDB.instantiate(&"MathdotFire3D") as Node3D
	fire.set(&"light_energy", 0.0)
	fire.set(&"spark_count", 0)
	fire.set(&"fuel_smoke", 0.0)
	fire.set(&"flame_energy", 3.0)
	add_child(fire)

	var puff := Image.create(SIDE, SIDE, false, Image.FORMAT_RGBA8)
	var spark := Image.create(32, 32, false, Image.FORMAT_RGBA8)
	var noise := FastNoiseLite.new()
	noise.frequency = 0.018
	for y in SIDE:
		for x in SIDE:
			var d := (Vector2(x, y) / SIDE - Vector2(0.5, 0.5)).length() * 2.0
			var n: float = noise.get_noise_2d(x, y) * 0.9 + 0.5
			puff.set_pixel(x, y, Color(0.75 + n * 0.25, 0.75 + n * 0.25, 0.75 + n * 0.25, clampf((1.0 - d) * 1.6 * n, 0, 1)))
	for y in 32:
		for x in 32:
			var d := (Vector2(x, y) / 32.0 - Vector2(0.5, 0.5)).length() * 2.0
			spark.set_pixel(x, y, Color(1, 1, 1, pow(clampf(1.0 - d, 0, 1), 2.0)))
	puff.save_png("res://cards/puff.png")
	spark.save_png("res://cards/spark.png")


func _process(_delta: float) -> void:
	count += 1
	if count < 0:
		return
	var now := count
	await RenderingServer.frame_post_draw
	if now < 64:
		var picture := get_viewport().get_texture().get_image()
		picture.convert(Image.FORMAT_RGBA8)
		for y in SIDE:
			for x in SIDE:
				var c := picture.get_pixel(x, y)
				var a := maxf(c.r, maxf(c.g, c.b))
				picture.set_pixel(x, y, Color(c.r / maxf(a, 0.01), c.g / maxf(a, 0.01), c.b / maxf(a, 0.01), a))
		sheet.blit_rect(picture, Rect2i(0, 0, SIDE, SIDE), Vector2i(now % 8, now / 8) * SIDE)
	if now == 63:
		sheet.save_png("res://cards/flame.png")
		get_tree().quit()
