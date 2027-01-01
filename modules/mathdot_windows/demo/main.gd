extends Node3D
const Fixture=preload("res://demo/window_fixture.gd")
var scene: Dictionary
var elapsed=0.0
var dusk_tick=0.0
func _ready() -> void:
	var native_mode=ClassDB.class_exists("MathdotWindow3D")
	if not native_mode and not "--reference" in OS.get_cmdline_user_args():
		push_error("MathdotWindow3D unavailable; pass --reference explicitly for stock Godot fixture")
		get_tree().quit(2)
		return
	scene=Fixture.build(self,native_mode,"--flat" in OS.get_cmdline_user_args())
	if "--record" in OS.get_cmdline_user_args():
		var file=FileAccess.open("res://visual/scene_records.json",FileAccess.WRITE)
		file.store_string(JSON.stringify(scene.records))
		file.close()
		print("RECORDED ",scene.windows.size()," actual mesh apertures, ",scene.records.size()," records")
		get_tree().quit()
func _process(delta: float) -> void:
	if scene.is_empty(): return
	elapsed+=delta
	dusk_tick+=delta
	if dusk_tick>=0.25 and elapsed<20.0:
		dusk_tick=0.0
		var dusk_value=smoothstep(0.0,14.0,elapsed)
		for window in scene.windows:
			if window.has_method("set_dusk"):
				window.set("dusk",dusk_value)
			else:
				var ctrl:Vector4=window.get_meta("control")
				ctrl.x=dusk_value
				window.set_instance_shader_parameter("room_control",ctrl)
	var camera:Camera3D=scene.camera
	var u=0.5+0.5*sin(elapsed*0.10)
	var z=3.0+11.0*u
	var x=10.0*sin(elapsed*0.15)
	camera.position=Vector3(x,2.1+5.0*u,z)
	camera.look_at(Vector3(x*0.8,2.8,0))
