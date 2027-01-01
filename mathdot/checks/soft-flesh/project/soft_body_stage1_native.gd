extends Node3D
## Soft body fixes, Stage 1: reproducible neutral geometry and actual display-motion readback.
## No solver change or user assets. Readback is asynchronous, not raw coherent solver state.
const SCENARIOS := ["standing","lean75","inverted","front_press","side_press","sudden_stop","backward_tilt","facing_down","release","cylinders","teleport"]
const AROUND := 48
const RINGS := 16
var cfg:Dictionary={}
var scenario:String="standing"
var radius:float=.065
var pad_count:int=2
var weight:float=1.0
var fps:int=60
var cell:float=.0252
var fine:float=0.0
var plate_thickness:float=.30
var body_fat:float=.5
var steps_scale:float=1.0
var out:String=""
var film_every:int=0
var rig:Node3D
var skeleton:Skeleton3D
var flesh:Node
var camera:Camera3D
var label:Label
var centers:Array[float]=[]
var probes:Array[Dictionary]=[]
var colliders:Array[CollisionShape3D]=[]
var shapes:Array[Node3D]=[]
var plate_visuals:Array[MeshInstance3D]=[]
var rows:Array[Dictionary]=[]
var failures:int=0
# Explicit neutral support recipe and opt-in only for Stage2A runs.
var stage2:bool=false
var glide_amount:float=0.0
var glide_neck:float=-1.0
var glide_meta:String="valid"
var glide_expect:String="off"
# Optional diagnostic-only origin tracing; normal fixture is unchanged.
var trace_on:bool=false
var trace_file:FileAccess
var trace_generation:int=0
var trace_seen:Dictionary={}
var trace_markers:Dictionary={}
var trace_setup:Array=[]
var trace_front:PackedByteArray
var trace_status:Dictionary={}
var trace_max_batch:int=0

func arg(key:String,default_value:String)->String:
	return str(cfg.get(key,default_value))

func fail(message:String)->void:
	failures+=1
	push_error("SOFT_BODY_STAGE1: "+message)

func vec(v:Vector3)->Array:
	return [v.x,v.y,v.z]

func gray(value:float,alpha:=1.0)->StandardMaterial3D:
	var m:=StandardMaterial3D.new()
	m.albedo_color=Color(value,value,value,alpha);m.roughness=.65
	if alpha<1.0:m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	return m

func triangle(ix:PackedInt32Array,a:int,b:int,c:int)->void:
	ix.append(a);ix.append(b);ix.append(c)

func ring_vid(i:int,j:int)->int:
	return 1+(i-1)*AROUND+posmod(j,AROUND)

func make_pad(cx:float)->ArrayMesh:
	var p:=PackedVector3Array([Vector3(cx,0,radius)])
	var normals:=PackedVector3Array([Vector3.BACK])
	var bones:=PackedInt32Array([1,0,0,0])
	var weights:=PackedFloat32Array([weight,1.0-weight,0,0])
	var dome:=PackedInt32Array()
	for i in range(1,RINGS+1):
		var theta:=float(i)*PI*.5/RINGS
		for j in AROUND:
			var phi:=TAU*float(j)/AROUND
			var n:=Vector3(sin(theta)*cos(phi),sin(theta)*sin(phi),0.0 if i==RINGS else cos(theta))
			p.append(Vector3(cx,0,0)+radius*n);normals.append(n.normalized())
			bones.append_array(PackedInt32Array([1,0,0,0]));weights.append_array(PackedFloat32Array([weight,1.0-weight,0,0]))
	for j in AROUND:triangle(dome,0,ring_vid(1,j),ring_vid(1,j+1))
	for i in range(1,RINGS):
		for j in AROUND:
			triangle(dome,ring_vid(i,j),ring_vid(i+1,j),ring_vid(i+1,j+1))
			triangle(dome,ring_vid(i,j),ring_vid(i+1,j+1),ring_vid(i,j+1))
	# Probe partition: close the identical dome at z=0. Back cap is internal,
	# reconstructed from cage readback, not a separately rendered skin surface.
	var probe_p:=p.duplicate();var probe_ix:=dome.duplicate();var cap:=probe_p.size()
	probe_p.append(Vector3(cx,0,0))
	for j in AROUND:triangle(probe_ix,cap,ring_vid(RINGS,j+1),ring_vid(RINGS,j))
	var plist:Array=[];var flist:Array=[]
	for v in probe_p:plist.append(vec(v))
	for j in range(0,probe_ix.size(),3):flist.append([probe_ix[j],probe_ix[j+1],probe_ix[j+2]])
	probes.append({"center":cx,"vertices":plist,"faces":flist,"dome_face_count":dome.size()/3,"cap_vertex":cap,"equator_start":ring_vid(RINGS,0)})
	var ix:=dome.duplicate()
	var previous:=ring_vid(RINGS,0)
	for z in [-.002,-.10]:
		var start:=p.size()
		for j in AROUND:
			var phi:=TAU*float(j)/AROUND;var n:=Vector3(cos(phi),sin(phi),0)
			p.append(Vector3(cx,0,z)+radius*n);normals.append(n)
			bones.append_array(PackedInt32Array([0,1,0,0]));weights.append_array(PackedFloat32Array([1,0,0,0]))
		for j in AROUND:
			var next:=posmod(j+1,AROUND)
			triangle(ix,previous+j,start+j,start+next);triangle(ix,previous+j,start+next,previous+next)
		previous=start
	var rear:=p.size();p.append(Vector3(cx,0,-.10));normals.append(Vector3.FORWARD)
	bones.append_array(PackedInt32Array([0,1,0,0]));weights.append_array(PackedFloat32Array([1,0,0,0]))
	for j in AROUND:triangle(ix,rear,previous+posmod(j+1,AROUND),previous+j)
	# Probe triangles conventional outward CCW; Godot ArrayMesh front winding is CW.
	for j in range(0,ix.size(),3):
		var q:=ix[j+1];ix[j+1]=ix[j+2];ix[j+2]=q
	var a:=[];a.resize(Mesh.ARRAY_MAX);a[Mesh.ARRAY_VERTEX]=p;a[Mesh.ARRAY_NORMAL]=normals
	a[Mesh.ARRAY_BONES]=bones;a[Mesh.ARRAY_WEIGHTS]=weights;a[Mesh.ARRAY_INDEX]=ix
	var mesh:=ArrayMesh.new();mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	mesh.surface_set_material(0,gray(.55))
	return mesh

func pad_geometry_checks()->void:
	for p in probes:
		var edges:= {};var volume:=0.0;var vertices:Array=p.vertices
		for tri in p.faces:
			var a:=Vector3(vertices[tri[0]][0],vertices[tri[0]][1],vertices[tri[0]][2])-Vector3(p.center,0,0)
			var b:=Vector3(vertices[tri[1]][0],vertices[tri[1]][1],vertices[tri[1]][2])-Vector3(p.center,0,0)
			var c:=Vector3(vertices[tri[2]][0],vertices[tri[2]][1],vertices[tri[2]][2])-Vector3(p.center,0,0)
			if (b-a).cross(c-a).length_squared()<1e-20:fail("degenerate probe triangle")
			volume+=a.dot(b.cross(c))/6.0
			for j in 3:
				var x:int=tri[j];var y:int=tri[(j+1)%3];var k:=Vector2i(mini(x,y),maxi(x,y));edges[k]=int(edges.get(k,0))+1
		for k in edges:
			if edges[k]!=2:fail("open probe edge")
		var ideal:=2.0*PI*pow(radius,3)/3.0
		if volume<=0 or absf(volume/ideal-1.0)>.015:fail("rest hemispherical volume/winding mismatch")
		print("SOFT_BODY_STAGE1_GEOMETRY vertices=",vertices.size()," volume_m3=",volume," analytic_m3=",ideal)

func make_rig()->void:
	rig=Node3D.new();rig.name="NeutralBarrel";add_child(rig)
	var barrel:=MeshInstance3D.new();var cyl:=CylinderMesh.new();cyl.top_radius=.32;cyl.bottom_radius=.32;cyl.height=.48;cyl.radial_segments=64
	barrel.mesh=cyl;barrel.material_override=gray(.28);rig.add_child(barrel);barrel.position.z=-.32
	skeleton=Skeleton3D.new();rig.add_child(skeleton)
	skeleton.add_bone("Holder");skeleton.add_bone("Pad");skeleton.set_bone_parent(1,0)
	skeleton.set_bone_rest(0,Transform3D.IDENTITY);skeleton.set_bone_rest(1,Transform3D.IDENTITY)
	centers.clear()
	if pad_count==1:
		centers.append(0.0)
	else:
		centers.append(-1.08*radius)
		centers.append(1.08*radius)
	for cx in centers:
		var skin:=MeshInstance3D.new();skin.name="PadSkin";skin.mesh=make_pad(cx);skeleton.add_child(skin,true)
		skin.skeleton=NodePath("..");skin.skin=skeleton.create_skin_from_rest_transforms()
	pad_geometry_checks()
	if probes.size()!=pad_count:fail("probe count != pad count")

func make_plate(size:Vector3,visual_size:Vector3)->void:
	var node:=StaticBody3D.new();node.name="Plate";rig.add_child(node,true)
	var shape:=CollisionShape3D.new();var box:=BoxShape3D.new();box.size=size;shape.shape=box;node.add_child(shape)
	var display:=MeshInstance3D.new();var mesh:=BoxMesh.new();mesh.size=visual_size;display.mesh=mesh;display.material_override=gray(.68,.22)
	display.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;node.add_child(display)
	shapes.append(node);colliders.append(shape);plate_visuals.append(display)

func make_colliders()->void:
	if scenario=="front_press":make_plate(Vector3(6*radius,4*radius,plate_thickness),Vector3(6*radius,4*radius,.004))
	elif scenario in ["side_press","release"]:
		for i in 2:make_plate(Vector3(plate_thickness,4*radius,2*radius),Vector3(.004,4*radius,2*radius))
	elif scenario=="cylinders":
		for cx in centers:
			var node:=StaticBody3D.new();rig.add_child(node,true)
			var shape:=CollisionShape3D.new();var cylinder:=CylinderShape3D.new();cylinder.radius=.42*radius;cylinder.height=2*radius;shape.shape=cylinder;node.add_child(shape)
			var display:=MeshInstance3D.new();var mesh:=CylinderMesh.new();mesh.top_radius=cylinder.radius;mesh.bottom_radius=cylinder.radius;mesh.height=cylinder.height;display.mesh=mesh;display.material_override=gray(.42);node.add_child(display)
			var angle:float=20.0 if cx<=0.0 else -20.0
			node.rotation_degrees.z=angle-90.0
			shapes.append(node);colliders.append(shape)

func read_config()->void:
	for token in OS.get_cmdline_user_args():
		var kv:=token.split("=",true,1);cfg[kv[0]]=kv[1] if kv.size()==2 else "1"
	scenario=arg("scenario","standing");radius=float(arg("radius","0.065"));pad_count=int(arg("pads","2"));fps=int(arg("fps","60"))
	var w:=arg("weight","weak");weight=1.0 if w=="weak" else .55
	cell=float(arg("cell","0.0252"));fine=float(arg("fine","0"));plate_thickness=float(arg("plate_thickness",".30"));body_fat=float(arg("body_fat",".5"))
	steps_scale=float(arg("steps","1"))
	film_every=int(arg("film_every","0"));out=arg("out","")
	if scenario not in SCENARIOS or pad_count not in [1,2] or not (is_equal_approx(radius,.065) or is_equal_approx(radius,.10)) or w not in ["weak","strong"]:fail("invalid fixture configuration")
	if fps not in [20,30,60,120] or cell<.0084 or cell>.05 or fine<0 or (fine>0 and (fine<.0042 or fine>=cell)) or body_fat<0 or body_fat>1 or film_every<0 or film_every>120:fail("invalid cage/fps setting")
	if not (is_equal_approx(plate_thickness,.30) or is_equal_approx(plate_thickness,.02)):fail("unknown plate thickness")
	if steps_scale not in [1.0,2.0,4.0,8.0]:fail("unknown step scale")
	stage2=arg("stage2","0")=="1"
	if stage2:
		glide_amount=float(arg("glide","0"));glide_neck=float(arg("glide_neck","-1"))
		glide_meta=arg("glide_meta","valid");glide_expect=arg("glide_expect","off")
		if not is_finite(glide_amount) or glide_amount<0.0 or glide_amount>1.0 or not is_finite(glide_neck) or glide_neck < -1.0 or glide_neck>1.0:
			fail("invalid glide test inputs")
		if glide_meta not in ["valid","none","malformed","pose_mismatch"] or glide_expect not in ["off","active","refused","later_refused","observe"]:
			fail("invalid glide test recipe")

func actuate(t:float)->Dictionary:
	var turn:=0.0
	if scenario=="lean75":turn=75.0
	elif scenario=="inverted":turn=180.0
	elif scenario=="backward_tilt":turn=-45.0
	elif scenario=="facing_down":turn=90.0
	turn*=smoothstep(.3,1.3,t)-smoothstep(3.0,4.2,t)
	var shift:=Vector3.ZERO
	if scenario=="sudden_stop":
		var u:=clampf((t-.3)/.2,0,1)
		shift.z=.35*.2*(u*u*u-.5*u*u*u*u)+.35*clampf(t-.5,0,.5)
	elif scenario=="teleport" and t>=1.0:shift.x=3.0
	rig.rotation_degrees=Vector3(turn,0,0);rig.position=shift
	if stage2 and glide_meta=="pose_mismatch":
		# Deliberately break co-motion on a neutral fixture, not a normal pose.
		skeleton.set_bone_pose_position(1,Vector3(0,0,.01) if t>=3.0 else Vector3.ZERO)
	var close:=smoothstep(.3,2.0,t)-smoothstep(3.0,3.12 if scenario=="release" else 4.2,t)
	var front:=radius+.002-(.027/.065)*radius*close
	var initial:=radius+.002+(1.08*radius if pad_count==2 else 0.0)
	var target:=.5*(radius+(1.08*radius if pad_count==2 else 0.0))
	var side:=lerpf(initial,target,close)
	var cyl_y:=lerpf(-1.55*radius,-.55*radius,close)
	if scenario=="front_press":
		shapes[0].position=Vector3(0,0,front+plate_thickness*.5);plate_visuals[0].position.z=.002-plate_thickness*.5
	elif scenario in ["side_press","release"]:
		for i in 2:
			var sign_x:float=-1.0 if i==0 else 1.0
			shapes[i].position=Vector3(sign_x*(side+plate_thickness*.5),0,radius);plate_visuals[i].position.x=sign_x*(.002-plate_thickness*.5)
	elif scenario=="cylinders":
		for i in centers.size():shapes[i].position=Vector3(centers[i],cyl_y,.45*radius)
	if camera!=null:
		var target_world:=rig.to_global(Vector3(0,0,-.025))
		camera.look_at_from_position(rig.to_global(Vector3(.62,.25,1.0)),target_world,rig.global_transform.basis*Vector3.UP)
		label.text="Soft body fixes | %s | %.2fs | %.0f° | %s | %d pad(s)"%[scenario,t,turn,arg("weight","weak"),pad_count]
	return {"angle_deg":turn,"translation":vec(shift),"front_z":front,"side_x":side,"cylinder_y":cyl_y}

func make_view()->void:
	var world:=WorldEnvironment.new();world.environment=Environment.new();world.environment.background_mode=Environment.BG_COLOR
	world.environment.background_color=Color(.14,.15,.17);world.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color=Color(.77,.79,.82);world.environment.ambient_light_energy=.7
	world.environment.tonemap_mode=Environment.TONE_MAPPER_AGX;add_child(world)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-35,-50,0);sun.light_energy=1.35;sun.shadow_enabled=true
	sun.directional_shadow_max_distance=5.0;add_child(sun)
	var fill:=DirectionalLight3D.new();fill.rotation_degrees=Vector3(-20,140,0);fill.light_energy=.35;add_child(fill)
	camera=Camera3D.new();camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.size=.62;camera.near=.01;camera.far=10;add_child(camera);camera.make_current()
	var hud:=CanvasLayer.new();add_child(hud);label=Label.new();label.position=Vector2(12,10);label.add_theme_font_size_override("font_size",18);hud.add_child(label)

func make_flesh()->void:
	if not ClassDB.class_exists("MathdotFlesh3D"):fail("native MathdotFlesh3D absent");return
	flesh=ClassDB.instantiate("MathdotFlesh3D") as Node
	if flesh==null:fail("native node unavailable");return
	flesh.name="Flesh";flesh.set("bone_parts",{"Pad":"neck","Holder":"firm"});flesh.set("cell_size",cell)
	flesh.set("touch_cell_size",fine);flesh.set("touch_skin_size",.004);flesh.set("steps_scale",steps_scale)
	# Identical to original ball.gd soft=1 conversion, no independently calibrated anchor.
	flesh.set("softness",4000.0/700.0/5.0);flesh.set("softness_neck",5.0);flesh.set("touch_itself",false)
	flesh.set("body_fat",body_fat);flesh.set("fade_end",0.0);flesh.call("set_saving",true)
	if stage2 and flesh.has_method("set_glide"):
		if glide_meta!="none":
			var recipes:Array=[]
			for cx in centers:
				recipes.append({"center":Vector3(cx,0,0),"normal":Vector3.BACK,"radius":-radius if glide_meta=="malformed" else radius,"support_bone":"Holder"})
			flesh.set_meta("_mathdot_glide_planes",recipes)
		flesh.call("set_glide",glide_amount)
		flesh.set("glide_neck",glide_neck)
	elif stage2 and (glide_amount>0.0 or glide_neck>0.0):
		fail("glide requested on legacy/native implementation absent")
	trace_on=arg("trace","0")=="1"
	if trace_on:
		if glide_amount!=0.0 or glide_neck>0.0 or arg("grid_preflight","0")=="1":
			fail("trace requires zero glide and a motion fixture");return
		if not flesh.has_method("set_trace_readback") or not flesh.has_method("set_trace_marker") or not flesh.has_method("drain_trace_readback"):
			fail("native origin trace unavailable");return
		flesh.call("set_trace_readback",true)
		flesh.call("set_trace_marker",-1)
	skeleton.add_child(flesh)
	var paths:Array[NodePath]=[]
	for shape in colliders:paths.append(flesh.get_path_to(shape))
	flesh.set("colliders",paths)

func encode(value:Variant)->Variant:
	if value is PackedByteArray:return Marshalls.raw_to_base64(value)
	if value is Vector3:return vec(value)
	if value is Dictionary:
		var d:={}
		for k in value:d[str(k)]=encode(value[k])
		return d
	if value is Array:
		var a:=[]
		for v in value:a.append(encode(v))
		return a
	return value

func write_json(path:String,data:Variant)->bool:
	var file:=FileAccess.open(path,FileAccess.WRITE)
	if file==null:fail("cannot write "+path);return false
	file.store_string(JSON.stringify(encode(data),"\t"));file.close();return true

# Drain the atomic native completion queue. File layout is one JSON record
# per request, with base64 for every actual packed byte field.
func trace_drain()->void:
	if not trace_on:return
	var batch:Dictionary=flesh.call("drain_trace_readback")
	if batch.is_empty():return # No build yet; completion checks reject empty runs.
	var generation:int=int(batch.get("generation",0))
	if generation<=0 or (trace_generation>0 and trace_generation!=generation):
		fail("origin trace cage generation changed");return
	trace_generation=generation
	var basis:Basis=batch["front"]
	var raw_front:PackedByteArray=PackedVector3Array([basis.x,basis.y,basis.z]).to_byte_array()
	if not trace_front.is_empty() and trace_front!=raw_front:
		fail("origin trace front changed");return
	trace_front=raw_front
	var setup:Array=batch.get("setup",[])
	if setup.size()<trace_setup.size():
		fail("origin trace setup shrank");return
	for i in range(trace_setup.size()):
		if setup[i]!=trace_setup[i]:
			fail("origin trace setup changed");return
	trace_setup=setup
	var samples:Array=batch.get("samples",[])
	trace_max_batch=maxi(trace_max_batch,samples.size())
	for sample_variant in samples:
		var sample:Dictionary=sample_variant
		var seq:int=int(sample["sequence"])
		var marker:int=int(sample["marker"])
		if int(sample["generation"])!=generation or seq<=0 or trace_seen.has(seq):
			fail("invalid or duplicate origin trace sequence");continue
		var raw:PackedByteArray=sample["data"]
		var push:PackedByteArray=sample["push"]
		var count:int=int(sample["point_count"])
		if count<=0 or raw.size()!=int(sample["expected_bytes"]) or raw.size()<count*16 or push.size()!=224:
			fail("origin trace byte size invalid");continue
		# The candidate opt-in selector must be zero for legacy parity.
		if push.decode_u32(12)&8 or push.decode_u32(112+12)&8:
			fail("origin trace nonzero glide selector");continue
		trace_seen[seq]=true
		trace_markers[marker]=true
		var steps:Vector2i=sample["steps"]
		sample["steps"]=[steps.x,steps.y]
		trace_file.store_line(JSON.stringify(encode(sample)))
		if trace_file.get_error()!=OK:
			fail("origin trace write failed")
	batch.erase("samples");batch.erase("setup");batch.erase("front")
	trace_status=batch
	if int(batch.get("failed",0))!=0:
		fail("native origin trace request/capacity failure")

func trace_finish()->void:
	if not trace_on:return
	flesh.call("set_saving",false)
	for _attempt in range(120):
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		trace_drain()
		var q:int=int(trace_status.get("queued_sequence",-1))
		if q>0 and int(trace_status.get("executed",-1))==q and int(trace_status.get("pending",-1))==0:
			break
	var queued:int=int(trace_status.get("queued_sequence",-1))
	var complete:bool=failures==0 and queued>0 and trace_generation>0 and trace_setup.size()>0 and not trace_front.is_empty()
	for field in ["executed","submitted","completed","last_sequence"]:
		complete=complete and int(trace_status.get(field,-1))==queued
	complete=complete and int(trace_status.get("failed",-1))==0 and int(trace_status.get("pending",-1))==0 and trace_seen.size()==queued
	for seq in range(1,queued+1):
		complete=complete and trace_seen.has(seq)
	var missing_markers:Array=[]
	for marker in range(5*fps+1):
		if not trace_markers.has(marker):
			missing_markers.append(marker)
	complete=complete and missing_markers.is_empty()
	trace_status["fixture_received"]=trace_seen.size()
	trace_status["max_drained_batch"]=trace_max_batch
	trace_status["missing_markers"]=missing_markers
	trace_status["complete"]=complete
	trace_file.close()
	write_json(out.path_join("tagged-setup.json"),{"generation":trace_generation,"front":trace_front,"setup":trace_setup})
	write_json(out.path_join("tagged-status.json"),trace_status)
	if not complete:fail("origin trace incomplete or ambiguous: "+str(trace_status))

func finite_points(p:PackedVector3Array,n:int)->bool:
	if p.size()!=n or p.to_byte_array().size()!=12*n:return false
	for v in p:
		if not v.is_finite():return false
	return true

func key_picture(path:String)->void:
	var pic:=get_viewport().get_texture().get_image()
	if pic==null or pic.is_empty() or pic.get_width()!=960 or pic.get_height()!=540 or pic.save_png(path)!=OK:fail("key capture failed: "+path)

func _ready()->void:
	read_config()
	if failures>0:get_tree().quit(2);return
	make_rig();make_colliders()
	if failures>0:get_tree().quit(2);return
	if arg("validate","0")=="1":
		print("SOFT_BODY_STAGE1_VALIDATE geometry_only=true pads=",pad_count," radius=",radius," failures=",failures)
		get_tree().quit(0);return
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus" or not out.is_absolute_path():
		fail("actual Forward+ window and absolute out required");get_tree().quit(2);return
	if DirAccess.make_dir_recursive_absolute(out)!=OK:fail("cannot create out");get_tree().quit(2);return
	if film_every>0 and DirAccess.make_dir_recursive_absolute(out.path_join("film"))!=OK:fail("cannot create film");get_tree().quit(2);return
	make_view();make_flesh()
	if failures>0:get_tree().quit(2);return
	Engine.max_fps=0;OS.low_processor_usage_mode=false
	_run.call_deferred()

func _run()->void:
	var diagnostics_path:=arg("diagnostics","")
	if not diagnostics_path.is_empty() and (not diagnostics_path.is_absolute_path() or not flesh.has_method("request_diagnostic_snapshot") or not flesh.has_method("get_diagnostic_snapshot")):
		fail("diagnostic snapshot requested but unavailable");get_tree().quit(2);return
	if trace_on:
		trace_file=FileAccess.open(out.path_join("tagged-readback.jsonl"),FileAccess.WRITE)
		if trace_file==null:
			fail("cannot open origin trace output");get_tree().quit(2);return
	actuate(0.0)
	# Initial native build and neutral standing warm-up; no motion starts here.
	for j in range(int(fps*.5)):
		await get_tree().process_frame
		if trace_on:flesh.call("set_trace_marker",-100000-j)
		await RenderingServer.frame_post_draw
		if trace_on and j%7==0:trace_drain()
	var initial_info:Dictionary=flesh.call("get_info")
	var points:PackedVector3Array=flesh.call("get_cage_points")
	if not initial_info.get("ready",false) or not initial_info.get("shown",false) or points.size()<8 or not finite_points(points,points.size()):
		fail("native cage not ready/shown or invalid rest points: "+str(initial_info));get_tree().quit(2);return
	var glide_indices:Array=[]
	if stage2:
		if flesh.has_method("get_glide_selected_points"):
			glide_indices=Array(flesh.call("get_glide_selected_points"))
		var expected_count:int=int(initial_info.get("glide_touch_points",0) if fine>0.0 else initial_info.get("glide_body_points",0))
		var unique:Dictionary={}
		for index in glide_indices:
			if int(index)<0 or int(index)>=points.size() or unique.has(index):fail("invalid or duplicate selected interface index")
			unique[index]=true
		if expected_count!=glide_indices.size():fail("configured point count != selected indices")
		if arg("grid_preflight","0")=="1":
			if not initial_info.has("glide_body_grid") or (fine>0.0 and not initial_info.has("glide_touch_grid")):
				fail("native grid diagnostic unavailable")
			var preflight:Dictionary={"info":initial_info,"glide_indices":glide_indices,"glide":glide_amount,"glide_neck":glide_neck,"recipe":glide_meta,"expect":glide_expect,"failures":failures,"scope":"native setup inspection only; no motion acceptance"}
			write_json(out.path_join("stage2_preflight.json"),preflight)
			write_json(out.path_join("grid_preflight.json"),preflight)
			get_tree().quit(0 if failures==0 else 2);return
		var configured:bool=bool(initial_info.get("glide_configured",false))
		var dispatched:int=int(initial_info.get("glide_dispatched_steps",0))
		if glide_expect in ["active","later_refused"] and (not configured or dispatched<=0 or glide_indices.is_empty()):fail("glide did not select/submit: "+str(initial_info))
		if glide_expect in ["off","refused"] and (configured or dispatched!=0):fail("unexpected glide submission")
		if glide_expect=="refused" and not initial_info.get("glide_refused",false):fail("expected refusal missing")
		write_json(out.path_join("stage2_preflight.json"),{"info":initial_info,"glide_indices":glide_indices,"glide":glide_amount,"glide_neck":glide_neck,"recipe":glide_meta,"expect":glide_expect,"failures":failures})
		if failures>0:get_tree().quit(2);return
	if arg("grid_preflight","0")=="1":
		fail("grid preflight requires stage2");get_tree().quit(2);return
	var cage_file:=FileAccess.open(out.path_join("cage_points.f32"),FileAccess.WRITE)
	var motion_file:=FileAccess.open(out.path_join("moves.f32"),FileAccess.WRITE)
	if cage_file==null or motion_file==null:fail("raw readback output unavailable");get_tree().quit(2);return
	cage_file.store_buffer(points.to_byte_array());cage_file.close()
	var diag_frame:=-1;var diag_done:=diagnostics_path.is_empty()
	var final_info:=initial_info
	for frame in range(5*fps+1):
		await get_tree().process_frame
		var t:=float(frame)/fps
		if trace_on:flesh.call("set_trace_marker",frame)
		var state:=actuate(t)
		if frame==1 and absf(get_process_delta_time()-1.0/fps)>.002:fail("--fixed-fps and fps mismatch")
		if not diag_done and diag_frame<0 and t>=2.6:
			diag_frame=frame;flesh.call("request_diagnostic_snapshot")
		await RenderingServer.frame_post_draw
		if trace_on and frame%7==0:trace_drain()
		var moves:PackedVector3Array=flesh.call("get_saved_moves")
		if not finite_points(moves,points.size()):fail("missing, non-finite or wrong-size native display readback frame "+str(frame));break
		motion_file.store_buffer(moves.to_byte_array())
		var info:Dictionary=flesh.call("get_info");final_info=info
		if not info.get("shown",false):fail("native cage hidden at frame "+str(frame));break
		state["observed_frame"]=frame;state["observed_time"]=t
		# GPU callback has no source-frame tag. Keep observed timestamp, not a false
		# assertion of coherence. Evaluator may show legacy two-frame sensitivity.
		state["steps"]=int(info.get("steps",0));state["moving_cells"]=int(info.get("moving_cells",0));state["cells"]=int(info.get("cells",0))
		state["touch_steps"]=int(info.get("touch_steps",0));state["touch_cells"]=int(info.get("touch_cells",0));state["touch_cells_awake"]=int(info.get("touch_cells_awake",0))
		state["frame_msec_cpu"]=float(info.get("frame_msec",0.0))
		if stage2:
			state["glide_configured"]=bool(info.get("glide_configured",false));state["glide_dispatched_steps"]=int(info.get("glide_dispatched_steps",0));state["glide_refused"]=bool(info.get("glide_refused",false))
		rows.append(state)
		if frame==0:key_picture(out.path_join("key_start.png"))
		if frame==roundi(2.8*fps):key_picture(out.path_join("key_loaded.png"))
		if frame==5*fps:key_picture(out.path_join("key_end.png"))
		if film_every>0 and frame%film_every==0:
			var pic:=get_viewport().get_texture().get_image()
			if pic==null or pic.is_empty() or pic.get_size()!=Vector2i(960,540) or pic.save_jpg(out.path_join("film/%04d.jpg"%frame),.92)!=OK:fail("motion capture failed")
		if diag_frame>=0 and not diag_done:
			var snapshot:Dictionary=flesh.call("get_diagnostic_snapshot")
			if not snapshot.is_empty():
				diag_done=write_json(diagnostics_path,{"fixture":{"scenario":scenario,"radius":radius,"centers_x":centers,"orientation_deg":state.angle_deg,"frame_requested":diag_frame,"time_requested":float(diag_frame)/fps,"frame_received":frame,"time_received":t},"snapshot":snapshot})
		if failures>0:break
	motion_file.close()
	if trace_on:await trace_finish()
	if not diag_done:fail("requested coherent snapshot did not arrive")
	if rows.size()!=5*fps+1:fail("incomplete frame sequence")
	if stage2:
		if glide_expect=="active" and (not final_info.get("glide_configured",false) or int(final_info.get("glide_dispatched_steps",0))<=0):fail("glide dropped during valid pose")
		if glide_expect=="later_refused" and (not final_info.get("glide_refused",false) or final_info.get("glide_configured",false)):fail("pose mismatch did not latch refusal")
		if glide_expect in ["off","refused"] and int(final_info.get("glide_dispatched_steps",0))!=0:fail("legacy/refused dispatched glide")
		write_json(out.path_join("stage2_final.json"),{"info":final_info,"glide_indices":glide_indices,"failures":failures})
	write_json(out.path_join("frames.json"),rows)
	write_json(out.path_join("manifest.json"),{"schema":"soft-body-stage1-v1","backend":RenderingServer.get_current_rendering_method(),"native_display_readback":true,"complete":failures==0,"failures":failures,"scenario":scenario,"radius":radius,"centers_x":centers,"pads":pad_count,"pad_soft_weight":weight,"weight":arg("weight","weak"),"body_fat":body_fat,"fps":fps,"cell":cell,"fine":fine,"steps_scale":steps_scale,"plate_thickness":plate_thickness,"cage_count":points.size(),"frames":rows.size(),"probes":probes,"warmup_seconds":.5,"native_initial":initial_info,"native_final":final_info,"readback_time":"asynchronous observed post-draw timestamp; no source frame tag","solver_cylinder":"capsule approximation of CylinderShape3D","probe_cap":"internal deformed partition closure, not rendered skin"})
	print("SOFT_BODY_STAGE1_RUN ",scenario," radius=",radius," pads=",pad_count," weight=",weight," points=",points.size()," frames=",rows.size()," failures=",failures)
	get_tree().quit(0 if failures==0 else 2)
