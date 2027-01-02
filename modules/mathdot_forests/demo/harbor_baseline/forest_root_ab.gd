extends "res://showcase.gd"
## Actual matched ordinary oak root geometry: no new material or impostor.
const SPECIES := {0:"oak",2:"palm",4:"pine",5:"dead",6:"bush"}
const HEIGHTS := {0:7.0,2:7.0,4:8.0,5:6.0,6:2.0}
const DISTANCES := [88.0,90.25,100.0,109.75,112.0]
const ANGLES := [Vector2(0,35),Vector2(22.5,52.5)]
const MODE_NAMES := ["ordinary_geometry","buried_base","flared_collar"]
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
		failed=true;push_error("FOREST_ROOT_REFUSED "+label);get_tree().quit(2)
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
	var group:Array[MeshInstance3D]=[]
	var baseline:Array=[]
	var material_hashes:Array=[]
	for mode in 3:
		var t:=ClassDB.instantiate("MathdotForestTree3D") as MeshInstance3D
		if not need(t!=null,"linked native forest class"):return false
		add_child(t);t.name=String(SPECIES[kind])+"_"+MODE_NAMES[mode]
		if not need(int(t.get("root_base"))==0 and int(t.get("pine_fascicles"))==0 and int(t.get("bark_detail"))==0 and not bool(t.get("picture_enabled")),"legacy default"):return false
		t.set("species",kind);t.set("tree_seed",1234);t.set("height",HEIGHTS[kind])
		t.set("atlas_size",96);t.set("picture_enabled",false);t.set("bark_detail",0);t.set("pine_fascicles",0);t.set("root_base",mode if kind==0 else 0)
		t.set("lod_start",90.0);t.set("lod_end",110.0);t.set("wind_strength",0.0);t.set("leaf_loss",0.0)
		if not need(bool(t.call("bake")), "native root bake "+str(t.call("get_last_error"))):return false
		if not need(t.mesh is ArrayMesh and t.mesh.get_surface_count()==(1 if kind==5 else 2),"actual native geometry"):return false
		if not need(t.get_node_or_null("ForestPicture")==null and is_zero_approx(t.visibility_range_end),"geometry only; picture off"):return false
		var sig:=geometry_signature(t)
		var codes:Array=[]
		for j in t.mesh.get_surface_count():
			var m:=t.mesh.surface_get_material(j) as ShaderMaterial
			if not need(m!=null and not bool(m.get_shader_parameter("use_picture")),"unchanged mesh shader"):return false
			codes.append(m.shader.code.sha256_text())
		if not need(int(t.get("bark_detail"))==0,"bark diagnostic not enabled"):return false
		if mode==0:baseline=sig
		else:
			if not need(mesh_center(t)==mesh_center(group[0]) and codes==material_hashes[0]["shader_sha256"],"identical center and shader"):return false
			if kind==0:
				var extra:=168 if mode==2 else 0
				if not need(sig[0]["indices"]==baseline[0]["indices"]+extra and sig[0]["arrays_sha256"]!=baseline[0]["arrays_sha256"] and sig[1]==baseline[1],"root-only wood change, exact leaf bytes and LODs"):return false
			elif not need(sig==baseline,"nonoak exact unchanged"):return false
		t.hide();group.append(t)
		material_hashes.append({"mode":MODE_NAMES[mode],"shader_sha256":codes,"arrays":sig})
	pairs[kind]=group
	identities[str(kind)]={"species":SPECIES[kind],"seed":1234,"nominal_height":HEIGHTS[kind],"ordinary_geometry":baseline,"local_shader_center":vec(mesh_center(group[0])),"local_aabb":aabb_data(group[0].get_aabb()),"materials":material_hashes}
	return true

func hide_trees()->void:
	for both in pairs.values():
		for tree in both:tree.hide()
func choose(kind:int,mode:int,position:Vector3)->MeshInstance3D:
	var both:Array=pairs[kind]
	for i in 3:
		both[i].position=position;both[i].rotation=Vector3.ZERO;both[i].scale=Vector3.ONE
		both[i].visible=(mode==i)
	return both[mode] if mode>=0 else both[0]
func tree_state(kind:int,mode:int)->Dictionary:
	var tree:MeshInstance3D=pairs[kind][mode if mode>=0 else 0]
	var center:=tree.global_transform*mesh_center(tree)
	var p:=tree.get_node_or_null("ForestPicture") as MeshInstance3D
	var direction:=(tree.global_transform.affine_inverse()*camera.global_position-mesh_center(tree)).normalized()
	return {"species":SPECIES[kind],"kind":kind,"native_class":tree.get_class(),"seed":tree.get("tree_seed"),"nominal_height":tree.get("height"),"position":vec(tree.global_position),"transform":transform(tree.global_transform),"visible":tree.is_visible_in_tree(),"bark_detail":tree.get("bark_detail"),"pine_fascicles":tree.get("pine_fascicles"),"root_base":tree.get("root_base"),"picture_enabled":tree.get("picture_enabled"),"tree_range_end":tree.visibility_range_end,"card_exists":p!=null,"card_visible_node":p!=null and p.is_visible_in_tree(),"card_range_begin":p.visibility_range_begin if p else 0.0,"card_shadow_setting":int(p.cast_shadow) if p else -1,"center":vec(center),"camera_center_distance":camera.global_position.distance_to(center),"camera_local_direction":vec(direction),"projected_aabb_pixels":projected_box(tree),"wind_strength":tree.get("wind_strength"),"leaf_loss":tree.get("leaf_loss")}
func root_roi()->Array:
	# Fixed local root box covers the diagnostic band plus immediate grade.
	var lo:=Vector2(INF,INF);var hi:=Vector2(-INF,-INF)
	for x in [-.70,.70]:
		for y in [-.30,.80]:
			for z in [-.70,.70]:
				var p:Vector3=NEAR_POSITIONS[0]+Vector3(x,y,z)
				if camera.is_position_behind(p):return []
				var screen:=camera.unproject_position(p)
				lo=lo.min(screen);hi=hi.max(screen)
	return [clampi(int(floor(lo.x)),0,960),clampi(int(floor(lo.y)),0,540),clampi(int(ceil(hi.x)),0,960),clampi(int(ceil(hi.y)),0,540)]
func draw(filename:String,metadata:Dictionary,kinds:Array,mode:int)->bool:
	for j in (5 if capture_pass=="beauty" else 1):
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
	var img:=get_viewport().get_texture().get_image()
	var path:=out_dir.path_join(filename)
	if not need(img!=null and not img.is_empty() and img.get_size()==Vector2i(960,540) and not FileAccess.file_exists(path) and img.save_png(path)==OK,"actual viewport "+filename):return false
	metadata.filename=filename;metadata.sha256=FileAccess.get_sha256(path);metadata.root_roi=root_roi()
	metadata.camera_position=vec(camera.global_position);metadata.camera_basis=transform(camera.global_transform)
	metadata.camera_fov=camera.fov;metadata.hero_position=vec(avatar.global_position)
	metadata.sun_shadow_enabled=sun.shadow_enabled;metadata.sun_shadow_max_distance=sun.directional_shadow_max_distance
	metadata.sun_rotation=vec(sun.rotation_degrees);metadata.sun_energy=sun.light_energy
	metadata.ambient_energy=world.environment.ambient_light_energy
	metadata.background_mode=world.environment.background_mode
	metadata.trees=[]
	for kind in kinds:metadata.trees.append(tree_state(kind,mode))
	records.append(metadata)
	print("FOREST_ROOT_CAPTURE ",filename)
	return true

func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	if not need(args.size()==1 and args[0] in ["--forest-root-check","--forest-root-capture","--forest-root-motion"],"choose --forest-root-check|--forest-root-capture|--forest-root-motion"):return
	capture_pass="motion" if args[0]=="--forest-root-motion" else "beauty"
	if not need(ClassDB.class_exists("MathdotForestTree3D"),"linked native forest class"):return
	await super._ready()
	if not need(missing.is_empty() and avatar!=null and geometry_count>=100 and instances.size()==8 and not masonry_relief,"exact ordinary licensed harbor"):return
	for child in get_children():
		if child is Node3D and child!=camera and child!=sun:base_children.append(child)
	for kind in [0,4,6]:
		if not bake_pair(kind):return
	if args[0]=="--forest-root-check":
		print("FOREST_ROOT_NATIVE_CHECKS checks=",checks," failures=0 native=true no_images=true")
		get_tree().quit();return
	if not need(RenderingServer.get_current_rendering_method()=="forward_plus" and RenderingServer.get_current_rendering_driver_name()=="vulkan" and DisplayServer.get_name().to_lower()!="headless","actual displayed Forward+ Vulkan"):return
	out_dir=OS.get_environment("DOTS_ARTIFACT_DIR")
	if not need(not out_dir.is_empty() and out_dir.is_absolute_path() and DirAccess.make_dir_recursive_absolute(out_dir)==OK and DirAccess.get_files_at(out_dir).is_empty(),"fresh absolute output directory"):return
	if capture_pass=="motion":
		await capture_motion()
	else:
		await capture_beauty()
	if failed:return
	var expected:=36 if capture_pass=="motion" else 32
	if not need(records.size()==expected,"exact actual native root frame count"):return
	var m:={"scope":"actual native legacy oak base, ordinary buried base and flared collar; static wind off, motion camera only; no photo or speed claim","pass":capture_pass,"engine":Engine.get_version_info(),"native":true,"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"display":DisplayServer.get_name(),"dimensions":[960,540],"checks":checks,"identities":identities,"records":records}
	var file:=FileAccess.open(out_dir.path_join("forest_root.json"),FileAccess.WRITE)
	if not need(file!=null,"manifest write"):return
	file.store_string(JSON.stringify(m,"	"));file.close()
	print("FOREST_ROOT_COMPLETE images=",records.size()," checks=",checks," failures=0")
	get_tree().quit()

func root_plane()->void:
	for child in base_children:child.hide()
	var ground:=PlaneMesh.new();ground.size=Vector2(14,14)
	extension=MeshInstance3D.new();extension.name="RootPlanarContactWitness";extension.mesh=ground
	extension.material_override=materials.rock
	add_child(extension);extension.position=Vector3(-7,0,4)
func capture_beauty()->void:
	var views:=[
		["hero14m",Vector3(-.4,.8,1),Vector3(.55,.65,.8),14.0],
		["street14m",Vector3(0,.8,-1),Vector3(.55,.65,.8),14.0],
		["oak_root3p2m",Vector3(-7,.7,4),Vector3(.45,.32,.9),3.2],
		["oak_low_plane3p2m",Vector3(-7,.20,4),Vector3(.42,.04,.90),3.2]]
	for view in views:
		var label:String=view[0];var at:Vector3=view[1]
		camera.position=at+(view[2] as Vector3).normalized()*float(view[3]);camera.look_at(at)
		var plane:=label=="oak_low_plane3p2m"
		if plane:root_plane()
		var selected:Array=[0] if plane else [0,4,6]
		for light in ["noon","low_sun"]:
			set_light(light)
			for mode in [-1,0,1,2]:
				hide_trees()
				for kind in selected:choose(kind,mode,NEAR_POSITIONS[kind])
				var mode_name:String="no_tree_control" if mode<0 else MODE_NAMES[mode]
				if not await draw(label+"_"+light+"_"+mode_name+".png",{"mode":mode_name,"view":label,"lighting":light,"target":vec(at),"distance_to_target":float(view[3]),"extended_ground":plane},selected,mode):return
func capture_motion()->void:
	# Actual displayed camera sequence, one rendered capture per camera sample.
	# No wind ensures the geometry comparison is not confounded by shader TIME.
	root_plane()
	set_light("noon")
	var at:=Vector3(-7,.22,4)
	for mode in [0,1,2]:
		hide_trees()
		choose(0,mode,NEAR_POSITIONS[0])
		for frame in 12:
			var a:=lerpf(-.30,.90,float(frame)/11.0)
			camera.position=at+Vector3(sin(a),.08,cos(a)).normalized()*3.2
			camera.look_at(at)
			if frame==0:
				for j in 5:
					await get_tree().process_frame
					await RenderingServer.frame_post_draw
			var mode_name:String=MODE_NAMES[mode]
			if not await draw("oak_motion_%02d_%s.png"%[frame,mode_name],{"mode":mode_name,"view":"oak_camera_motion","lighting":"noon","target":vec(at),"distance_to_target":3.2,"extended_ground":true,"frame":frame,"camera_angle":a},[0],mode):return
