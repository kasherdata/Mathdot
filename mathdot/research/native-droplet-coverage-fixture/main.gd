extends Node

const CASE_DATA = "res://expected_reference.json"
const SHADER_PATH = "res://droplet_fixture.gdshader"
const PANEL = 128
const TILE = Vector2i(256, 168)
const COLS = 3
const PIXEL_COUNT_TOL = 12
const OVERLAP_COUNT_TOL = 12
const QUANTIZATION_TOL = 8 # 8/65535 in normalized coverage
const COVERAGE_GRID_TOL = 0.0025

var viewport: SubViewport
var cases: Array
var output_dir = "user://droplet_fixture"
var keep_open = false

func _ready():
    for arg in OS.get_cmdline_user_args():
        if arg.begins_with("--output="):
            output_dir = arg.substr(9)
        elif arg == "--keep-open":
            keep_open = true
    var raw = FileAccess.get_file_as_string(CASE_DATA)
    var parsed = JSON.parse_string(raw)
    if not parsed is Dictionary or not parsed.has("cases"):
        push_error("Missing or invalid expected_reference.json")
        get_tree().quit(2)
        return
    cases = parsed["cases"]
    var rows = int(ceil(float(cases.size()) / COLS))
    viewport = SubViewport.new()
    viewport.size = Vector2i(TILE.x * COLS, TILE.y * rows)
    viewport.disable_3d = true
    viewport.transparent_bg = false
    viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    add_child(viewport)
    var shader = load(SHADER_PATH)
    if shader == null:
        push_error("Shader could not load")
        get_tree().quit(2)
        return
    for idx in range(cases.size()):
        var c = cases[idx]
        var origin = tile_origin(idx)
        var mat = ShaderMaterial.new()
        mat.shader = shader
        mat.set_shader_parameter("contact_cos", float(c["c"]))
        mat.set_shader_parameter("view_cos", float(c["mu"]))
        mat.set_shader_parameter("pitch", float(c["p"]))
        mat.set_shader_parameter("azimuth", float(c["phi"]))
        var rect = ColorRect.new()
        rect.position = Vector2(origin)
        rect.size = Vector2(TILE)
        rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
        rect.material = mat
        viewport.add_child(rect)
        var label = Label.new()
        label.position = Vector2(origin + Vector2i(4, 146))
        label.text = str(c["id"]) + ("  FAST" if c["accepted"] else "  TRACE")
        label.add_theme_font_size_override("font_size", 12)
        label.mouse_filter = Control.MOUSE_FILTER_IGNORE
        viewport.add_child(label)
    var display = TextureRect.new()
    display.texture = viewport.get_texture()
    display.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    display.size = Vector2(viewport.size)
    display.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(display)
    # GPU fixture requires actual rendering, not dummy headless. Await multiple completed frames.
    for i in range(3):
        await get_tree().process_frame
        await RenderingServer.frame_post_draw
    evaluate()

func tile_origin(index: int) -> Vector2i:
    return Vector2i((index % COLS) * TILE.x, int(index / COLS) * TILE.y)

func lit(c: Color) -> bool:
    return c.r > 0.5

func is_overlap(c: Color) -> bool:
    return c.r > 0.8 and c.g < 0.2 and c.b > 0.8

func is_unsupported(c: Color) -> bool:
    return c.r > 0.8 and c.g < 0.2 and c.b < 0.2

func pixels_match(a: Color, b: Color) -> bool:
    return abs(a.r-b.r) < 0.1 and abs(a.g-b.g) < 0.1 and abs(a.b-b.b) < 0.1

func evaluate():
    var img: Image = viewport.get_texture().get_image()
    var report = {
        "fixture": "spherical_cap_droplet_coverage_shader",
        "gpu_readback": false,
        "adapter": RenderingServer.get_video_adapter_name(),
        "resolution": [viewport.size.x, viewport.size.y],
        "cases": [],
        "failures": []
    }
    if img == null or img.is_empty():
        report["failures"].append("Empty GPU readback; do not count as a pass")
        finish(report, null)
        return
    report["gpu_readback"] = true
    for idx in range(cases.size()):
        var c = cases[idx]
        var origin = tile_origin(idx)
        var hit_count = 0
        var overlap_count = 0
        var unsupported_count = 0
        var fallback_mismatch = 0
        var q = 0
        var route_fast = lit(img.get_pixelv(origin + Vector2i(4,140)))
        var calibration_ok = lit(img.get_pixelv(origin + Vector2i(12,140))) and not lit(img.get_pixelv(origin + Vector2i(20,140)))
        for b in range(16):
            if lit(img.get_pixelv(origin + Vector2i(b*8+4,132))):
                q |= 1 << b
        for y in range(PANEL):
            for x in range(PANEL):
                var a = img.get_pixelv(origin + Vector2i(x,y))
                if lit(a):
                    hit_count += 1
                if is_overlap(a):
                    overlap_count += 1
                if is_unsupported(a):
                    unsupported_count += 1
                if not route_fast:
                    var b = img.get_pixelv(origin + Vector2i(x+PANEL,y))
                    if not pixels_match(a,b):
                        fallback_mismatch += 1
        var problems = []
        var expected_q = int(round(clamp(float(c["analyticCoverage"]),0.0,1.0)*65535.0))
        var ref = c["grid128"]
        if not calibration_ok:
            problems.append("bit-strip calibration failed")
        if route_fast != bool(c["accepted"]):
            problems.append("guard route mismatch")
        if unsupported_count != 0:
            problems.append("bounded ray search unsupported")
        if abs(hit_count-int(ref["hits"])) > PIXEL_COUNT_TOL:
            problems.append("GPU explicit ray coverage differs from CPU trace")
        if abs(overlap_count-int(ref["overlap"])) > OVERLAP_COUNT_TOL:
            problems.append("GPU overlap differs from CPU trace")
        if route_fast:
            if abs(q-expected_q) > QUANTIZATION_TOL:
                problems.append("GPU analytic coverage differs from double reference")
            if abs(float(q)/65535.0-float(c["grid512"]["coverage"])) > COVERAGE_GRID_TOL:
                problems.append("GPU analytic coverage differs from high-resolution ray reference")
            if overlap_count != 0:
                problems.append("accepted overlap observed")
        elif q != 0 or fallback_mismatch != 0:
            problems.append("refused case did not retain full explicit trace")
        var item = {
            "id": c["id"],
            "route_fast": route_fast,
            "encoded_q": q,
            "decoded_coverage": float(q)/65535.0 if route_fast else null,
            "cpu_analytic_coverage": c["analyticCoverage"],
            "gpu_ray_hits": hit_count,
            "cpu_ray_hits": int(ref["hits"]),
            "gpu_overlaps": overlap_count,
            "cpu_overlaps": int(ref["overlap"]),
            "fallback_pixel_mismatches": fallback_mismatch,
            "unsupported_pixels": unsupported_count,
            "failures": problems
        }
        report["cases"].append(item)
        if not problems.is_empty():
            report["failures"].append({"id": c["id"], "problems": problems})
    finish(report,img)

func finish(report: Dictionary, img: Image):
    var absolute = ProjectSettings.globalize_path(output_dir)
    var err = DirAccess.make_dir_recursive_absolute(absolute)
    if err != OK:
        report["failures"].append("Cannot create output directory: " + str(err))
    if img != null:
        var image_error = img.save_png(absolute.path_join("atlas.png"))
        if image_error != OK:
            report["failures"].append("Cannot save atlas: " + str(image_error))
    var file = FileAccess.open(absolute.path_join("report.json"),FileAccess.WRITE)
    if file == null:
        report["failures"].append("Cannot save report")
    report["pass"] = report["failures"].is_empty()
    var json = JSON.stringify(report,"  ")
    if file != null:
        file.store_string(json)
        file.close()
    print(json)
    viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
    if not keep_open:
        get_tree().quit(0 if report["pass"] else 1)
