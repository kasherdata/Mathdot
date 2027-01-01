# SPDX-License-Identifier: MIT
extends Node3D
const Fixture=preload("fixture.gd")
var shot_dir:=""
func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	var fixture:=Fixture.new()
	var result:=fixture.populate(self,args.has("--reference"),args.has("--clean"))
	if not result.ok:
		push_error(result.error)
		get_tree().quit(1)
		return
	print("DEMO ",result)
	fixture.box(self,Vector3(0,-.12,0),Vector3(18,.24,10),fixture.material(Color(.28,.25,.18)))
	var sun:=DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees=Vector3(-47,-32,0)
	sun.shadow_enabled=true
	sun.light_energy=1.1
	var env:=WorldEnvironment.new()
	var e:=Environment.new()
	e.background_mode=Environment.BG_COLOR
	e.background_color=Color(.42,.53,.62)
	e.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color=Color(.76,.81,.86)
	e.ambient_light_energy=.55
	env.environment=e
	add_child(env)
	var camera:=Camera3D.new()
	add_child(camera)
	camera.position=Vector3(0,7,12.4) if not args.has("--close") else Vector3(2.2,2.8,4.8)
	camera.look_at(Vector3(0,1.25,0) if not args.has("--close") else Vector3(1.1,1.6,0))
	camera.fov=40
	camera.current=true
	for v in args:
		if v.begins_with("--shots="): shot_dir=v.substr(8)
	if not shot_dir.is_empty():
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var im:=get_viewport().get_texture().get_image()
		if im==null or im.save_png(shot_dir.path_join("ivy-clean.png" if args.has("--clean") else "ivy.png"))!=OK:
			push_error("Viewport picture failed")
			get_tree().quit(2)
			return
	if args.has("--once") or not shot_dir.is_empty(): get_tree().quit()
