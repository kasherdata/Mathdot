extends "res://showcase.gd"
## Actual pinned harbor showcase, original scene/assets/cameras unchanged.
## - ordinary: untouched existing native StandardMaterial3D
## - normal: flat physical shell, exact original source map triplanar phase
## - detail: calibrated source-height shell with same maps and shading normals
const P=preload("res://source_phase_relief.gd")
var phase_mode:="ordinary"
var phase_triangles:=0
var phase_patches:=0
var phase_peak:={"roof":0.0,"stone":0.0}
var phase_fit:Dictionary={}
var phase_refused:Array[String]=[]
func _ready()->void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--phase="):phase_mode=arg.get_slice("=",1)
	if phase_mode not in ["ordinary","normal","detail","identity"] or "--masonry-relief" in OS.get_cmdline_user_args():
		push_error("Use exactly one source-phase variant; do not combine procedural walls.")
		get_tree().quit(2);return
	await super._ready()

func emit_patch(key:String,o:Vector3,u:Vector3,v:Vector3,s:Vector2,step:float,edges:bool)->void:
	if not phase_fit.has(key) or not phase_fit[key].get("ok",false):return
	var r:=P.patch(phase_fit[key],materials[key],o,u,v,s,step,phase_mode=="detail",edges)
	if not r.ok:missing.append("Source phase "+key+": "+str(r.error));return
	var instance:=MeshInstance3D.new();instance.name="SourcePhase"+key.capitalize()
	instance.mesh=r.mesh
	if phase_mode=="identity":
		# Native shader equivalence control: same flat mesh and exact original
		# world phase as normal mode, correcting its 2mm physical standoff.
		var ordinary:StandardMaterial3D=materials[key].duplicate() as StandardMaterial3D
		ordinary.uv1_offset-=r.normal*P.EPS*ordinary.uv1_scale
		instance.mesh.surface_set_material(0,ordinary)
	add_child(instance)
	phase_triangles+=int(r.triangles);phase_patches+=1;geometry_count+=1
	phase_peak[key]=maxf(phase_peak[key],float(r.peak_m))

func prepare(key:String,asset:String,metres:float,step:float,cap:float)->bool:
	var m:StandardMaterial3D=materials[key]
	if not P.supported(m):missing.append("Source phase unsupported material "+key);return false
	# Use exactly the license manifest files, including the original optional
	# displacement channel; no synthetic/demo fallback on the harbor.
	var manifest:Variant=JSON.parse_string(FileAccess.get_file_as_string("res://polyhaven_assets.json"))
	if not manifest is Array:missing.append("Invalid input manifest");return false
	var pinned:=0
	for entry:Dictionary in manifest:
		if entry.get("asset")!=asset or entry.get("kind")!="texture":continue
		var path:String=ASSET_ROOT+str(entry.path)
		if FileAccess.get_sha256(path)!=str(entry.sha256):
			missing.append("Source phase input hash "+path);return false
		pinned+=1
	if pinned!=5:missing.append("Missing source phase manifest maps "+asset);return false
	var img:=Image.load_from_file(ASSET_ROOT+"textures/"+asset+"/disp.jpg")
	if img==null or img.is_empty():missing.append("Source phase missing height "+asset);return false
	var fit:=P.calibrate(img,m.normal_texture.get_image(),metres,step,cap)
	phase_fit[key]=fit
	if not fit.ok:
		# A refusal is an informative material failure, not a visual pass or
		# a prompt to silently retry with an arbitrary amplitude.
		phase_refused.append(key+": "+str(fit.error));print("SOURCE_PHASE_REFUSED ",key," ",fit.error);return false
	var record:=fit.duplicate();record.erase("source")
	print("SOURCE_PHASE_FIT ",key," ",record)
	return true

func house(cx:float,cz:float,w:float,d:float,hero:bool)->void:
	super.house(cx,cz,w,d,hero)
	if not hero or phase_mode=="ordinary":return
	# Calibrate original scans. The original lower-wall bump must not be
	# exaggerated: 35mm upper bound to clear existing separately modeled trim.
	var roof_ok:=prepare("roof","clay_roof_tiles_02",1.5,.10,.10)
	var wall_ok:=prepare("stone","rough_plaster_brick_04",2.0,.12,.035)
	if roof_ok:
		var pitch:=deg_to_rad(32.)
		var span:=w*.5+.35
		var length:=(d*.5+.35)/cos(pitch)
		var ridge:=5.15+d*.5*tan(pitch)+.20/cos(pitch)
		for sign_f:float in [-1.,1.]:
			var u:=Vector3(-sign_f,0,0);var v:=Vector3(0,-sin(pitch),sign_f*cos(pitch))
			# Keep same outer roof extent as ordinary baseline. Ridge clearance
			# and taper avoid its independent cap. Eaves/gables remain physical.
			var o:=Vector3(cx,ridge,cz)-u*span+v*.06
			emit_patch("roof",o,u,v,Vector2(2*span,length-.06),.10,true)
	if wall_ok:
		var edge:=.52
		var front_z:=cz+d*.5
		var back_z:=cz-d*.5
		var left:=cx-w*.5+edge
		var right:=cx+w*.5-edge
		var door_half:=.8+.245
		var high:=2.3+.245
		# Actual original front opening and its separate jamb remain untouched.
		# All patches taper to zero on exact boundaries; no new thick stones
		# can cover the jamb or quoin trim.
		emit_patch("stone",Vector3(left,.015,front_z),Vector3.RIGHT,Vector3.UP,Vector2(cx-door_half-left,2.77),.12,false)
		emit_patch("stone",Vector3(cx+door_half,.015,front_z),Vector3.RIGHT,Vector3.UP,Vector2(right-cx-door_half,2.77),.12,false)
		emit_patch("stone",Vector3(cx-door_half,high,front_z),Vector3.RIGHT,Vector3.UP,Vector2(2*door_half,2.785-high),.12,false)
		emit_patch("stone",Vector3(right,.015,back_z),Vector3.LEFT,Vector3.UP,Vector2(right-left,2.77),.12,false)
		emit_patch("stone",Vector3(cx+w*.5,.015,front_z-edge),Vector3.FORWARD,Vector3.UP,Vector2(d-2*edge,2.77),.12,false)
		emit_patch("stone",Vector3(cx-w*.5,.015,back_z+edge),Vector3.BACK,Vector3.UP,Vector2(d-2*edge,2.77),.12,false)
	print("SOURCE_PHASE_HARBOR mode=",phase_mode," patches=",phase_patches," triangles=",phase_triangles," peaks_m=",phase_peak)
	var expected:=(2 if roof_ok else 0)+(6 if wall_ok else 0)
	print("SOURCE_PHASE_DISPOSITION accepted_patches=",expected," refused=",phase_refused)
	if expected==0 or phase_patches!=expected:missing.append("No calibrated source or patch count mismatch")

func capture()->void:
	if RenderingServer.get_current_rendering_method()!="forward_plus":push_error("Require actual Forward+");get_tree().quit(2);return
	var out:=OS.get_environment("DOTS_ARTIFACT_DIR")
	if out.is_empty():push_error("Missing artifact dir");get_tree().quit(2);return
	DirAccess.make_dir_recursive_absolute(out)
	# Exact ordinary fixed showcase street and tavern close controls plus two
	# camera positions each roof14m/close and wall14m/close. All modes identical.
	var views:=[
		["street",Vector3(0,.8,-1),Vector3(.55,.65,.8),14.0],
		["tavern_close",Vector3(-.5,1.1,-1.0),Vector3(.45,.32,.9),3.2],
		["roof_14m",Vector3(0,5.1,-5),Vector3(.55,.23,.9),14.0],
		["roof_close",Vector3(1.7,5.5,-2.9),Vector3(.55,.2,.9),3.2],
		["wall_14m",Vector3(0,1.65,-2.5),Vector3(.55,.12,.9),14.0],
		["wall_close",Vector3(2.3,1.65,-2.5),Vector3(.22,.12,.9),3.2]]
	for view in views:
		var label:String=view[0];var at:Vector3=view[1]
		if phase_mode=="identity" and label not in ["roof_14m","roof_close","wall_14m","wall_close"]:continue
		var light_modes:Array=["low_sun"] if phase_mode=="identity" else ["noon","low_sun","night"]
		for lighting_mode in light_modes:
			set_light(lighting_mode);camera.position=at+(view[2] as Vector3).normalized()*float(view[3]);camera.look_at(at)
			for j in 5:
				await get_tree().process_frame;await RenderingServer.frame_post_draw
			var pic:=get_viewport().get_texture().get_image()
			if pic==null or pic.is_empty() or pic.get_size()!=Vector2i(960,540) or pic.save_png(out.path_join(phase_mode+"_"+label+"_"+lighting_mode+".png"))!=OK:push_error("Source-phase capture failed");get_tree().quit(2);return
			print("SOURCE_PHASE_CAPTURE ",phase_mode," ",label," ",lighting_mode)
	get_tree().quit(0)
