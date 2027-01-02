extends Node3D
## Optional authored presets. Native timing/light class is required unless reference explicitly enabled.
const AuthoredFour=preload("spell_authored_four.gd")
const Reference=preload("timing_reference.gd")
const Builder=preload("mesh_builder.gd")
const GeometryShader=preload("geometry.gdshader")
const ShockShader=preload("shock.gdshader")
const ShieldShader=preload("shield.gdshader")
const NAMES=["Shockwave","Ward","Prism beam","Arcane orb","Rune seal","Shadow portal","Soul wisps","Blood motes","Ice bloom","Stone surge","Holy light","Poison motes"]
const TINTS=[Color(.55,.86,1),Color(.24,.55,1),Color(.8,.35,1),Color(.3,.7,1),Color(1,.65,.16),Color(.54,.18,1),Color(.2,1,.82),Color(1,.08,.13),Color(.55,.9,1),Color(1,.5,.12),Color(1,1,1),Color(.45,1,.16)]
static var cache:Dictionary={}
@export_range(0,11) var kind:=0
@export_range(0,2) var quality:=1
@export_range(.1,25) var light_radius:=3.8
@export_range(.01,20) var light_energy:=3.0
@export var cast_shadows:=false
## Opt-in four-effect visual repair; other eight retain the existing preset.
@export var authored_four:=false
var authored:Node3D
var authored_seed:int
@export var allow_reference:=false
@export var target_along_positive_z:=false
var last_error:=""
var timing:Node3D
var body:MeshInstance3D
var overlay:MeshInstance3D
var body_material:ShaderMaterial
var overlay_material:ShaderMaterial
var active:=false
var impact_direction:=Vector3.FORWARD
func _ready():set_process(false)

func active_tint()->Color:
	return Color(1.0,.36,.08) if authored_four and kind==3 else (Color(1.0,.87,.54) if authored_four and kind==10 else TINTS[kind])

func prepare()->bool:
	if timing!=null:
		last_error="Already prepared; create a new node to change preset"
		return false
	if kind<0 or kind>=NAMES.size() or quality<0 or quality>2:
		last_error="Invalid spell kind or quality";return false
	if ClassDB.class_exists("MathdotSpellFX3D"):
		timing=ClassDB.instantiate("MathdotSpellFX3D")
	elif allow_reference:
		timing=Reference.new()
	else:
		last_error="Native MathdotSpellFX3D required";return false
	add_child(timing)
	timing.manual=true;timing.quality=quality;timing.tint=active_tint()
	if not timing.prepare_light():last_error="Unable to preallocate light";return false
	timing.light_radius=light_radius;timing.light_energy=light_energy;timing.shadows=cast_shadows
	var key:=Vector2i(kind,quality)
	if not cache.has(key):
		cache[key]=Builder.new().make(kind,quality)
	body=MeshInstance3D.new();add_child(body);body.mesh=cache[key]
	body.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	body_material=ShaderMaterial.new();body_material.shader=GeometryShader
	body.material_override=body_material
	body_material.set_shader_parameter("effect_kind",kind)
	body_material.set_shader_parameter("tint",TINTS[kind])
	if target_along_positive_z: body.rotate_y(PI)
	body.hide()
	if (kind==0 and quality>0) or kind==1:
		overlay=MeshInstance3D.new();add_child(overlay)
		overlay.mesh=Builder.new().sphere()
		overlay.position=Vector3.UP*(.5 if kind==0 else .65)
		overlay.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		overlay_material=ShaderMaterial.new();overlay_material.shader=ShockShader if kind==0 else ShieldShader
		overlay_material.set_shader_parameter("tint",TINTS[kind]);overlay.material_override=overlay_material
		overlay.hide()
	if authored_four and kind in [0,3,8,10]:
		authored=AuthoredFour.new();add_child(authored);authored.build(kind,quality)
	return true

func start_spell(p_seed:=0,gather:=.35,release:=.2,hit:=.16,fade:=.75,manual_mode:=false)->bool:
	if timing==null:last_error="Prepare during scene loading first";return false
	if not timing.start(gather,release,hit,fade,p_seed):
		last_error="Invalid effect timing/tree";return false
	active=true
	var light:OmniLight3D=timing.get_spell_light()
	light.position=Vector3.UP*.75
	authored_seed=p_seed
	if authored:
		authored.show()
	else:
		body.show();if overlay:overlay.show()
	set_process(not manual_mode)
	_update_visual()
	return true

func set_impact_direction(v:Vector3)->bool:
	if not v.is_finite() or v.length_squared()<.00001:return false
	impact_direction=v.normalized()
	return true

func stop_spell():
	if timing:timing.stop()
	active=false;set_process(false)
	if body:body.hide()
	if overlay:overlay.hide()
	if authored:authored.hide()
func advance_seconds(dt:float)->bool:
	if not active:return false
	if not timing.advance_seconds(dt):return false
	if not timing.is_active():stop_spell();return true
	_update_visual();return true
func _process(delta:float):advance_seconds(delta)

func _update_visual():
	var s:float=timing.get_scale_factor()
	var p:int=timing.get_phase()
	var u:float=timing.get_progress()
	var elapsed:float=timing.get_elapsed()
	var alpha:float=timing.get_alpha()
	var energy:float=timing.get_current_energy()/light_energy
	if authored:
		authored.update_visual(p,u,elapsed,alpha,authored_seed)
		return
	body.scale=Vector3.ONE*s
	if kind in [3,5,6]:
		body.rotation.y=elapsed*.8+(PI if target_along_positive_z else 0.0)
	body_material.set_shader_parameter("stage",p);body_material.set_shader_parameter("progress",u)
	body_material.set_shader_parameter("elapsed",elapsed);body_material.set_shader_parameter("opacity",alpha)
	body_material.set_shader_parameter("energy",energy)
	if overlay:
		overlay.scale=Vector3.ONE*s*(1.45 if kind==0 else 1.31)
		overlay_material.set_shader_parameter("opacity",alpha)
		if kind==1:
			overlay_material.set_shader_parameter("impact_direction",impact_direction)
			overlay_material.set_shader_parameter("impact",1.0-u if p>=2 else 0.0)

