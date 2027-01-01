extends SceneTree
const Sync=preload("res://bridge_reimport.gd")
var camera:Camera3D
func _initialize()->void:call_deferred("run")
func marker(c:Color, size:Vector3)->MeshInstance3D:
	var n:=MeshInstance3D.new();var m:=BoxMesh.new();m.size=size
	var mat:=StandardMaterial3D.new();mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED;mat.albedo_color=c
	m.material=mat;n.mesh=m;return n
func capture(output:String,prefix:String)->bool:
	for i in 3:
		var target:=Vector3(.8,.4,-.3)
		camera.position=target+Vector3(.5,.65,.9).normalized().rotated(Vector3.UP,float(i)*.12)*([14.0,2.8,8.0][i])
		camera.look_at(target)
		for j in 4:
			await process_frame
			await RenderingServer.frame_post_draw
		var img:=get_root().get_texture().get_image()
		if img==null or img.is_empty() or img.save_png(output.path_join(prefix+"_%d.png"%i))!=OK:return false
	return true
func run()->void:
	if RenderingServer.get_current_rendering_method()!="forward_plus" or not ClassDB.class_exists("MathdotLevelBridge"):
		push_error("Require native Forward+ renderer");quit(2);return
	var output:=OS.get_environment("DOTS_ARTIFACT_DIR")
	if output.is_empty():push_error("Supply artifact dir");quit(2);return
	DirAccess.make_dir_recursive_absolute(output)
	var opts={"basis_confirmed":true,"approved_packages":["/Game/Original/Asym"],"group_static_components":JSON.parse_string(FileAccess.get_file_as_string("res://fixture/groups.json"))}
	var s:=Sync.new()
	var result:=s.import_tracked("res://fixture/manifest.json",opts)
	if not result.ok:push_error(str(result));quit(2);return
	var scene:=Node3D.new();get_root().add_child(scene)
	var compiled:Node3D=result.root;scene.add_child(compiled)
	# User-authored additions/edits to demonstrate stable identities through reload.
	var hand:=marker(Color(.12,.45,.94),Vector3(.4,.45,.4));hand.position=Vector3(.4,.23,.65);compiled.add_child(hand);hand.owner=compiled
	var edit:MeshInstance3D=null
	for n in compiled.get_children():
		if n is MeshInstance3D and n.has_meta("source_component"):
			edit=n;break
	if edit==null:push_error("Missing singleton fixture");quit(2);return
	var red:=StandardMaterial3D.new();red.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED;red.albedo_color=Color(.85,.12,.12)
	edit.material_override=red;edit.position.y+=.18
	var added:=marker(Color(.1,.8,.3),Vector3(.16,.16,.16));added.position=Vector3(0,.4,0);edit.add_child(added);added.owner=compiled
	var ground:=MeshInstance3D.new();var gp:=PlaneMesh.new();gp.size=Vector2(66,55)
	var gm:=StandardMaterial3D.new();gm.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED;gm.albedo_color=Color(.24,.27,.30);gp.material=gm;ground.mesh=gp;ground.position=Vector3(29,-.03,-24);scene.add_child(ground)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-35,30,0);sun.light_energy=.5;sun.set_param(Light3D.PARAM_INTENSITY,2000.0);scene.add_child(sun)
	var world:=WorldEnvironment.new();world.environment=Environment.new();world.environment.background_mode=Environment.BG_COLOR;world.environment.background_color=Color(.12,.16,.20)
	world.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;world.environment.ambient_light_color=Color(.65,.72,.8);world.environment.ambient_light_energy=.35;scene.add_child(world)
	camera=Camera3D.new();camera.fov=50;scene.add_child(camera);camera.current=true
	if not await capture(output,"reimport_before"):push_error("before pictures");quit(2);return
	# test_reimport.gd generates this original, changed source manifest inside fixture.
	var plan:=s.preview(compiled,"res://fixture/updated.json",opts)
	if not plan.ok:push_error(str(plan));quit(2);return
	var outcome:=s.apply(plan)
	if not outcome.ok:push_error(str(outcome));quit(2);return
	for n in outcome.retired:n.free()
	if edit.get_parent()!=compiled or hand.get_parent()!=compiled or added.get_parent()!=edit or edit.material_override!=red or outcome.stats.placed!=2001:
		push_error("hand edits or updated placement lost");quit(2);return
	print("BRIDGE_REIMPORT_DEMO ",outcome.stats," conflict_count=",outcome.conflicts.size()," updated_or_added=",outcome.updated_or_added)
	if not await capture(output,"reimport_after"):push_error("after pictures");quit(2);return
	quit(0)
