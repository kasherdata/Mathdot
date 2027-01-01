extends Node3D
const Importer=preload("res://bridge_import.gd")
func _ready()->void:
	var groups=JSON.parse_string(FileAccess.get_file_as_string("res://fixture/groups.json"))
	var r:=Importer.new().import_level("res://fixture/manifest.json",{"basis_confirmed":true,"approved_packages":["/Game/Original/Asym"],"group_static_components":groups})
	if not r.ok:
		push_error(str(r));get_tree().quit(2);return
	var compiled: Node3D=r.root
	add_child(compiled)
	print("BRIDGE_DEMO ",r.stats)
	var plane:=MeshInstance3D.new()
	var ground:=PlaneMesh.new();ground.size=Vector2(66,55)
	var mat:=StandardMaterial3D.new();mat.albedo_color=Color(.24,.32,.24);mat.roughness=.9
	ground.material=mat;plane.mesh=ground;plane.position=Vector3(29,-.03,-24)
	add_child(plane)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-35,30,0);sun.shadow_enabled=true
	add_child(sun)
	var world:=WorldEnvironment.new();world.environment=Environment.new()
	world.environment.background_mode=Environment.BG_COLOR;world.environment.background_color=Color(.16,.19,.23)
	world.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color=Color(.65,.72,.8);world.environment.ambient_light_energy=.5
	add_child(world)
	var cam:=Camera3D.new();add_child(cam);cam.current=true;cam.fov=50
	var target:=Vector3(29,.1,-24)
	var direction:=Vector3(.5,.7,.5).normalized()
	cam.position=target+direction*14;cam.look_at(target)
	if "--capture" in OS.get_cmdline_user_args():
		var output:=OS.get_environment("DOTS_ARTIFACT_DIR")
		if output.is_empty() or RenderingServer.get_current_rendering_method()!="forward_plus":
			push_error("Expected output folder and Forward+");get_tree().quit(2);return
		DirAccess.make_dir_recursive_absolute(output)
		for i in 5:
			var dist: float=[14,2,14,14,14][i]
			cam.position=target+direction.rotated(Vector3.UP,float(i)*.06)*dist;cam.look_at(target)
			for j in 3:
				await get_tree().process_frame
				await RenderingServer.frame_post_draw
			var img:=get_viewport().get_texture().get_image()
			if img==null or img.is_empty() or img.save_png(output.path_join("bridge_%d.png"%i))!=OK:
				push_error("Capture failed");get_tree().quit(2);return
		get_tree().quit()
