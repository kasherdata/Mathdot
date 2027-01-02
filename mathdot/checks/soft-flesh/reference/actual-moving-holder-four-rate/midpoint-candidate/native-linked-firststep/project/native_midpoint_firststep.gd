extends Node3D
# Test-only native fixed-holder first-step. The pinned initial packet is input;
# the Python endpoint is an acceptance comparator only, never a solver input.
const FIXTURE_SHA := "df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
const SEED_SHA := "40b7224e236afc47de4464afef59d996d6114b9604c4466bc8eb99bc57446c80"
const BOUNDS_SHA := "c95120154882262887e7aae772f1687577fa400b69f110f4cbbe797ad28c2b23"
const REF_SHA := "e0d6de26574dee6c6cf4b4e7a9bfd85ea8f5389e56135dbcab342212dcb3e373"
const DOF := 1215
const CENTER := -1.08*.065
const DT := 1.0/60.0
var fixture_text:String
var seed:PackedByteArray
var bounds:PackedByteArray
var reference:PackedByteArray
var reference_path:String
var skin:=PackedInt32Array()
var faces:=PackedInt32Array()
var caps:=PackedInt32Array()
var q0:=PackedFloat64Array()
var v0:=PackedFloat64Array()
var checks:=0
var output:String
var room:Node3D
var host:Node
var pad:MeshInstance3D
var holder:StaticBody3D
var shape_node:CollisionShape3D
var retired:Node3D
var initial_primary:Dictionary
var accepted_primary:Dictionary
var primary_candidate:PackedByteArray
var receipts:Dictionary={}
var report:Dictionary={}

func need(ok:bool,label:String)->bool:
	checks+=1
	if not ok:
		push_error("NATIVE_MIDPOINT_REFUSED "+label)
		get_tree().quit(2)
	return ok

func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	if not need(args.size()==2 and args[0]=="native-check" and args[1].is_absolute_path(),"one linked native check with separate absolute read-only comparator"):return
	reference_path=args[1]
	if not need(ClassDB.class_exists("MathdotFlesh3D") and RenderingServer.get_current_rendering_method()=="forward_plus" and RenderingServer.get_current_rendering_driver_name()=="vulkan" and RenderingServer.get_rendering_device()!=null and DisplayServer.get_name().to_lower()!="headless","actual displayed Forward+ Vulkan RenderingDevice"):return
	output=OS.get_environment("DOTS_ARTIFACT_DIR")
	if not need(not output.is_empty() and output.is_absolute_path() and DirAccess.make_dir_recursive_absolute(output)==OK and DirAccess.get_files_at(output).is_empty(),"fresh absolute output"):return
	if not load_inputs():return
	if not await run_session(false):return
	if not await run_session(true):return
	report.merge({"scope":"actual linked one-step CPU diagnostic, no production/visual/performance claim; no screenshot or trajectory","engine":Engine.get_version_info(),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"display":DisplayServer.get_name(),"input_sha256":SEED_SHA,"bounds_sha256":BOUNDS_SHA,"fixture_sha256":FIXTURE_SHA,"reference_sha256":REF_SHA,"owner_tag":104,"dt":DT,"skin_ids":Array(skin),"indices":Array(faces),"checks":checks,"receipts":receipts})
	var p:=output.path_join("native-midpoint-firststep.json")
	if not need(not FileAccess.file_exists(p),"fresh receipt JSON"):return
	var f:=FileAccess.open(p,FileAccess.WRITE)
	if not need(f!=null,"write receipt JSON"):return
	f.store_string(JSON.stringify(report,"\t",true,true));f.close()
	if is_instance_valid(retired):retired.free()
	print("NATIVE_MIDPOINT_FIRSTSTEP primary=1 sibling=1 rollback=true images=0 checks=",checks," failures=0")
	get_tree().quit(0)

func load_inputs()->bool:
	for pair in [["res://fixture-4.json",FIXTURE_SHA],["res://neutral-input-f64le.bin",SEED_SHA],["res://holder-bounds-f64le.bin",BOUNDS_SHA],[reference_path,REF_SHA]]:
		if not need(FileAccess.get_sha256(pair[0])==pair[1],"exact source "+str(pair[0])):return false
	fixture_text=FileAccess.get_file_as_string("res://fixture-4.json")
	seed=FileAccess.get_file_as_bytes("res://neutral-input-f64le.bin");bounds=FileAccess.get_file_as_bytes("res://holder-bounds-f64le.bin")
	reference=FileAccess.get_file_as_bytes(reference_path)
	if not need(seed.size()==DOF*3*8 and bounds.size()==652*8 and reference.size()==DOF*3*8,"raw packet shapes"):return false
	var fixture:Dictionary=JSON.parse_string(fixture_text)
	if not need(fixture["owner"]==104 and fixture["v"].size()==405 and fixture["tets"].size()==1536 and fixture["boundary"].size()==512 and fixture["cap"].size()==81 and fixture["skin"].size()==258,"exact topology dimensions"):return false
	var inv:Dictionary={}
	for j in fixture["skin"]:
		var k:=int(j)
		if not need(k>=0 and k<405 and not inv.has(k),"unique skin"):return false
		inv[k]=skin.size();skin.append(k)
	for tri in fixture["boundary"]:
		if not need(tri.size()==3,"triangle topology"):return false
		for i in [0,2,1]:
			if not need(inv.has(int(tri[i])),"boundary skin map"):return false
			faces.append(int(inv[int(tri[i])]))
	for j in fixture["cap"]:caps.append(int(j))
	for i in DOF:
		var a:=seed.decode_double((DOF+i)*8);var b:=seed.decode_double((2*DOF+i)*8)
		if not need(is_finite(a) and is_finite(b),"finite seed q/v"):return false
		q0.append(a);v0.append(b)
	return true

func matte(c:Color)->StandardMaterial3D:
	var m:=StandardMaterial3D.new();m.albedo_color=c;m.roughness=.78;return m

func initial_mesh()->ArrayMesh:
	var vertices:=PackedVector3Array();var normals:=PackedVector3Array();normals.resize(skin.size())
	for j in skin:
		vertices.append(Vector3(q0[3*j],q0[3*j+1],q0[3*j+2]))
	for i in range(0,faces.size(),3):
		var a:=faces[i];var b:=faces[i+1];var c:=faces[i+2]
		var n:Vector3=(vertices[c]-vertices[a]).cross(vertices[b]-vertices[a])
		if not n.is_finite() or n.length_squared()<=0:return null
		normals[a]+=n;normals[b]+=n;normals[c]+=n
	for i in normals.size():
		if normals[i].length_squared()<=0:return null
		normals[i]=normals[i].normalized()
	var arr:Array=[];arr.resize(Mesh.ARRAY_MAX);arr[Mesh.ARRAY_VERTEX]=vertices;arr[Mesh.ARRAY_NORMAL]=normals;arr[Mesh.ARRAY_INDEX]=faces
	var m:=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr);return m

func build_session()->bool:
	room=Node3D.new();room.name="NeutralMidpointFixture";add_child(room)
	pad=MeshInstance3D.new();pad.name="NeutralN4IdentitySkin";pad.mesh=initial_mesh();pad.material_override=matte(Color(.60,.60,.60))
	if not need(pad.mesh!=null and pad.mesh.get_surface_count()==1,"actual initial direct mesh"):return false
	room.add_child(pad);pad.set_meta("material_owner_tag",104)
	holder=StaticBody3D.new();holder.name="RigidHolder";room.add_child(holder);holder.position=Vector3(CENTER,0,-.01);holder.collision_layer=1;holder.collision_mask=1
	shape_node=CollisionShape3D.new();shape_node.name="HolderShape"
	var bs:=BoxShape3D.new();bs.size=Vector3(.5,.5,.02);shape_node.shape=bs;holder.add_child(shape_node)
	var visual:=MeshInstance3D.new();var box:=BoxMesh.new();box.size=bs.size;visual.mesh=box;visual.material_override=matte(Color(.29,.29,.29));holder.add_child(visual)
	holder.force_update_transform();shape_node.force_update_transform()
	var env:=Environment.new();env.background_mode=Environment.BG_COLOR;env.background_color=Color(.075,.082,.09);env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.ambient_light_color=Color(.85,.85,.85);env.ambient_light_energy=.42
	var world:=WorldEnvironment.new();world.environment=env;room.add_child(world)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-35,-40,0);sun.light_energy=.9;sun.shadow_enabled=true;room.add_child(sun)
	var camera:=Camera3D.new();camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.size=.23;camera.near=.01;camera.far=3.;room.add_child(camera);camera.position=Vector3(.34,-.32,.072);camera.look_at(Vector3(0,0,.035),Vector3(0,0,1));camera.current=true
	host=ClassDB.instantiate("MathdotFlesh3D") as Node
	if not need(host!=null and host.has_method("_test_start_midpoint_cpu") and host.has_method("_test_step_midpoint_cpu") and host.has_method("_test_get_midpoint_cpu_capture") and host.has_method("_test_stop_midpoint_cpu"),"actual private native midpoint bindings"):return false
	host.set("active",false);room.add_child(host)
	return need(host.get("active")==false and validate_holder(),"actual inactive host and finite holder")

func validate_holder()->bool:
	var br:=holder.get_rid();var sr:=shape_node.shape.get_rid()
	var t:Transform3D=PhysicsServer3D.body_get_state(br,PhysicsServer3D.BODY_STATE_TRANSFORM)
	var raw:Variant=PhysicsServer3D.shape_get_data(sr)
	return br.is_valid() and sr.is_valid() and shape_node.shape is BoxShape3D and not shape_node.disabled and shape_node.transform==Transform3D.IDENTITY and holder.global_transform==t and t.basis==Basis.IDENTITY and t.origin==Vector3(CENTER,0,-.01) and raw==Vector3(.25,.25,.01) and raw==shape_node.shape.size*.5 and float(t.origin.z)+float(raw.z)==0.0 and PhysicsServer3D.body_get_shape_count(br)==1 and PhysicsServer3D.body_get_shape(br,0)==sr and PhysicsServer3D.body_get_shape_transform(br,0)==Transform3D.IDENTITY and holder.shape_owner_get_owner(holder.shape_find_owner(0))==shape_node

func holder_identity()->Dictionary:
	return {"shape_node_id":shape_node.get_instance_id(),"body_node_id":holder.get_instance_id(),"shape_resource_id":shape_node.shape.get_instance_id(),"body_rid":holder.get_rid().get_id(),"shape_rid":shape_node.shape.get_rid().get_id(),"center_x_m":holder.global_position.x,"center_y_m":holder.global_position.y,"center_z_m":holder.global_position.z,"half_x_m":.25,"half_y_m":.25,"half_z_m":float(shape_node.shape.size.z*.5)}

func start_with(f:String,s:PackedByteArray,b:PackedByteArray)->Dictionary:
	return host.call("_test_start_midpoint_cpu",host.get_path_to(pad),host.get_path_to(shape_node),f,s,b)

func capture()->Dictionary:
	return host.call("_test_get_midpoint_cpu_capture")

func exact_capture(a:Dictionary,b:Dictionary,ids:bool)->bool:
	if not bool(a.get("accepted",false)) or not bool(b.get("accepted",false)) or a["committed_step"]!=b["committed_step"]:return false
	if ids:
		for k in ["mesh_id","mesh_resource_id","mesh_rid","holder"]:
			if a[k]!=b[k]:return false
	for k in ["q","v","render_vertices","render_indices","render_normals","render_surface"]:
		if var_to_bytes(a[k])!=var_to_bytes(b[k]):return false
	return true

func validate_capture(c:Dictionary,step:int)->bool:
	if not need(c.get("accepted",false)==true and c.get("committed_step")==step,"actual capture revision"):return false
	if not need(c["q"] is PackedFloat64Array and c["v"] is PackedFloat64Array and c["render_vertices"] is PackedVector3Array and c["render_normals"] is PackedVector3Array and c["render_indices"]==faces,"actual typed arrays"):return false
	var q:PackedFloat64Array=c["q"];var v:PackedFloat64Array=c["v"];var verts:PackedVector3Array=c["render_vertices"]
	if not need(q.size()==DOF and v.size()==DOF and verts.size()==258 and c["render_normals"].size()==258,"actual packet dimensions"):return false
	if not need(c["mesh_id"]==pad.get_instance_id() and c["mesh_resource_id"]==pad.mesh.get_instance_id() and c["mesh_rid"]==pad.mesh.get_rid().get_id() and pad.global_transform==Transform3D.IDENTITY and pad.get_meta("material_owner_tag")==104 and c["holder"]==holder_identity() and validate_holder(),"actual node, mesh, resource RID and represented holder identity"):return false
	var actual:=pad.mesh.surface_get_arrays(0)
	if not need(var_to_bytes(actual)==var_to_bytes(c["render_surface"]),"actual resource surface independent readback"):return false
	for i in skin.size():
		var j:=3*skin[i]
		if not need(verts[i]==Vector3(q[j],q[j+1],q[j+2]) and c["render_normals"][i].is_finite(),"direct actual skin projection"):return false
	for j in caps:
		if not need(q[3*j+2]==0. and v[3*j+2]==0.,"fixed cap normal only"):return false
	for i in DOF:
		if not need(is_finite(q[i]) and is_finite(v[i]),"finite actual binary64 committed"):return false
	return true

func qv(c:Dictionary)->PackedByteArray:
	var b:PackedByteArray=c["q"].to_byte_array();b.append_array(c["v"].to_byte_array());return b
func qvm(c:Dictionary)->PackedByteArray:
	var b:PackedByteArray=c["candidate_q"].to_byte_array();b.append_array(c["candidate_v"].to_byte_array());b.append_array(c["candidate_qmid"].to_byte_array());return b
func write_bytes(name:String,b:PackedByteArray)->bool:
	var path:=output.path_join(name)
	if not need(not FileAccess.file_exists(path),"fresh receipt "+name):return false
	var f:=FileAccess.open(path,FileAccess.WRITE)
	if not need(f!=null,"write receipt "+name):return false
	f.store_buffer(b);f.close()
	if not need(FileAccess.get_file_as_bytes(path)==b,"exact file readback "+name):return false
	receipts[name]={"sha256":FileAccess.get_sha256(path),"bytes":b.size()};return true

func write_capture(prefix:String,c:Dictionary)->bool:
	return write_bytes(prefix+"-qv.bin",qv(c)) and write_bytes(prefix+"-surface.varbin",var_to_bytes(c["render_surface"])) and write_bytes(prefix+"-vertices.bin",c["render_vertices"].to_byte_array()) and write_bytes(prefix+"-indices.bin",c["render_indices"].to_byte_array()) and write_bytes(prefix+"-normals.bin",c["render_normals"].to_byte_array())

func same_step_stats(a:Dictionary,b:Dictionary)->bool:
	for k in ["abi_version","iterations","evaluations","backtracks","swaps","residual_N","max_linear_residual_N","endpoint","midpoint"]:
		if a[k]!=b[k]:return false
	return true

func candidate_ok(c:Dictionary)->bool:
	if not need(c["candidate_q"] is PackedFloat64Array and c["candidate_v"] is PackedFloat64Array and c["candidate_qmid"] is PackedFloat64Array and c["abi_version"]==1 and c["residual_N"]<.0000029575,"actual prepared candidate/statistics"):return false
	var q:PackedFloat64Array=c["candidate_q"];var v:PackedFloat64Array=c["candidate_v"];var m:PackedFloat64Array=c["candidate_qmid"]
	if not need(q.size()==DOF and v.size()==DOF and m.size()==DOF,"candidate packet shape"):return false
	var eq:=0.0;var ev:=0.0;var em:=0.0;var moved:=0.0
	for i in DOF:
		if not need(is_finite(q[i]) and is_finite(v[i]) and is_finite(m[i]) and m[i]==q0[i]+.5*(q[i]-q0[i]),"true represented midpoint"):return false
		eq=maxf(eq,absf(q[i]-reference.decode_double(i*8)));ev=maxf(ev,absf(v[i]-reference.decode_double((DOF+i)*8)));em=maxf(em,absf(m[i]-reference.decode_double((2*DOF+i)*8)));moved=maxf(moved,absf(q[i]-q0[i]))
	if not need(eq<=.000001 and ev<=.00012 and em<=.0000005 and moved>1e-5,"predeclared empirical tolerance and nonzero actual candidate"):return false
	for g in [c["endpoint"],c["midpoint"]]:
		if not need(absf(g["volume_ratio"]-1.)<=.03 and g["min_J"]>.05 and g["max_skin"]<1.4 and g["max_dome"]<1.4,"original local geometry gates"):return false
	c["max_q_error_m"]=eq;c["max_v_error_m_s"]=ev;c["max_midpoint_error_m"]=em;c["candidate_max_q_delta_m"]=moved;return true

func record(c:Dictionary)->Dictionary:
	var d:Dictionary={}
	for k in ["abi_version","iterations","evaluations","backtracks","swaps","residual_N","max_linear_residual_N","endpoint","midpoint","max_q_error_m","max_v_error_m_s","max_midpoint_error_m","candidate_max_q_delta_m","scratch_mesh_resource_id","scratch_mesh_rid"]:
		d[k]=c[k]
	return d

func run_session(sibling:bool)->bool:
	if not build_session():return false
	# Actual displayed engine has opportunity to upload scene resources; no screenshot.
	for i in 2:
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
	if not sibling:
		var original_mesh_id:=pad.mesh.get_instance_id();var original_rid:=pad.mesh.get_rid().get_id();var original_surface:=var_to_bytes(pad.mesh.surface_get_arrays(0))
		var corrupt:=seed.duplicate();corrupt[100]=corrupt[100]^1
		if not need(start_with(fixture_text,corrupt,bounds).get("accepted",false)==false and capture().get("accepted",false)==false,"corrupted seed refused, no session"):return false
		var bad_bounds:=bounds.duplicate();bad_bounds[0]=bad_bounds[0]^1
		if not need(start_with(fixture_text,seed,bad_bounds).get("accepted",false)==false and capture().get("accepted",false)==false,"corrupted bounds refused, no session"):return false
		if not need(start_with(fixture_text+" ",seed,bounds).get("accepted",false)==false,"corrupted topology refused"):return false
		holder.position=Vector3(CENTER+.001,0,-.01);holder.force_update_transform();shape_node.force_update_transform()
		if not need(start_with(fixture_text,seed,bounds).get("accepted",false)==false,"wrong actual represented holder refused"):return false
		holder.position=Vector3(CENTER,0,-.01);holder.force_update_transform();shape_node.force_update_transform()
		if not need(validate_holder() and pad.mesh.get_instance_id()==original_mesh_id and pad.mesh.get_rid().get_id()==original_rid and var_to_bytes(pad.mesh.surface_get_arrays(0))==original_surface,"restored exact holder and refused starts leave mesh bytes/RID unchanged"):return false
	var start:=start_with(fixture_text,seed,bounds)
	if not need(start.get("accepted",false)==true and start.get("mode")== "actual_linked_midpoint_cpu_test_only" and start.get("owner")==host.get_instance_id() and start.get("skin_ids")==skin and start.get("indices")==faces,"actual native start "+str(start.get("reason",""))):return false
	var initial:=capture()
	if not validate_capture(initial,0):return false
	if not need(initial["q"].to_byte_array()==q0.to_byte_array() and initial["v"].to_byte_array()==v0.to_byte_array() and exact_capture(start,initial,true),"exact seed and committed capture"):return false
	var prefix:="sibling" if sibling else "primary"
	if not write_capture(prefix+"-initial",initial):return false
	if not sibling:
		initial_primary=initial
		report["primary_owner"]=host.get_instance_id();report["primary_holder"]=initial["holder"];report["primary_mesh_id"]=initial["mesh_id"];report["primary_initial_rid"]=initial["mesh_rid"]
		var bad_step:Dictionary=host.call("_test_step_midpoint_cpu",2,DT,false)
		var bad_dt:Dictionary=host.call("_test_step_midpoint_cpu",1,1.0/30.0,false)
		if not need(bad_step.get("accepted",false)==false and bad_dt.get("accepted",false)==false and exact_capture(initial,capture(),true),"bad step/dt exactly unchanged"):return false
		var rolled:Dictionary=host.call("_test_step_midpoint_cpu",1,DT,true)
		if not need(rolled.get("accepted",true)==false and rolled.get("injected_failure")==true and rolled.get("rollback_unchanged")==true and rolled.get("committed_step")==0,"actual prepared rollback"):return false
		if not candidate_ok(rolled):return false
		if not need(exact_capture(initial,rolled["before"],true) and exact_capture(initial,rolled["after"],true) and exact_capture(initial,capture(),true),"rollback exact core, resource RID and full actual arrays"):return false
		if not write_bytes("rollback-candidate-qvqmid.bin",qvm(rolled)) or not write_capture("rollback-before",rolled["before"]) or not write_capture("rollback-after",rolled["after"]):return false
		primary_candidate=qvm(rolled);report["rollback"]=record(rolled)
	else:
		if not need(exact_capture(initial_primary,initial,false) and initial["mesh_id"]!=initial_primary["mesh_id"] and initial["mesh_rid"]!=initial_primary["mesh_rid"] and initial["holder"]["body_rid"]!=initial_primary["holder"]["body_rid"] and initial["holder"]["shape_rid"]!=initial_primary["holder"]["shape_rid"] and host.get_instance_id()!=report["primary_owner"],"fresh sibling exact data but distinct actual IDs"):return false
		report["sibling_owner"]=host.get_instance_id();report["sibling_holder"]=initial["holder"];report["sibling_mesh_id"]=initial["mesh_id"];report["sibling_initial_rid"]=initial["mesh_rid"]
	var accepted:Dictionary=host.call("_test_step_midpoint_cpu",1,DT,false)
	if not need(accepted.get("accepted",false)==true and accepted.get("committed_step")==1 and accepted.get("injected_failure")==false,"actual single step commit "+str(accepted.get("reason",""))):return false
	if not candidate_ok(accepted):return false
	if not need(primary_candidate==qvm(accepted),"discard/reprepare and fresh sibling exact candidate bytes"):return false
	var after:=capture()
	if not validate_capture(after,1):return false
	if not need(exact_capture(after,accepted["committed"],true) and after["mesh_rid"]==accepted["scratch_mesh_rid"] and after["mesh_rid"]!=initial["mesh_rid"] and after["mesh_resource_id"]==accepted["scratch_mesh_resource_id"] and after["q"]==accepted["candidate_q"] and after["v"]==accepted["candidate_v"],"actual committed scratch RID, q/v and independently read resource"):return false
	var second:Dictionary=host.call("_test_step_midpoint_cpu",2,DT,false)
	if not need(second.get("accepted",false)==false and exact_capture(after,capture(),true),"second step refused with exact committed state"):return false
	if not write_bytes(prefix+"-candidate-qvqmid.bin",qvm(accepted)) or not write_capture(prefix+"-committed",after):return false
	if not sibling:
		accepted_primary=accepted;report["primary"]=record(accepted)
	else:
		if not need(exact_capture(accepted_primary["committed"],after,false) and same_step_stats(accepted_primary,accepted),"fresh sibling exact final data and actual statistics"):return false
		report["sibling"]=record(accepted)
	var stopped:Dictionary=host.call("_test_stop_midpoint_cpu")
	if not need(stopped.get("accepted",false)==true and capture().get("accepted",false)==false,"explicit native stop invalidates session"):return false
	if not sibling:
		remove_child(room);retired=room
	else:
		room.queue_free()
	return true
