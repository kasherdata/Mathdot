@tool
extends Node3D
class_name MathdotAirMotes
# Cosmetic GPU particle preset; separate opt-in from the mist field.
enum Kind {DUST,POLLEN,EMBERS,FIREFLIES,BREATH}
@export var kind:Kind=Kind.DUST
@export_range(1,512) var amount:int=80
@export var extents:Vector3=Vector3(2.,1.2,2.)
@export var active:bool=true
@export var breath_direction:Vector3=Vector3(0,0,-1)
@export_tool_button("Build motes") var build_action:Callable=build
var particles:GPUParticles3D
func _ready()->void:
 if not Engine.is_editor_hint():build()
func build()->void:
 if particles:remove_child(particles);particles.queue_free()
 particles=GPUParticles3D.new();particles.name="CosmeticMotes";particles.amount=clampi(amount,1,512);particles.lifetime=5.0 if kind!=Kind.BREATH else .7;particles.one_shot=kind==Kind.BREATH;particles.explosiveness=.95 if kind==Kind.BREATH else 0.;particles.preprocess=3. if kind!=Kind.BREATH else 0.;particles.visibility_aabb=AABB(-extents-Vector3.ONE*3,extents*2+Vector3.ONE*6)
 var m:=ParticleProcessMaterial.new();m.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_BOX;m.emission_box_extents=extents if kind!=Kind.BREATH else Vector3(.08,.04,.08);m.direction=Vector3(0,1,0) if kind==Kind.EMBERS else (breath_direction.normalized() if kind==Kind.BREATH and breath_direction.length_squared()>.0001 else Vector3(0,.25,1));m.spread=14. if kind==Kind.BREATH else 180.;m.initial_velocity_min=.12 if kind!=Kind.BREATH else .7;m.initial_velocity_max=.35 if kind!=Kind.BREATH else 1.2;m.gravity=Vector3(0,.15,0) if kind==Kind.EMBERS else Vector3.ZERO;m.scale_min=.65;m.scale_max=1.3
 var fade:=Gradient.new();fade.offsets=PackedFloat32Array([0.,.15,.75,1.]);fade.colors=PackedColorArray([Color(1,1,1,0),Color.WHITE,Color.WHITE,Color(1,1,1,0)]);var ramp:=GradientTexture1D.new();ramp.gradient=fade;m.color_ramp=ramp;particles.process_material=m
 var quad:=QuadMesh.new();var radius:=.045 if kind==Kind.DUST else (.065 if kind==Kind.POLLEN else (.23 if kind==Kind.BREATH else .045));quad.size=Vector2.ONE*radius
 var shade:=StandardMaterial3D.new();shade.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA;shade.billboard_mode=BaseMaterial3D.BILLBOARD_ENABLED;shade.vertex_color_use_as_albedo=true;shade.cull_mode=BaseMaterial3D.CULL_DISABLED
 var cs:Array[Color]=[Color(.83,.77,.61,.42),Color(.94,.79,.31,.58),Color(1.,.35,.08,.85),Color(.79,1.,.24,.8),Color(.87,.9,.91,.26)];shade.albedo_color=cs[kind]
 if kind==Kind.EMBERS or kind==Kind.FIREFLIES:shade.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED;shade.emission_enabled=true;shade.emission=cs[kind];shade.emission_energy_multiplier=1.4
 var radial:=Image.create(16,16,false,Image.FORMAT_RGBA8)
 for y in 16:
  for x in 16:
   var d:=Vector2((x+.5)/8.-1.,(y+.5)/8.-1.).length();radial.set_pixel(x,y,Color(1.,1.,1.,1.-smoothstep(.15,1.,d)))
 shade.albedo_texture=ImageTexture.create_from_image(radial);quad.material=shade;particles.draw_pass_1=quad;add_child(particles);particles.emitting=active and kind!=Kind.BREATH
func puff()->bool:
 if kind!=Kind.BREATH or particles==null:return false
 particles.restart();particles.emitting=true;return true
