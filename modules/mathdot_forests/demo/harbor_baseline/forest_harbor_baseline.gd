extends "res://showcase.gd"
## Original forest only. No shader/material change and no candidate feature.
const SPECIES := {0:"oak",2:"palm",4:"pine",5:"dead",6:"bush"}
const HEIGHTS := {0:7.0,2:7.0,4:8.0,5:6.0,6:2.0}
const DISTANCES := [88.0,90.25,100.0,109.75,112.0]
const ANGLES := [Vector2(0,35),Vector2(22.5,52.5)]
const MODE_NAMES := ["ordinary_geometry","old_picture"]
const NEAR_POSITIONS := {0:Vector3(-7,0,4),4:Vector3(7,0,4),6:Vector3(-7.8,0,8)}
const CONTEXT_Z := {0:-8.0,2:0.0,4:8.0,5:16.0}
var pairs:Dictionary={}
var base_children:Array[Node3D]=[]
var records:Array=[]
var checks:=0
var failed:=false
var out_dir: String
var extension:MeshInstance3D
var capture_pass:String
var identities:Dictionary={}

func need(ok:bool,label:String)->bool:
	checks+=1
	if not ok:
		failed=true;push_error("FOREST_BASELINE_REFUSED "+label);get_tree().quit(2)
	return ok
func vec(v:Vector3)->Array:return [v.x,v.y,v.z]
func aabb_data(a:AABB)->Array:return [vec(a.position),vec(a.size)]
func transform(t:Transform3D)->Array:return [vec(t.origin),vec(t.basis.x),vec(t.basis.y),vec(t.basis.z)]
func signature(data:Variant)->String:
	var h:=HashingContext.new();h.start(HashingContext.HASH_SHA256)
	h.update(var_to_bytes(data))
	return h.finish().hex_encode()

func geometry_signature(tree:MeshInstance3D)->Array:
	var mesh:=tree.mesh as ArrayMesh
	var surfaces:Array=[]
	for i in mesh.get_surface_count():
		var arr:=mesh.surface_get_arrays(i)
		var info:Dictionary=mesh._get_surfaces()[i]
		surfaces.append({"arrays_sha256":signature(arr),"lods_sha256":signature(info.get("lods",[])),"indices":mesh.surface_get_array_index_len(i),"vertices":mesh.surface_get_array_len(i)})
	return surfaces
func mesh_center(tree:MeshInstance3D)->Vector3:
	var m:=tree.mesh.surface_get_material(0) as ShaderMaterial
	return m.get_shader_parameter("center")
func projected_box(tree:MeshInstance3D)->Array:
	var bbox:=tree.get_aabb()
	var lo:=Vector2(INF,INF);var hi:=Vector2(-INF,-INF)
	for i in 8:
		var pos:=tree.global_transform*bbox.get_endpoint(i)
		if camera.is_position_behind(pos): return []
		var screen:=camera.unproject_position(pos)
		lo=lo.min(screen);hi=hi.max(screen)
	return [[lo.x,lo.y],[hi.x,hi.y]]

func bake_pair(kind:int)->bool:
	var both:Array[MeshInstance3D]=[]
	for mode in 2:
		var t:=ClassDB.instantiate("MathdotForestTree3D") as MeshInstance3D
		if not need(t!=null,"native tree class "+str(kind)):return false
		add_child(t);t.name=String(SPECIES[kind])+"_"+MODE_NAMES[mode]
		t.set("species",kind);t.set("tree_seed",1234);t.set("height",HEIGHTS[kind])
		t.set("atlas_size",96);t.set("picture_enabled",mode==1)
		t.set("lod_start",90.0);t.set("lod_end",110.0);t.set("wind_strength",0.0);t.set("leaf_loss",0.0)
		if not need(bool(t.call("bake")),"native bake "+t.name+" "+str(t.call("get_last_error"))):return false
		if not need(t.mesh is ArrayMesh and t.mesh.get_surface_count()==(1 if kind==5 else 2),"actual native geometry "+t.name):return false
		var picture:=t.get_node_or_null("ForestPicture") as MeshInstance3D
		if not need((picture!=null)==(mode==1),"actual card child selection"):return false
		var m:=t.mesh.surface_get_material(0) as ShaderMaterial
		if not need(m!=null and bool(m.get_shader_parameter("use_picture"))==(mode==1),"native shader selection"):return false
		if mode==1:
			var c:=picture.mesh.surface_get_material(0) as ShaderMaterial
			var ca:=c.get_shader_parameter("color_atlas") as Texture2D
			var na:=c.get_shader_parameter("normal_atlas") as Texture2D
			if not need(ca!=null and na!=null and ca.get_size()==Vector2(768,288) and na.get_size()==Vector2(768,288),"actual atlas dimensions"):return false
			if not need(is_equal_approx(t.visibility_range_end,110.0) and is_equal_approx(picture.visibility_range_begin,90.0) and picture.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,"actual visibility/card shadow policy"):return false
		else:
			if not need(is_zero_approx(t.visibility_range_end),"ordinary geometry range"):return false
		t.hide();both.append(t)
	var a:=geometry_signature(both[0]);var b:=geometry_signature(both[1])
	if not need(a==b and mesh_center(both[0]).is_equal_approx(mesh_center(both[1])),"identical baked mesh arrays and LODs"):return false
	pairs[kind]=both
	identities[str(kind)]={"species":SPECIES[kind],"seed":1234,"nominal_height":HEIGHTS[kind],"ordinary_geometry":a,"old_picture_geometry":b,"local_shader_center":vec(mesh_center(both[0])),"local_aabb":aabb_data(both[0].get_aabb()),"atlas":[768,288],"tile":96}
	return true

func hide_trees()->void:
	for both in pairs.values():
		for tree in both:tree.hide()
func choose(kind:int,mode:int,position:Vector3)->MeshInstance3D:
	var both:Array=pairs[kind]
	for i in 2:
		both[i].position=position;both[i].rotation=Vector3.ZERO;both[i].scale=Vector3.ONE
		both[i].visible=(mode==i)
	return both[mode] if mode>=0 else both[0]
func tree_state(kind:int,mode:int)->Dictionary:
	var tree:MeshInstance3D=pairs[kind][mode if mode>=0 else 0]
	var center:=tree.global_transform*mesh_center(tree)
	var p:=tree.get_node_or_null("ForestPicture") as MeshInstance3D
	var direction:=(tree.global_transform.affine_inverse()*camera.global_position-mesh_center(tree)).normalized()
	return {"species":SPECIES[kind],"kind":kind,"native_class":tree.get_class(),"seed":tree.get("tree_seed"),"nominal_height":tree.get("height"),"position":vec(tree.global_position),"transform":transform(tree.global_transform),"visible":tree.is_visible_in_tree(),"picture_enabled":tree.get("picture_enabled"),"tree_range_end":tree.visibility_range_end,"card_exists":p!=null,"card_visible_node":p!=null and p.is_visible_in_tree(),"card_range_begin":p.visibility_range_begin if p else 0.0,"card_shadow_setting":int(p.cast_shadow) if p else -1,"center":vec(center),"camera_center_distance":camera.global_position.distance_to(center),"camera_local_direction":vec(direction),"projected_aabb_pixels":projected_box(tree),"wind_strength":tree.get("wind_strength"),"leaf_loss":tree.get("leaf_loss")}
func draw(filename:String,metadata:Dictionary,kinds:Array,mode:int)->bool:
	for j in (5 if capture_pass=="beauty" else 3):
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
	var img:=get_viewport().get_texture().get_image()
	var path:=out_dir.path_join(filename)
	if not need(img!=null and not img.is_empty() and img.get_size()==Vector2i(960,540) and not FileAccess.file_exists(path) and img.save_png(path)==OK,"actual viewport "+filename):return false
	metadata.filename=filename;metadata.sha256=FileAccess.get_sha256(path)
	metadata.camera_position=vec(camera.global_position);metadata.camera_basis=transform(camera.global_transform)
	metadata.camera_fov=camera.fov;metadata.hero_position=vec(avatar.global_position)
	metadata.sun_shadow_enabled=sun.shadow_enabled;metadata.sun_shadow_max_distance=sun.directional_shadow_max_distance
	metadata.sun_rotation=vec(sun.rotation_degrees);metadata.sun_energy=sun.light_energy
	metadata.ambient_energy=world.environment.ambient_light_energy
	metadata.background_mode=world.environment.background_mode
	metadata.trees=[]
	for kind in kinds:metadata.trees.append(tree_state(kind,mode))
	records.append(metadata)
	print("FOREST_BASELINE_CAPTURE ",filename)
	return true

func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	if not need(args.size()==2 and args[0] in ["--forest-check","--forest-capture"] and args[1] in ["beauty","diagnostic"],"choose --forest-check|--forest-capture beauty|diagnostic"):return
	capture_pass=args[1]
	if not need(ClassDB.class_exists("MathdotForestTree3D"),"linked native MathdotForestTree3D, no substitute"):return
	await super._ready()
	if not need(missing.is_empty() and avatar!=null and geometry_count>=100 and instances.size()==8 and not masonry_relief,"exact ordinary licensed harbor"):return
	for child in get_children():
		if child is Node3D and child!=camera and child!=sun:base_children.append(child)
	var kinds:Array=[0,2,4,5,6] if capture_pass=="beauty" else [0,2,4,5]
	for kind in kinds:
		if not bake_pair(kind):return
	if args[0]=="--forest-check":
		print("FOREST_BASELINE_NATIVE_CHECKS checks=",checks," failures=0 pass=",capture_pass," native=true no_images=true")
		get_tree().quit();return
	if not need(RenderingServer.get_current_rendering_method()=="forward_plus" and RenderingServer.get_current_rendering_driver_name()=="vulkan" and DisplayServer.get_name().to_lower()!="headless","actual displayed Forward+ Vulkan"):return
	out_dir=OS.get_environment("DOTS_ARTIFACT_DIR")
	if not need(not out_dir.is_empty() and out_dir.is_absolute_path() and DirAccess.make_dir_recursive_absolute(out_dir)==OK and DirAccess.get_files_at(out_dir).is_empty(),"fresh absolute output directory"):return
	if capture_pass=="beauty":
		await capture_beauty()
	else:
		await capture_diagnostic()
	if failed:return
	var expected:=30 if capture_pass=="beauty" else 120
	if not need(records.size()==expected,"exact expected record count "+str(records.size())):return
	var m:={"scope":"unmodified forest native module; ordinary geometry vs failed opt-in current card, no visual quality or performance claim","pass":capture_pass,"engine":Engine.get_version_info(),"native":true,"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"display":DisplayServer.get_name(),"dimensions":[960,540],"checks":checks,"identities":identities,"records":records}
	var file:=FileAccess.open(out_dir.path_join("forest_baseline.json"),FileAccess.WRITE)
	if not need(file!=null,"manifest write"):return
	file.store_string(JSON.stringify(m,"\t"));file.close()
	print("FOREST_BASELINE_COMPLETE pass=",capture_pass," images=",records.size()," checks=",checks," failures=0")
	get_tree().quit()

func capture_beauty()->void:
	var views:=[
		["hero14m",Vector3(-.4,.8,1),Vector3(.55,.65,.8),14.0],
		["street14m",Vector3(0,.8,-1),Vector3(.55,.65,.8),14.0],
		["oak_root3p2m",Vector3(-7,.7,4),Vector3(.45,.32,.9),3.2],
		["pine_crown3p2m",Vector3(7,5.12,4),Vector3(.4,.12,.9),3.2],
		["distant_hero14m",Vector3(-.4,.8,1),Vector3(cos(deg_to_rad(20.0)),sin(deg_to_rad(20.0)),0),14.0]]
	var ground:=PlaneMesh.new();ground.size=Vector2(110,40)
	extension=MeshInstance3D.new();extension.name="LocalForestDiagnosticGround";extension.mesh=ground
	extension.material_override=materials.rock
	add_child(extension);extension.position=Vector3(-77,-.03,1);extension.hide()
	for view in views:
		var label:String=view[0];var at:Vector3=view[1]
		camera.position=at+(view[2] as Vector3).normalized()*float(view[3]);camera.look_at(at)
		var far_context:=label=="distant_hero14m"
		extension.visible=far_context
		var selected:Array=[0,2,4,5] if far_context else [0,4,6]
		var locations:Dictionary=NEAR_POSITIONS.duplicate()
		if far_context:
			locations={}
			for kind in selected:
				var center:=mesh_center(pairs[kind][0])
				var z:float=CONTEXT_Z[kind]
				var dy:=center.y-camera.position.y
				var dz:=z+center.z-camera.position.z
				var dx:=sqrt(100.0*100.0-dy*dy-dz*dz)
				locations[kind]=Vector3(camera.position.x-dx-center.x,0,z)
		for light in ["noon","low_sun"]:
			set_light(light)
			for mode in [-1,0,1]:
				hide_trees()
				for kind in selected:choose(kind,mode,locations[kind])
				var mode_name:String="no_tree_control" if mode<0 else MODE_NAMES[mode]
				if not await draw(label+"_"+light+"_"+mode_name+".png",{"mode":mode_name,"view":label,"lighting":light,"target":vec(at),"distance_to_target":float(view[3]),"extended_ground":far_context},selected,mode):return

func capture_diagnostic()->void:
	for child in base_children:child.hide()
	hide_trees()
	world.environment.background_mode=Environment.BG_COLOR
	world.environment.background_color=Color(.35,.20,.55)
	world.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color=Color(.75,.80,.90)
	world.environment.ambient_light_energy=.55
	sun.visible=true;sun.shadow_enabled=false;sun.rotation_degrees=Vector3(-48,-35,0)
	sun.light_color=Color(1,.96,.88);sun.light_energy=1.1
	for kind in [0,2,4,5]:
		for d in DISTANCES:
			for angle_id in 2:
				var a:Vector2=ANGLES[angle_id]
				var az:=deg_to_rad(a.x);var el:=deg_to_rad(a.y)
				var dir:=Vector3(sin(az)*cos(el),sin(el),cos(az)*cos(el))
				var center:=mesh_center(pairs[kind][0])
				camera.position=center+dir*float(d);camera.look_at(center)
				for mode in [-1,0,1]:
					hide_trees();choose(kind,mode,Vector3.ZERO)
					var mode_name:String="no_tree_control" if mode<0 else MODE_NAMES[mode]
					var tag:=String(SPECIES[kind])+"_d"+str(DISTANCES.find(d))+"_a"+str(angle_id)+"_"+mode_name
					if not await draw(tag+".png",{"mode":mode_name,"view":"isolated_distance_diagnostic","lighting":"constant_no_shadow","species":SPECIES[kind],"target":vec(center),"distance_to_target":float(d),"angles_degrees":[a.x,a.y],"extended_ground":false},[kind],mode):return
