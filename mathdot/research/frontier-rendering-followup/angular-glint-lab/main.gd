extends Control
const W := 96
const H := 32
const S := 40
const SHADER := preload("res://glint.gdshader")
const NAMES := ["Two known narrow directions", "Near-single strand", "Broad woven continuum", "Five equally spaced directions"]
var materials: Array[ShaderMaterial] = []
var phase := 0.0
var rho := 0.95
var animate := true
var info: Label

func angle(row: int, uv: Vector2, j: int) -> float:
	var u := (float(j) + 0.5) / float(S)
	var base := TAU * uv.x + 0.35 * sin(TAU * uv.y)
	var span := 0.65 + 0.25 * cos(TAU * uv.y)
	var cover := 0.5 + 0.42 * sin(TAU * uv.x + TAU * uv.y)
	match row:
		0: return base + (-span if u < cover else span)
		1: return base + 0.025 * sin(TAU * u + TAU * uv.y)
		2: return base + 1.2 * sin(TAU * u + TAU * uv.x) + 0.65 * sin(2.0 * TAU * u + TAU * uv.y)
		_: return base + floor(float(j * 5) / float(S)) * TAU / 5.0

func make_moments(row: int) -> Array[ImageTexture]:
	var a := Image.create_empty(W, H, false, Image.FORMAT_RGBAF)
	var b := Image.create_empty(W, H, false, Image.FORMAT_RGBAF)
	for y in range(H):
		for x in range(W):
			var uv := Vector2((float(x)+0.5)/W, (float(y)+0.5)/H)
			var m: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
			for j in range(S):
				var t := angle(row, uv, j)
				for k in range(4):
					var kt := float(k+1)*t
					m[k] += Vector2(cos(kt), sin(kt))/float(S)
			a.set_pixel(x,y,Color(m[0].x,m[0].y,m[1].x,m[1].y))
			b.set_pixel(x,y,Color(m[2].x,m[2].y,m[3].x,m[3].y))
	return [ImageTexture.create_from_image(a), ImageTexture.create_from_image(b)]

func _ready() -> void:
	var box := VBoxContainer.new()
	add_child(box)
	box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	box.add_theme_constant_override("separation", 5)
	var title := Label.new()
	title.text = "AXIAL ORIENTATION GLINT LAB | scalar toy response, not a hair BRDF"
	box.add_child(title)
	var controls := HBoxContainer.new()
	box.add_child(controls)
	info = Label.new()
	controls.add_child(info)
	var slider := HSlider.new()
	slider.custom_minimum_size.x = 260
	slider.min_value = 0.50
	slider.max_value = 0.998
	slider.step = 0.001
	slider.value = rho
	controls.add_child(slider)
	slider.value_changed.connect(func(v: float): rho=v)
	var pause := CheckButton.new()
	pause.text="Animate"
	pause.button_pressed=true
	pause.toggled.connect(func(on: bool): animate=on)
	controls.add_child(pause)
	var guard := CheckButton.new()
	guard.text="Tint AR fallbacks magenta"
	guard.toggled.connect(func(on: bool):
		for mat in materials:
			mat.set_shader_parameter("show_fallback",on))
	controls.add_child(guard)
	var header := HBoxContainer.new()
	box.add_child(header)
	for column_title in ["Fourier 4", "AR 4", "AUTHORED TAG: AR or Fourier", "REFERENCE: direct 40 samples"]:
		var l := Label.new()
		l.text=column_title
		l.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
		l.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		header.add_child(l)
	for row in range(4):
		var label := Label.new()
		label.text=NAMES[row]+(" | tag: narrow" if row<2 else " | tag: complex")
		box.add_child(label)
		var line := HBoxContainer.new()
		line.size_flags_vertical=Control.SIZE_EXPAND_FILL
		box.add_child(line)
		var tex := make_moments(row)
		for mode in range(4):
			var rect := ColorRect.new()
			rect.color=Color.WHITE
			rect.size_flags_horizontal=Control.SIZE_EXPAND_FILL
			rect.size_flags_vertical=Control.SIZE_EXPAND_FILL
			rect.custom_minimum_size=Vector2(10,90)
			var mat := ShaderMaterial.new()
			mat.shader=SHADER
			mat.set_shader_parameter("m01",tex[0])
			mat.set_shader_parameter("m23",tex[1])
			mat.set_shader_parameter("family",row)
			mat.set_shader_parameter("mode",mode)
			mat.set_shader_parameter("narrow_tag",row<2)
			rect.material=mat
			materials.append(mat)
			line.add_child(rect)
	print("ANGULAR_GLINT_LAB_MATERIALS=", materials.size())
	_process(0.0)

func _process(delta: float) -> void:
	if animate: phase=fmod(phase+0.8*delta,TAU)
	if is_instance_valid(info): info.text="Width rho=%.3f (higher = narrower) | " % rho
	for mat in materials:
		mat.set_shader_parameter("rho",rho)
		mat.set_shader_parameter("phase",phase)
