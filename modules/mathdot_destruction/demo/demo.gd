extends Node3D
var blocks: MathdotBreakaway
var control: MathdotBreakaway
var step: int=0
var frames: Array=[]
var recording: bool=false
var dust: GPUParticles3D

func _ready() -> void:
	var reference=OS.get_cmdline_user_args().has("--reference")
	recording=OS.get_cmdline_user_args().has("--record")
	BreakawayFixture.floor_for(self)
	control=BreakawayFixture.arch(self, Vector3(-2.5,0,0),reference)
	blocks=BreakawayFixture.arch(self, Vector3(2.5,0,0),reference)
	blocks.released_piece.connect(_dust)
	dust=GPUParticles3D.new()
	dust.amount=48
	dust.lifetime=1.2
	dust.one_shot=true
	dust.emitting=false
	var particle=ParticleProcessMaterial.new()
	particle.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_BOX
	particle.emission_box_extents=Vector3(0.3,0.1,0.3)
	particle.direction=Vector3.UP
	particle.spread=65.0
	particle.initial_velocity_min=0.3
	particle.initial_velocity_max=1.25
	particle.gravity=Vector3(0,-0.3,0)
	particle.scale_min=0.3
	particle.scale_max=1.0
	dust.process_material=particle
	var quad=QuadMesh.new()
	quad.size=Vector2(0.12,0.12)
	var pmat=StandardMaterial3D.new()
	pmat.albedo_color=Color(0.48,0.42,0.34,0.35)
	pmat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	pmat.billboard_mode=BaseMaterial3D.BILLBOARD_ENABLED
	pmat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	quad.material=pmat
	dust.draw_pass_1=quad
	add_child(dust)
	var light=DirectionalLight3D.new()
	light.rotation_degrees=Vector3(-45,-32,0)
	light.shadow_enabled=true
	add_child(light)
	var cam=Camera3D.new()
	add_child(cam)
	cam.position=Vector3(0,7.0,12.6)
	cam.look_at(Vector3(0,1.4,0))
	cam.fov=48.0

func _dust(index: int) -> void:
	if not dust.emitting:
		dust.global_position=blocks.pieces[index].global_position
		dust.restart()
		dust.emitting=true

func _physics_process(_delta: float) -> void:
	step+=1
	if step==60:
		blocks.release_event(0)
	if recording and step in [30,70,90,110,150,270,420]:
		frames.append({"step":step,"pieces":BreakawayFixture.capture(control)+BreakawayFixture.capture(blocks)})
	if recording and step==420:
		var file=FileAccess.open("user://breakaway_frames.json",FileAccess.WRITE)
		file.store_string(JSON.stringify(frames))
		print("Actual physics fixture frames: ", frames.size())
		get_tree().quit()
