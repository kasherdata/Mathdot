extends SceneTree

var checks := 0
var failures := 0
var world := Node3D.new()
var anchor := Node3D.new()
var rain: MathdotRain

func _initialize() -> void:
    call_deferred("_run")

func expect(condition: bool, label: String) -> void:
    checks += 1
    if not condition:
        failures += 1
        push_error("FAIL: " + label)

func collider(at: Vector3, dims: Vector3, layer: int = 1) -> StaticBody3D:
    var body := StaticBody3D.new()
    body.collision_layer = layer
    body.collision_mask = 0
    var collision := CollisionShape3D.new()
    var box := BoxShape3D.new()
    box.size = dims
    collision.shape = box
    body.add_child(collision)
    world.add_child(body)
    body.position = at
    return body

func ticks(n: int) -> void:
    for i in n:
        await physics_frame
    await process_frame

func wait_map() -> void:
    for i in 48:
        await ticks(1)
        if rain.is_depth_ready():
            # Physics callbacks can follow physics_frame, so observe the whole tick.
            await ticks(1)
            return
    expect(false, "depth picture becomes ready")

func roof_checks() -> void:
    for x in [-1.75, -0.25, 0.25, 1.75]:
        var p := Vector3(x, 0, 0.25)
        var d := rain.get_depth_at(p)
        expect(d.scanned and d.valid, "roof interior scanned " + str(x))
        expect(absf(float(d.height) - 3.2) < 0.02, "roof surface height " + str(x))
        expect(not rain.is_exposed(p), "floor dry beneath roof " + str(x))
        expect(rain.is_exposed(Vector3(x, 3.2, 0.25)), "roof top exposed " + str(x))
        for t in [0.0, 0.13, 0.27, 0.39, 0.52, 0.78, 1.0, 1.18]:
            var drop := rain.get_drop_at(p, t)
            if drop.visible:
                expect(drop.bottom.y >= 3.2 - 0.02, "no fall below roof")
                expect(drop.top.y <= rain.ceiling_y + 0.0001, "streak top clipped to ceiling")
                expect(drop.bottom.distance_to(drop.top) <= rain.fall_speed * rain.shutter_time + 0.0001, "shutter bounds length")
    for x in [-2.25, 2.25, -3.25, 3.25]:
        var p := Vector3(x, 0, 0.25)
        var d := rain.get_depth_at(p)
        expect(d.scanned and d.valid, "yard scanned " + str(x))
        expect(absf(float(d.height)) < 0.02, "yard ground height " + str(x))
        expect(rain.is_exposed(p), "yard wet outside roof " + str(x))

func _run() -> void:
    root.add_child(world)
    world.add_child(anchor)
    anchor.name = "Anchor"
    collider(Vector3(0, -0.1, 0), Vector3(50, 0.2, 50))
    var roof := collider(Vector3(0, 3.1, 0), Vector3(4, 0.2, 5))
    collider(Vector3(5, 2.7, -2.0), Vector3(2, 0.2, 2))
    collider(Vector3(4.1, 1.3, -2.0), Vector3(0.2, 2.6, 2))
    collider(Vector3(5.9, 1.3, -2.0), Vector3(0.2, 2.6, 2))
    var moving := collider(Vector3(3.25, 0.7, 1.25), Vector3(0.8, 1.4, 0.8), 2)

    rain = MathdotRain.new()
    rain.name = "Rain"
    rain.grid_size = 32
    rain.span = 16.0
    rain.ceiling_y = 8.0
    rain.floor_y = -2.0
    rain.scan_budget = 128
    rain.rain_amount = 1.0
    rain.wet_time = 0.5
    rain.dry_time = 0.5
    rain.follow_target = NodePath("../Anchor")
    world.add_child(rain)
    await wait_map()
    expect(rain.is_depth_ready(), "initial map ready")
    expect(rain.get_depth_texture() != null, "depth texture exists")
    expect(rain.get_depth_texture().get_width() == 32, "raster dimensions")
    roof_checks()
    expect(not rain.is_exposed(Vector3(5.25, 0, -2.25)), "arch underside dry")
    expect(rain.is_exposed(Vector3(5.25, 2.8, -2.25)), "arch top exposed")
    expect(not rain.is_exposed(Vector3(99, 0, 99)), "outside window dry")
    var p := Vector3(1.75, 0, 0.25)
    var sample: Vector2 = rain.get_depth_at(p).sample_xz
    var drop_states: Array[Dictionary] = []
    for t in [0.0, 0.23, 0.51, 0.77, 1.11, 1.35]:
        drop_states.append(rain.get_drop_at(p, t))
    var saw_full_shutter := false
    for i in 40:
        var drop := rain.get_drop_at(Vector3(2.25, 0, 0.25), i * 0.04)
        if drop.visible and drop.top.y < rain.ceiling_y - 0.01:
            saw_full_shutter = true
            expect(absf(drop.bottom.distance_to(drop.top) - rain.fall_speed * rain.shutter_time) < 0.0001, "exact full streak length")
    expect(saw_full_shutter, "full shutter intervals tested")
    var origin0 := rain.get_map_origin()
    var rays0 := rain.get_total_scan_rays()
    await ticks(3)
    expect(rain.get_total_scan_rays() == rays0, "stationary map does not rescan")
    anchor.position.x = 0.1
    await ticks(3)
    expect(rain.get_map_origin() == origin0, "subcell camera motion does not move map")
    expect(rain.get_total_scan_rays() == rays0, "subcell camera motion no rescan")

    for center in [Vector3(0.6, 0, 0.0), Vector3(2.2, 0, 1.2), Vector3(-1.25, 0, -0.6), Vector3(-2.2, 0, 1.2), Vector3.ZERO]:
        var before := rain.get_total_scan_rays()
        anchor.position = center
        await wait_map()
        roof_checks()
        expect(rain.get_depth_at(p).sample_xz == sample, "same world sample after camera move " + str(center))
        var i := 0
        for t in [0.0, 0.23, 0.51, 0.77, 1.11, 1.35]:
            expect(rain.get_drop_at(p, t) == drop_states[i], "same actual drop state at fixed time after camera move")
            i += 1
        expect(rain.get_total_scan_rays() - before < 32 * 32, "overlap reuses depth samples " + str(center))

    var moving_position := Vector3(3.25, 0, 1.25)
    var moving_hit := rain.get_depth_at(moving_position)
    expect(moving_hit.impact_valid and absf(moving_hit.impact_position.y - 1.4) < 0.02, "actual exposed moving collider gets rain")
    moving.position = Vector3(0.25, 0.7, 0.25)
    await ticks(4)
    moving_hit = rain.get_depth_at(Vector3(0.25, 0, 0.25))
    expect(absf(moving_hit.impact_position.y - 3.2) < 0.02, "roof intercepts rain before moving collider")
    expect(absf(rain.get_depth_at(moving_position).impact_position.y) < 0.02, "departed moving collider no stale impact")
    expect(rain.get_visible_streaks() > 0, "rain visual buffer has instances")
    var splash_seen := false
    var drip_seen := false
    for i in 20:
        await ticks(1)
        splash_seen = splash_seen or rain.get_visible_splashes() > 0
        drip_seen = drip_seen or rain.get_visible_drips() > 0
    expect(splash_seen, "actual collider splash instances")
    expect(drip_seen, "edge drip instances")

    var wet := rain.get_wetness()
    expect(wet > 0.0 and wet < 1.0, "gradual wetting")
    rain.rain_amount = 0.0
    await ticks(20)
    expect(rain.get_wetness() < wet and rain.get_wetness() > 0.0, "gradual drying")
    expect(rain.get_visible_streaks() == 0, "rain off hides streaks")

    roof.position.x = -6
    rain.invalidate_depth()
    expect(not rain.is_depth_ready(), "explicit invalidation")
    expect(not rain.is_exposed(Vector3(0.25, 0, 0.25)), "invalid depth conservatively dry")
    await wait_map()
    expect(rain.is_exposed(Vector3(0.25, 0, 0.25)), "moved roof no stale static cover")
    rain.grid_size = 24
    await wait_map()
    expect(rain.get_depth_texture().get_width() == 24, "resize regenerates depth texture")
    rain.enabled = false
    expect(rain.get_wetness() == 0.0 and not rain.is_exposed(Vector3.ZERO), "disable clears wetness")
    var result := {"checks": checks, "failures": failures}
    print("MATHDOT_RAIN_NATIVE ", JSON.stringify(result))
    quit(1 if failures else 0)

