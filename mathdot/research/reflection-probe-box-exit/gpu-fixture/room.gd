extends SceneTree
# Future actual native room smoke; not a candidate shader integration.
var root3d: Node3D
var subject: MeshInstance3D
var probe: ReflectionProbe
func _initialize() -> void: call_deferred("_run")
func add_box(pos: Vector3, dim: Vector3, color: Color) -> void:
	var inst:=MeshInstance3D.new()
	var mesh:=BoxMesh.new()
	mesh.size=dim;inst.mesh=mesh
	var material:=StandardMaterial3D.new()
	material.albedo_color=color
	material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	inst.material_override=material
	root3d.add_child(inst);inst.position=pos
func _run() -> void:
	if DisplayServer.get_name()=="headless":
		push_error("Actual rendered room requires a display and GPU");quit(1);return
	root3d=Node3D.new();root.add_child(root3d)
	root.size=Vector2i(320,240)
	add_box(Vector3(3.1,0,0),Vector3(.2,6.2,8.2),Color.RED)
	add_box(Vector3(-3.1,0,0),Vector3(.2,6.2,8.2),Color.GREEN)
	add_box(Vector3(0,3.1,0),Vector3(6.2,.2,8.2),Color.BLUE)
	add_box(Vector3(0,-3.1,0),Vector3(6.2,.2,8.2),Color.YELLOW)
	add_box(Vector3(0,0,4.1),Vector3(6.2,6.2,.2),Color(1,0,1))
	add_box(Vector3(0,0,-4.1),Vector3(6.2,6.2,.2),Color(0,1,1))
	probe=ReflectionProbe.new()
	probe.size=Vector3(6,6,8);probe.origin_offset=Vector3(.25,.125,-.5)
	probe.enable_box_projection=true
	probe.cull_mask=1;probe.update_mode=ReflectionProbe.UPDATE_ONCE
	root3d.add_child(probe)
	subject=MeshInstance3D.new()
	var mesh:=SphereMesh.new();mesh.radius=.75;mesh.height=1.5;subject.mesh=mesh
	var material:=StandardMaterial3D.new()
	material.metallic=1.0;material.roughness=.05;material.clearcoat_enabled=true
	material.clearcoat=1.0;material.clearcoat_roughness=.05
	subject.material_override=material
	subject.layers=2;root3d.add_child(subject)
	var camera:=Camera3D.new();root3d.add_child(camera);camera.current=true
	camera.cull_mask=3;camera.position=Vector3(0,0,3);camera.look_at(Vector3.ZERO)
	for _i in range(24): await RenderingServer.frame_post_draw
	var out: String=ProjectSettings.globalize_path("user://reflection_room")
	DirAccess.make_dir_recursive_absolute(out)
	var modes: Array[bool]=[true,false,true]
	for mode in range(modes.size()):
		probe.enable_box_projection=modes[mode]
		for phase in range(4):
			subject.position=Vector3(float(phase)*.45-.675,0,0)
			camera.position=Vector3(.11*float(phase),0,3);camera.look_at(subject.position)
			for _i in range(3): await RenderingServer.frame_post_draw
			var img:=root.get_texture().get_image()
			if img==null or img.is_empty():
				push_error("Empty rendered output");quit(1);return
			var err:=img.save_png(out+"/mode_%d_phase_%d.png"%[mode,phase])
			if err!=OK:
				push_error("Cannot save image");quit(1);return
	print("REFLECTION_ROOM_CAPTURED=12 native images at "+out)
	quit()
