extends "res://showcase.gd"
## One actual native, manually timed sequence per process. No synthesized frames.
const Spell=preload("res://spell_baseline/spell_fx.gd")
const KINDS := [3,8,10,0]
const LABELS := ["arcane_orb_fire_slot","ice_bloom","holy_light","shockwave"]
const CENTER := Vector3(.30,.65,1.0)
const SPELL_ORIGIN := Vector3(1.15,0,1.0)
const VIEW_DIR := Vector3(.14,.26,1.0)
const VIEWS := ["gameplay14m","close3p2m"]
const DISTANCES := [14.0,3.2]
const LIGHTS := ["low_sun","night"]
const FRAME_COUNT := 91 # exact t=0..1.50s at 60Hz, includes 3 stopped frames
var failed:=false
var frames:Array=[]
var out_dir:String
var variant:String
var spell_label:String
var view_name:String
var light_name:String
func need(ok:bool,message:String)->bool:
	if not ok:
		failed=true
		push_error("SPELL_MOTION_REFUSED "+message)
		get_tree().quit(2)
	return ok
func vec(v:Vector3)->Array:return [v.x,v.y,v.z]
func _ready():
	var args:=OS.get_cmdline_user_args()
	if not need(not ("--capture" in args or "--check" in args or "--reference" in args or "--masonry-relief" in args) and args.size()==5 and args[0]=="--spell-motion","expected --spell-motion original|first_repair|polish LABEL VIEW LIGHT only"):return
	variant=args[1];spell_label=args[2];view_name=args[3];light_name=args[4]
	if not need(variant in ["original","first_repair","polish"] and spell_label in LABELS and view_name in VIEWS and light_name in LIGHTS,"invalid selection"):return
	if not need(ClassDB.class_exists("MathdotSpellFX3D"),"actual linked class mandatory"):return
	if not need(RenderingServer.get_current_rendering_method()=="forward_plus" and RenderingServer.get_current_rendering_driver_name()=="vulkan" and DisplayServer.get_name().to_lower()!="headless","actual displayed Forward+ Vulkan required"):return
	await super._ready()
	if not need(missing.is_empty() and avatar!=null and geometry_count>=100 and instances.size()==8 and not masonry_relief,"ordinary harbor lacks geometry"):return
	out_dir=OS.get_environment("DOTS_ARTIFACT_DIR")
	if not need(not out_dir.is_empty() and out_dir.is_absolute_path(),"absolute DOTS_ARTIFACT_DIR required"):return
	if not need(DirAccess.make_dir_recursive_absolute(out_dir)==OK and DirAccess.get_files_at(out_dir).is_empty(),"fresh output required"):return
	world.environment.glow_enabled=true
	set_light(light_name)
	camera.position=CENTER+VIEW_DIR.normalized()*float(DISTANCES[VIEWS.find(view_name)])
	camera.look_at(CENTER)
	var spell=Spell.new()
	spell.kind=KINDS[LABELS.find(spell_label)]
	spell.quality=2;spell.cast_shadows=false;spell.allow_reference=false;spell.position=SPELL_ORIGIN
	# Original uses the exact legacy adapter and has no authored_four member.
	if variant!="original":spell.authored_four=true
	add_child(spell)
	if not need(spell.prepare() and spell.timing.get_class()=="MathdotSpellFX3D","linked spell preparation"):return
	if not need(not spell.body.visible and not spell.timing.get_spell_light().visible,"ordinary control idle"):return
	for j in 5:
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
	if not await draw_frame("ordinary.png"):return
	var ordinary_sha:=FileAccess.get_sha256(out_dir.path_join("ordinary.png"))
	if not need(spell.start_spell(spell.kind+17,.35,.2,.16,.75,true),"manual native start"):return
	for i in FRAME_COUNT:
		var target:=float(i)/60.0
		var previous:=float(i-1)/60.0
		if i>0 and spell.active:
			if not need(spell.advance_seconds(target-previous),"native advance "+str(i)):return
		var state:=timed_state(spell)
		var geometry:=observed_geometry(spell)
		if target<1.46:
			if not need(spell.active and state.native_active and absf(state.elapsed-target)<.000001 and not spell.is_processing() and not spell.timing.is_processing(),"native manual time mismatch "+str(i)):return
			var expected:=0 if target<.35-1e-8 else (1 if target<.55-1e-8 else (2 if target<.71-1e-8 else 3))
			# Exact float phase boundary may choose preceding phase; adjacent
			# sample phase and progress still must follow native timing.
			var boundary:=absf(target-.35)<1e-8 or absf(target-.55)<1e-8
			if not need(state.phase==expected or (boundary and state.phase==expected-1 and state.progress>.999999),"native phase mismatch "+str(i)):return
		else:
			if not need(not spell.active and not state.native_active and not state.light_visible and not state.body_visible and not state.authored_visible and not state.overlay_visible,"native cleanup "+str(i)):return
		var filename:="frame_%04d.png"%i
		if not await draw_frame(filename):return
		if not need(state==timed_state(spell) and geometry==observed_geometry(spell),"native manual or authored geometry changed while drawing "+str(i)):return
		frames.append({"filename":filename,"sha256":FileAccess.get_sha256(out_dir.path_join(filename)),"frame":i,"requested_time":target,"state":state,"geometry":geometry})
	var result:={"scope":"actual rendered viewport sequence; manually requested 60 Hz, not measured performance","variant":variant,"native":true,"engine":Engine.get_version_info(),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"display":DisplayServer.get_name(),"dimensions":[960,540],"fps":60,"label":spell_label,"kind":spell.kind,"seed":spell.kind+17,"quality":2,"view":view_name,"lighting":light_name,"camera_position":vec(camera.global_position),"camera_target":vec(CENTER),"camera_fov":camera.fov,"hero_position":vec(avatar.global_position),"spell_origin":vec(SPELL_ORIGIN),"glow_enabled":world.environment.glow_enabled,"ordinary_sha256":ordinary_sha,"frames":frames}
	var file:=FileAccess.open(out_dir.path_join("motion.json"),FileAccess.WRITE)
	if not need(file!=null,"manifest write"):return
	file.store_string(JSON.stringify(result,"\t"));file.close()
	print("SPELL_MOTION_NATIVE variant=",variant," spell=",spell_label," view=",view_name," light=",light_name," frames=",frames.size()," failures=0")
	spell.stop_spell()
	spell.body.mesh=null
	if spell.overlay!=null:spell.overlay.mesh=null
	get_tree().quit(0)

func vec_basis(t:Transform3D)->Array:
	return [vec(t.origin),vec(t.basis.x),vec(t.basis.y),vec(t.basis.z)]
func bbox_data(a:AABB)->Array:
	return [vec(a.position),vec(a.end)]
func rgba(c:Color)->Array:
	return [c.r,c.g,c.b,c.a]
func observed_geometry(spell)->Dictionary:
	# Real MultiMesh storage and actual crystal transforms, not planned counts.
	# Bounding boxes are conservative world-space enclosures of authored local
	# data; a visible projected pixel bbox is a separately measured image fact.
	var batches:=[];var crystals:=[]
	var have_box:=false
	var bounds:=AABB()
	if variant!="original" and spell.authored!=null:
		for node in spell.authored.batches:
			var mm:MultiMesh=node.multimesh
			var count:=0
			var samples:=[]
			for j in mm.instance_count:
				var t:=mm.get_instance_transform(j)
				var c:=mm.get_instance_custom_data(j)
				if j==0 or j==mm.instance_count/2 or j==mm.instance_count-1:
					samples.append({"index":j,"transform":vec_basis(t),"custom_rgba":rgba(c)})
				if c.a>.0001 and node.is_visible_in_tree():
					count+=1
					var local_radius:=maxf(t.basis.x.length(),maxf(t.basis.y.length(),t.basis.z.length()))
					var center:Vector3=node.global_transform*t.origin
					var radius:float=local_radius*maxf(node.global_basis.x.length(),maxf(node.global_basis.y.length(),node.global_basis.z.length()))
					var box:=AABB(center-Vector3.ONE*radius,Vector3.ONE*radius*2.0)
					bounds=bounds.merge(box) if have_box else box
					have_box=true
			batches.append({"count":mm.instance_count,"nonzero_visible_alpha":count,"node_visible":node.is_visible_in_tree(),"samples":samples})
		for j in spell.authored.crystal_nodes.size():
			var node:MeshInstance3D=spell.authored.crystal_nodes[j]
			var t:=node.global_transform
			var alpha:float=float((node.material_override as ShaderMaterial).get_shader_parameter("fade_amount"))
			var box:AABB=t*node.get_aabb()
			crystals.append({"index":j,"transform":vec_basis(t),"alpha":alpha,"visible":node.is_visible_in_tree(),"bbox":bbox_data(box)})
			if node.is_visible_in_tree() and alpha>.0001:
				bounds=bounds.merge(box) if have_box else box
				have_box=true
	return {"batches":batches,"crystals":crystals,"authored_world_bbox":bbox_data(bounds) if have_box else [],"legacy_body_visible":spell.body.is_visible_in_tree(),"legacy_body_transform":vec_basis(spell.body.global_transform),"legacy_overlay_visible":spell.overlay!=null and spell.overlay.is_visible_in_tree(),"legacy_overlay_transform":vec_basis(spell.overlay.global_transform) if spell.overlay!=null else []}

func timed_state(spell)->Dictionary:
	var l:OmniLight3D=spell.timing.get_spell_light()
	var av:=false
	if variant!="original":av=spell.authored!=null and spell.authored.visible
	return {"native_class":spell.timing.get_class(),"native_active":spell.timing.is_active(),"elapsed":spell.timing.get_elapsed(),"phase":spell.timing.get_phase(),"progress":spell.timing.get_progress(),"alpha":spell.timing.get_alpha(),"scale":spell.timing.get_scale_factor(),"light_visible":l.visible,"light_energy":l.light_energy,"light_color":[l.light_color.r,l.light_color.g,l.light_color.b],"light_radius":l.omni_range,"light_position":vec(l.global_position),"shadows":l.shadow_enabled,"body_visible":spell.body.visible,"overlay_visible":spell.overlay!=null and spell.overlay.visible,"authored_visible":av}
func draw_frame(filename:String)->bool:
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img:=get_viewport().get_texture().get_image()
	var path:=out_dir.path_join(filename)
	return need(img!=null and not img.is_empty() and img.get_size()==Vector2i(960,540) and not FileAccess.file_exists(path) and img.save_png(path)==OK,"actual viewport write "+filename)
