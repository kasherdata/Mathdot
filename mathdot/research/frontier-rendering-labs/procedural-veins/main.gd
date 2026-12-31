extends Control
const Math = preload("res://sidebands.gd")
const SHADER = preload("res://vein.gdshader")
var terms: Array
var mip: ImageTexture
var panels: Array[VBoxContainer] = []
var swatches: Array[ColorRect] = []
var materials: Array[ShaderMaterial] = []
var grid: GridContainer
var zoom: HSlider
var selector: OptionButton
var animate: CheckBox
var status: Label
var zoom_label: Label
var drift = Vector2.ZERO
var last_extent = -1.0
var last_sizes: Array[Vector2] = []
var elapsed = 0.0
var frame_count = 0

func _ready() -> void:
	terms=Math.build()
	mip=Math.make_texture(256)
	var outer=VBoxContainer.new()
	outer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	outer.add_theme_constant_override("separation",8)
	add_child(outer)
	var title=Label.new()
	title.text="MATHDOT  |  Fourier–Bessel procedural vein filter (experimental)"
	title.add_theme_font_size_override("font_size",22)
	outer.add_child(title)
	var controls=HBoxContainer.new()
	outer.add_child(controls)
	zoom_label=Label.new()
	controls.add_child(zoom_label)
	zoom=HSlider.new()
	zoom.min_value=0.5;zoom.max_value=128.0;zoom.step=0.25;zoom.value=12.0
	zoom.custom_minimum_size.x=300
	controls.add_child(zoom)
	animate=CheckBox.new();animate.text="Move material";animate.button_pressed=true;controls.add_child(animate)
	selector=OptionButton.new()
	for name in ["Compare all","Point sample only","8×8 numeric only","Analytic 64 only","Hardware mip only"]:
		selector.add_item(name)
	controls.add_child(selector)
	selector.item_selected.connect(_select)
	var uncapped=CheckBox.new();uncapped.text="Uncap / disable VSync for test";controls.add_child(uncapped)
	uncapped.toggled.connect(func(enabled): 
		Engine.max_fps=0 if enabled else 60
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED if enabled else DisplayServer.VSYNC_ENABLED))
	status=Label.new();outer.add_child(status)
	grid=GridContainer.new();grid.columns=2;grid.size_flags_vertical=Control.SIZE_EXPAND_FILL;outer.add_child(grid)
	for i in range(4):
		var panel=VBoxContainer.new();panel.size_flags_horizontal=Control.SIZE_EXPAND_FILL;panel.size_flags_vertical=Control.SIZE_EXPAND_FILL
		grid.add_child(panel);panels.append(panel)
		var label=Label.new();label.text=["POINT — no footprint filter","NUMERIC — 64 direct samples","ANALYTIC — 64 fixed sidebands","HARDWARE — 256px generated mip chain"][i];panel.add_child(label)
		var swatch=ColorRect.new();swatch.size_flags_horizontal=Control.SIZE_EXPAND_FILL;swatch.size_flags_vertical=Control.SIZE_EXPAND_FILL
		swatch.mouse_filter=Control.MOUSE_FILTER_IGNORE;panel.add_child(swatch);swatches.append(swatch)
		var mat=ShaderMaterial.new();mat.shader=SHADER;mat.set_shader_parameter("method",i);mat.set_shader_parameter("mip_texture",mip)
		swatch.material=mat;materials.append(mat);last_sizes.append(Vector2.ZERO)
	_select(0)

func _select(i:int)->void:
	grid.columns=2 if i==0 else 1
	for k in range(panels.size()):panels[k].visible=i==0 or i==k+1
	last_extent=-1.0
	elapsed=0.0;frame_count=0

func _process(delta:float)->void:
	if animate.button_pressed:
		drift=(drift+Vector2(0.13,0.08)*delta).posmod(1.0)
	var span=zoom.value
	zoom_label.text="Material extent %0.2f" % span
	for i in range(swatches.size()):
		if not panels[i].visible:continue
		var size=swatches[i].size
		if size.x<1 or size.y<1:continue
		# In this unrotated, axis-aligned affine fixture, pixel derivatives are
		# globally shared per panel. This is not perspective-correct UV filtering.
		var ext=Vector2(span,span*size.y/size.x)
		if last_extent!=span or last_sizes[i]!=size:
			var u=Vector2(ext.x/size.x,0)
			var v=Vector2(0,ext.y/size.y)
			var mat=materials[i]
			mat.set_shader_parameter("extent",ext)
			mat.set_shader_parameter("footprint_u",u)
			mat.set_shader_parameter("footprint_v",v)
			mat.set_shader_parameter("sidebands",Math.filtered(terms,u,v))
			last_sizes[i]=size
		materials[i].set_shader_parameter("offset",drift)
	last_extent=span
	elapsed+=delta;frame_count+=1
	if elapsed>=1.0:
		status.text="%0.1f FPS | %0.2f ms avg frame | choose one method for equal full-panel timing; hardware + vsync matter" % [frame_count/elapsed,1000.0*elapsed/frame_count]
		elapsed=0.;frame_count=0
