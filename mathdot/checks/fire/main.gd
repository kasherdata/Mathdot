extends Node3D
## godot --path mathdot/checks/fire -- fx=brazier        just look
##   fx=      brazier torch campfire ground pillar fireball explosion ring smoke
##            puff poison frost arcane, or none
##   look=    new (the node MathdotFire3D) or cards (what Godot offers by itself)
##   day=1    sun instead of moonlight
##   near=8   camera distance in meters (17 is a usual game camera)
##   at=0.4   seconds after the effect starts, when out= is given
##   out=a.png          one picture, then quit
##   times=0.1,0.4      several pictures instead of one: a-0.1.png, a-0.4.png
##   crop=1             a small window shows the middle of a 1920x1080 picture, dot for dot
##   clip=a_folder      pictures all the way until at=, 30 for each second
##   set=lift:3,smoke_color:445566,wind:1|0|0  changes properties of the node
##   block=wall         things in the way: wall (and a pillar), roof or room; shapes=mesh or hull instead of plain ones
##   many=8   that many of the effect, for frame times; time=1 prints them (bursts start again every 1.2 s); time=loop goes on

const Kit := preload("res://kit.gd")
const Cards := preload("res://cards.gd")
const Recipes := preload("res://recipes.gd")
const PRESETS: Dictionary[String, int] = {"brazier": 0, "pillar": 1, "fireball": 2, "explosion": 3, "ring": 4, "smoke": 5, "poison": 6}

var args: Dictionary[String, String] = {}
var spots: Array[Node3D] = []
var frame := 0
var walker: Node3D
var time := 0.0
var again := 0.0
var gpu := 0.0
var counted := 0
var times: Array[float] = []


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		var both: PackedStringArray = arg.split("=", true, 1)
		args[both[0]] = both[1] if both.size() > 1 else "1"
	Kit.build(self, args.get("day", "0") == "1")
	var fx: String = args.get("fx", "brazier")
	if args.has("block"):
		Kit.obstacles(self, args["block"], args.get("shapes", "plain"))
	var target := Vector3(0, 0.8, 0)
	var view := Kit.camera(self, target, float(args.get("near", "17")))
	if args.has("crop"):
		view.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(20.0)) * get_viewport().get_visible_rect().size.y / 1080.0))
	for text: String in args.get("times", "").split(",", false):
		times.append(float(text))
	Kit.person(self, Vector3(-1.9, 0, 1.6), Color(0.35, 0.1, 0.12), 0.6)
	Kit.person(self, Vector3(2.3, 0, 1.0), Color(0.12, 0.2, 0.32), -0.9)
	Kit.person(self, Vector3(3.1, 0, -1.6), Color(0.3, 0.27, 0.2), -1.9)
	if args.get("walk", "0") == "1":
		walker = Kit.person(self, Vector3(-3, 0, 0.1), Color(0.4, 0.34, 0.12), -PI / 2.0)
		walker.add_to_group(&"mathdot_stir")
	var many := int(args.get("many", "1"))
	for i in many:
		var at := Vector3.ZERO if i == 0 else Vector3(((i + 1) / 2) * 1.5 * (1 if i % 2 else -1), 0, -2.2 * (i % 3))
		_add(fx, at)
	if args.get("time", "0") == "1":
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)


func _add(fx: String, at: Vector3) -> void:
	if fx == "none":
		return
	var lift := 0.0
	if fx == "brazier":
		Kit.brazier(self, at)
		lift = 1.05
	elif fx == "torch":
		Kit.part(self, Kit.cylinder(0.03, 0.02, 1.4), Kit.stone(Color(0.3, 0.2, 0.1), 0.2, 4, false), at + Vector3(0, 0.7, 0))
		lift = 1.4
	elif fx == "fireball":
		lift = 1.1
	var spot := Node3D.new()
	add_child(spot)
	spot.position = at + Vector3(0, lift, 0)
	spots.append(spot)
	if args.get("look", "new") == "cards":
		Cards.make(spot, fx)
		return
	var node := ClassDB.instantiate(&"MathdotFire3D") as Node3D
	if node == null:
		push_error("This engine has no MathdotFire3D.")
		return
	node.call(&"apply_preset", PRESETS.get(fx, 0))
	var more: Dictionary = Recipes.MORE.get(fx, {})
	for key: String in more:
		node.set(key, more[key])
	for change: String in args.get("set", "").split(",", false):
		var pair: PackedStringArray = change.split(":")
		var old: Variant = node.get(pair[0])
		if old is Color:
			node.set(pair[0], Color.html(pair[1]))
		elif old is Vector3:
			var n: PackedFloat64Array = pair[1].split_floats("|")
			node.set(pair[0], Vector3(n[0], n[1], n[2]))
		else:
			node.set(pair[0], type_convert(pair[1].to_float(), typeof(old)))
	spot.add_child(node)


func _process(delta: float) -> void:
	time += delta
	if walker:
		walker.position.x = -3.0 + time * 3.0
	if args.get("fx", "") == "fireball":
		for spot in spots:
			spot.rotation.y = -PI / 2.0
			spot.position.x = -5.5 + time * 18.0 if args.has("out") or args.has("clip") else fmod(time * 18.0, 16.0) - 8.0
	if args.has("time"):
		again += delta
		if again > 1.2:
			again = 0.0
			for spot in spots:
				for node: Node in spot.get_children():
					if node.has_method(&"restart") and float(node.get(&"duration") if node.get(&"duration") != null else 0.0) > 0.0:
						node.call(&"restart")
		if time > 2.0:
			gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
			counted += 1
		if time > 7.0 and args["time"] == "1":
			print("GPU ms %.3f over %d pictures" % [gpu / counted, counted])
			get_tree().quit()
		return
	if not (args.has("out") or args.has("clip")):
		return
	frame += 1
	var last := time >= float(args.get("at", "1.0"))
	if not times.is_empty():
		last = false
		if time >= times[0] - 0.001:
			var moment: float = times.pop_front()
			last = times.is_empty()
			set_process(false)
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s-%s.png" % [args["out"].get_basename(), moment])
			if last:
				get_tree().quit()
			else:
				set_process(true)
		return
	if args.has("clip") and frame % 2 == 0:
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_jpg("%s/%04d.jpg" % [args["clip"], frame / 2], 0.93)
	if last:
		set_process(false)
		await RenderingServer.frame_post_draw
		if args.has("out"):
			get_viewport().get_texture().get_image().save_png(args["out"])
		get_tree().quit()
