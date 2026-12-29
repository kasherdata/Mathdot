extends SceneTree
# Loads the scene the tools wrote and uses it as a game would.

var failures: Array[String] = []
var checks := 0


func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var scene: Node = load("res://mathdot_owned_scene.tscn").instantiate()
	root.add_child(scene)
	var player: CharacterBody3D = scene.get_node("Course/Player")
	var goal: Area3D = scene.get_node("Course/Goal")
	var entered: Array[Node3D] = []
	goal.body_entered.connect(func(body: Node3D) -> void: entered.append(body))
	var landed := -1
	for tick in 120:
		player.velocity.y -= 9.8 / 60.0
		player.move_and_slide()
		if landed < 0 and player.is_on_floor():
			landed = tick
		await physics_frame
	expect(landed > 0, "player falls and lands")
	expect(absf(player.position.y - 0.9) < 0.01, "stands on the floor at %f" % player.position.y)
	expect(entered.count(player) == 1, "goal area sees the player once: " + str(entered))
	var space := scene.get_viewport().world_3d.direct_space_state
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(5, 5, 0), Vector3(5, -5, 0)))
	var up: Vector3 = Basis.from_euler(Vector3(0, 0.7, 0.35)).y
	expect(hit.get("collider") == scene.get_node("Course/Ramp") and hit["normal"].is_equal_approx(up), "ramp has its slope: " + str(hit.get("normal")))
	hit = space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(-8, 1, -4), Vector3(8, 1, -4)))
	expect(hit.get("collider") == scene.get_node("Course/Pillar") and absf(hit["position"].x + 4.5) < 0.01, "pillar has its radius")
	expect(root.get_camera_3d() == scene.get_node("Course/Eye"), "camera in use")
	print("MATHDOT_OWNED_3D_PLAY=" + JSON.stringify({"checks": checks, "failures": failures, "landed": landed, "y": player.position.y}))
	quit(0 if failures.is_empty() else 1)
