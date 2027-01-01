extends SceneTree

var checks := 0
var failures := 0

func check(condition: bool, reason: String) -> void:
    checks += 1
    if not condition:
        failures += 1
        push_error(reason)

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var marks := MathdotGroundMarks.new()
    marks.automatic_update = false
    marks.resolution = 128
    marks.map_size = 30
    marks.footprint_half_life = 1000
    marks.grass_half_life = 1000
    marks.scorch_half_life = 1000
    marks.wet_half_life = 1000
    root.add_child(marks)
    marks.refresh()
    check(marks.get_active_cell_count() == 0, "new mark map not empty")
    check(marks.sample(Vector3.ZERO).footprint == 0.0, "new map had footprint")
    var target := Vector3(-1.124, 0, -0.345)
    check(marks.add_round_mark(target, MathdotGroundMarks.SCORCH, 0.80, 0.9), "stamp failed")
    marks.refresh()
    var original := float(marks.sample(target).scorch)
    check(original > 0.70, "original stamp weak")
    var original_origin := marks.get_window_origin()
    var observations := 0
    var offscreen := false
    for step in range(1001):
        marks.position.x = float(step) * 0.1
        marks.position.z = -0.031
        marks.refresh()
        var sample_value := marks.sample(target)
        check(is_equal_approx(sample_value.scorch, original), "world value changed outward at %d" % step)
        if sample_value.visible:
            observations += 1
        else:
            offscreen = true
    check(offscreen, "100 m motion never excluded original mark")
    check(observations > 100, "too few visible observations")
    for step in range(1000, -1, -1):
        marks.position.x = float(step) * 0.1
        marks.refresh()
        check(is_equal_approx(float(marks.sample(target).scorch), original), "world value changed return at %d" % step)
    check(marks.sample(target).visible, "mark not visible on return")
    marks.position.z = 0
    marks.refresh()
    check(marks.get_window_origin().is_equal_approx(original_origin), "original integer grid origin did not return")
    for step in range(101):
        marks.position.x = -float(step) * 1.0
        marks.refresh()
        check(is_equal_approx(float(marks.sample(target).scorch), original), "world value changed moving negative")
    marks.position = Vector3.ZERO
    marks.refresh()
    check(marks.sample(target).visible, "negative journey return failed")
    
    # Verify actual packed texture bytes in a raster context when available.
    # The headless dummy renderer can return no Image, so record that limit.
    var tex := marks.get_scalar_texture()
    var img := tex.get_image()
    # The headless renderer also ignores texture updates, so its picture stays old.
    if img != null and not img.is_empty() and DisplayServer.get_name() != "headless":
        var unit := marks.map_size / marks.resolution
        var pixel := Vector2i(floor((target.x - marks.get_window_origin().x) / unit),
            floor((target.z - marks.get_window_origin().y) / unit))
        check(absf(img.get_pixelv(pixel).b - original) <= 1.0 / 255.0, "packed scorch pixel moved")
        print("Texture image check executed")
    else:
        print("Texture image readback unavailable in this renderer")
    
    marks.clear_marks()
    marks.resolution = 1024
    marks.footprint_half_life = 2.0
    marks.grass_half_life = 4.0
    marks.scorch_half_life = 8.0
    marks.wet_half_life = 16.0
    var left := Vector3(-2, 0, 0)
    var right := Vector3(2, 0, 0)
    check(marks.add_footprint(left, Vector2(0, 1), true, 0.30, 0.44), "left stamp failed")
    check(marks.add_footprint(right, Vector2(0, 1), false, 0.30, 0.44), "right stamp failed")
    check(marks.sample(left).footprint > 0.5 and marks.sample(right).footprint > 0.5, "foot center missing")
    var offset := Vector3(0.075, 0, -0.035)
    var left_value := float(marks.sample(left + offset).footprint)
    var right_value := float(marks.sample(right + offset).footprint)
    check(absf(left_value - right_value) > 0.015, "opposite feet have no asymmetry")
    
    var point := Vector3.ZERO
    for kind in range(4):
        check(marks.add_round_mark(point, kind, 0.4, 0.8, Vector2(1, 0)), "round stamp refused")
    var before := marks.sample(point)
    marks.advance(2.0)
    var after := marks.sample(point)
    check(absf(after.footprint / before.footprint - 0.5) < 0.001, "footprint half-life")
    check(absf(after.grass / before.grass - pow(2.0, -0.5)) < 0.001, "grass half-life")
    check(absf(after.scorch / before.scorch - pow(2.0, -0.25)) < 0.001, "scorch half-life")
    check(absf(after.wet / before.wet - pow(2.0, -0.125)) < 0.001, "wet half-life")
    check(after.push.x > 0.4 and absf(after.push.y) < 0.001, "grass push direction")
    check(not marks.add_round_mark(point, MathdotGroundMarks.WET, -1.0), "negative radius admitted")
    check(not marks.add_round_mark(Vector3(INF, 0, 0), MathdotGroundMarks.SCORCH, 0.3), "nonfinite position admitted")

    marks.clear_marks()
    marks.resolution = 512
    var walkers: Array[Node3D] = []
    for i in range(50):
        var walker := Node3D.new()
        root.add_child(walker)
        walker.position = Vector3((i % 10 - 4.5) * 0.9, 0, (i / 10 - 2.0) * 0.9)
        walkers.append(walker)
        check(marks.register_character(walker, 0.27, 0.95, 0.1), "walker registration %d" % i)
    check(marks.get_character_count() == 50, "walker count")
    for walker in walkers:
        walker.position.z += 0.2
    marks.advance(0.1)
    for i in range(50):
        var value := marks.sample(walkers[i].position - Vector3(0, 0, 0.05))
        check(value.grass > 0.5, "walker %d left no independent mark" % i)
        check(value.push.y > 0.5 and absf(value.push.x) < 0.001, "walker %d direction" % i)
    for walker in walkers:
        marks.unregister_character(walker)
        walker.queue_free()
    check(marks.get_character_count() == 0, "unregister failed")
    marks.advance(360.0)
    check(marks.get_active_cell_count() == 0, "expired cells not pruned")
    # Old marks must never stop new ones, however crowded the map is.
    marks.resolution = 1024
    marks.map_size = 30.0
    marks.scorch_half_life = 1000.0
    marks.refresh()
    var spot := Vector3.ZERO
    for i in range(400):
        spot = Vector3(fmod(i * 3.7, 120.0) - 60.0, 0, fmod(i * 7.3, 120.0) - 60.0)
        check(marks.add_round_mark(spot, MathdotGroundMarks.SCORCH, 3.0), "mark %d refused on a crowded map" % i)
    check(marks.add_round_mark(Vector3.ZERO, MathdotGroundMarks.SCORCH, 1.0), "mark under the hero refused on a crowded map")
    marks.refresh()
    check(float(marks.sample(Vector3.ZERO).scorch) > 0.9, "mark under the hero lost on a crowded map")
    var include_resource := load("res://ground_marks.gdshaderinc") as ShaderInclude
    check(include_resource != null and include_resource.code.strip_edges() == marks.get_shader_include().code.strip_edges(), "packaged shader include differs from module")
    check(marks.get_shader_include().code.contains("mathdot_marks_dent_normal"), "missing shader source")
    print("Ground marks tests: %d checks, %d failures" % [checks, failures])
    quit(1 if failures else 0)
