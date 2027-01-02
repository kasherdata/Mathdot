extends "res://front_fixture.gd"
## Actual linked Mathdot native test-only full252. No reference position replay.
const NATIVE_STEPS:=252
const INJECT_STEPS:=[60,196]
var host:Node
var mode:String
var output:String
var primary_bytes:Array=[]
var initial_primary_bytes:PackedByteArray
var primary_records:Array=[]
var sibling_records:Array=[]
var rollback:Array=[]
var primary_contacts:Array=[]
var primary_identity:Dictionary={}
var sibling_identity:Dictionary={}
var native_checks:=0
var initial_q:PackedFloat64Array
var image_records:Array=[]
var stamp:Label

func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	if not need(args.size()==1 and args[0] in ["native-check","native-render"],"native-check|native-render only"):return
	mode=args[0]
	if not need(ClassDB.class_exists("MathdotFlesh3D") and RenderingServer.get_current_rendering_method()=="forward_plus" and RenderingServer.get_current_rendering_driver_name()=="vulkan" and RenderingServer.get_rendering_device()!=null,"actual linked test-only Forward+ Vulkan engine"):return
	if mode=="native-render" and not need(DisplayServer.get_name().to_lower()!="headless","actual displayed viewport required"):return
	output=OS.get_environment("DOTS_ARTIFACT_DIR")
	if not need(not output.is_empty() and output.is_absolute_path() and DirAccess.make_dir_recursive_absolute(output)==OK and DirAccess.get_files_at(output).is_empty(),"fresh output"):return
	if not need(load_source(),"pinned N4 direct mesh"):return
	if not await run_session(false):return
	if not await run_session(true):return
	if not need(primary_identity.owner!=sibling_identity.owner and primary_identity.mesh_id!=sibling_identity.mesh_id and primary_identity.holder.body_rid!=sibling_identity.holder.body_rid and primary_identity.plate.body_rid!=sibling_identity.plate.body_rid,"fresh sibling actual identities"):return
	if not need(primary_records.size()==NATIVE_STEPS and sibling_records.size()==NATIVE_STEPS and (image_records.size()==NATIVE_STEPS if mode=="native-render" else image_records.is_empty()),"complete actual records"):return
	var report:={"scope":"actual linked Mathdot CPU FEM test-only full252, not production native solver, GPU solver or real-time performance","engine":Engine.get_version_info(),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"display":DisplayServer.get_name(),"mode":mode,"fixture_sha256":FIXTURE_SHA,"source_axes":"local xyz unchanged; z outward normal","fps_requested":60,"frames":NATIVE_STEPS,"owner_tag":owner_tag,"skin_ids":Array(skin_to_volume),"skin_indices":Array(skin_faces),"raw_packet_layout":{"q_bytes":1215*8,"v_bytes":1215*8,"render_vertices_bytes":258*3*4,"render_indices_bytes":1536*4,"render_normals_bytes":258*3*4,"surface_bytes":"remaining bytes: Godot var_to_bytes complete actual ArrayMesh surface arrays"},"primary_identity":primary_identity,"sibling_identity":sibling_identity,"primary":primary_records,"sibling":sibling_records,"rollback":rollback,"images":image_records,"checks":native_checks}
	if not write_json("native-front252.json",report):return
	print("NATIVE_CURVED_FRONT252 mode=",mode," primary=",primary_records.size()," sibling=",sibling_records.size()," images=",image_records.size()," rollback_byte_exact=true failures=0")
	get_tree().quit(0)

func ck(ok:bool,msg:String)->bool:
	native_checks+=1
	return need(ok,msg)

func capture_now()->Dictionary:
	var r:Variant=host.call("_test_get_curved_cpu_capture")
	return r if r is Dictionary else {}

func exact_capture(a:Dictionary,b:Dictionary,ids:bool)->bool:
	if not bool(a.get("accepted",false)) or not bool(b.get("accepted",false)):return false
	for k in ["committed_step","plane_m"]:
		if a.get(k)!=b.get(k):return false
	if ids:
		for k in ["mesh_id","mesh_resource_id","holder","plate"]:
			if a.get(k)!=b.get(k):return false
	for k in ["q","v","render_vertices","render_indices","render_normals","contact_state"]:
		if var_to_bytes(a.get(k))!=var_to_bytes(b.get(k)):return false
	return true

func packet(c:Dictionary)->PackedByteArray:
	# Raw little-endian f64 q/v, then full actual surface arrays serialization.
	var q:PackedFloat64Array=c["q"];var v:PackedFloat64Array=c["v"]
	var b:=q.to_byte_array()
	b.append_array(v.to_byte_array())
	var verts:PackedVector3Array=c["render_vertices"];var indices:PackedInt32Array=c["render_indices"];var normals:PackedVector3Array=c["render_normals"]
	b.append_array(verts.to_byte_array());b.append_array(indices.to_byte_array());b.append_array(normals.to_byte_array())
	b.append_array(var_to_bytes(pad_mesh.mesh.surface_get_arrays(0)))
	return b

func output_bytes(name:String,data:PackedByteArray)->String:
	var path:=output.path_join(name)
	if not ck(not FileAccess.file_exists(path),"fresh packet "+name):return ""
	var f:=FileAccess.open(path,FileAccess.WRITE)
	if not ck(f!=null,"packet write"):return ""
	f.store_buffer(data);f.close()
	if not ck(FileAccess.get_file_as_bytes(path)==data,"packet readback"):return ""
	return FileAccess.get_sha256(path)

func write_json(name:String,doc:Dictionary)->bool:
	var path:=output.path_join(name)
	if not ck(not FileAccess.file_exists(path),"fresh manifest "+name):return false
	var f:=FileAccess.open(path,FileAccess.WRITE)
	if not ck(f!=null,"manifest write"):return false
	f.store_string(JSON.stringify(doc,"\t",true,true));f.close()
	return true

func validate_capture(c:Dictionary,step:int)->bool:
	if not ck(bool(c.get("accepted",false)) and c.get("committed_step")==step,"actual capture step "+str(step)):return false
	if not ck(c["q"] is PackedFloat64Array and c["v"] is PackedFloat64Array and c["render_vertices"] is PackedVector3Array and c["render_indices"] is PackedInt32Array and c["render_normals"] is PackedVector3Array,"ABI packed arrays"):return false
	var q:PackedFloat64Array=c["q"];var v:PackedFloat64Array=c["v"]
	var contact:Dictionary=c["contact_state"]
	var mask:PackedByteArray=contact["positive_upper_mask"]
	if not ck(mask.size()==1215 and bool(contact["valid"])==(step>0),"active contact metadata dimensions"):return false
	var count:=0
	for j in mask.size():
		if not ck(mask[j] in [0,1] and (mask[j]==0 or j%3==2),"positive upper mask encoding"):return false
		count+=int(mask[j])
	if not ck(count==contact["loaded"] and (contact["plane_m"]==c["plane_m"] if step>0 else contact["plane_m"]==0.0 and count==0 and contact["upper_force_N"]==0.0),"active committed metadata"):return false
	var verts:PackedVector3Array=c["render_vertices"];var indices:PackedInt32Array=c["render_indices"];var norms:PackedVector3Array=c["render_normals"]
	if not ck(q.size()==1215 and v.size()==1215 and verts.size()==258 and norms.size()==258 and indices==skin_faces,"actual q/v/skin dimensions"):return false
	if not ck(pad_mesh.get_instance_id()==c["mesh_id"] and pad_mesh.mesh.get_instance_id()==c["mesh_resource_id"] and pad_mesh.transform==Transform3D.IDENTITY and pad_mesh.get_meta("material_owner_tag")==104,"actual mesh identity"):return false
	var actual:=pad_mesh.mesh.surface_get_arrays(0)
	if not ck(var_to_bytes(actual[Mesh.ARRAY_VERTEX])==var_to_bytes(verts) and var_to_bytes(actual[Mesh.ARRAY_INDEX])==var_to_bytes(indices) and var_to_bytes(actual[Mesh.ARRAY_NORMAL])==var_to_bytes(norms),"actual mesh arrays exact readback"):return false
	for i in q.size():
		if not ck(is_finite(q[i]) and is_finite(v[i]),"finite q/v"):return false
	for i in skin_to_volume.size():
		var j:=3*skin_to_volume[i]
		if not ck(verts[i]==Vector3(q[j],q[j+1],q[j+2]) and norms[i].is_finite(),"direct skin identity"):return false
	for j in cap_nodes:
		for axis in 3:
			if not ck(q[3*j+axis]==initial_q[3*j+axis] and v[3*j+axis]==0.0,"fixed cap q/v"):return false
	for j in 405:
		if not ck(q[j*3+2]>=0.0 and q[j*3+2]<=float(c["plane_m"]) and absf(q[j*3])<.125 and absf(q[j*3+1])<.125,"represented finite plate bound"):return false
	return true

func verify_box(c:Dictionary,b:StaticBody3D,s:CollisionShape3D)->bool:
	var p:=body_info(b,s)
	return ck(c["shape_node_id"]==s.get_instance_id() and c["body_node_id"]==b.get_instance_id() and c["shape_resource_id"]==s.shape.get_instance_id() and c["body_rid"]==b.get_rid().get_id() and c["shape_rid"]==s.shape.get_rid().get_id() and c["center_z_m"]==p.body_origin_m[2] and c["half_z_m"]==p.half_extent_m[2] and c["half_x_m"]==p.half_extent_m[0] and c["half_y_m"]==p.half_extent_m[1],"native actual collider IDs/values")

func run_session(sibling:bool)->bool:
	build_scene()
	if not ck(validate_shapes(),"actual stock-style holder/mesh setup"):return false
	# Actual test owner remains inactive, no ordinary simulation tick.
	host=ClassDB.instantiate("MathdotFlesh3D")
	if not ck(host!=null and host.has_method("_test_start_curved_cpu") and host.has_method("_test_step_curved_cpu") and host.has_method("_test_get_curved_cpu_capture") and host.has_method("_test_stop_curved_cpu"),"linked private bindings"):return false
	host.set("active",false);add_child(host)
	if not ck(host.get("active")==false,"inactive owner"):return false
	var result:Variant=host.callv("_test_start_curved_cpu",native_start_inputs(host))
	if not ck(result is Dictionary and bool(result.get("accepted",false)) and result.get("mode")=="actual_linked_curved_cpu_test_only" and result.get("committed_step")==0,"native start "+str(result.get("reason",""))):return false
	if not ck(result["owner"]==host.get_instance_id() and result["mesh_id"]==pad_mesh.get_instance_id() and result["skin_ids"]==skin_to_volume and result["indices"]==skin_faces,"actual native identity mapping"):return false
	if not verify_box(result["holder"],holder,holder_shape) or not verify_box(result["plate"],upper_plate,upper_shape):return false
	initial_q=result["q"]
	var start:=capture_now()
	if not validate_capture(start,0):return false
	if not ck(var_to_bytes(result["q"])==var_to_bytes(start["q"]) and var_to_bytes(result["v"])==var_to_bytes(start["v"]),"initial native core bytes"):return false
	var initial_data:=packet(start)
	if sibling:
		if not ck(initial_data==initial_primary_bytes,"fresh sibling initial raw bytes"):return false
	else:initial_primary_bytes=initial_data
	var initial_name:=("sibling" if sibling else "primary")+"-0000.bin"
	var initial_sha:=output_bytes(initial_name,initial_data)
	if initial_sha.is_empty():return false
	if not ck(int(result["long_double_digits"])>53,"hosted stable retry precision"):return false
	var identity:={"long_double_digits":result["long_double_digits"],"initial_contact":contact_json(start["contact_state"]),"owner":result["owner"],"mesh_id":result["mesh_id"],"holder":result["holder"],"plate":result["plate"],"initial_packet":initial_name,"initial_sha256":initial_sha}
	if sibling:sibling_identity=identity
	else:primary_identity=identity
	if mode=="native-render" and not sibling:
		var layer:=CanvasLayer.new();add_child(layer)
		stamp=Label.new();stamp.position=Vector2(14,8);stamp.add_theme_font_size_override("font_size",15);stamp.add_theme_color_override("font_color",Color.WHITE);layer.add_child(stamp)
		for n in 4:
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
		if not ck(exact_capture(start,capture_now(),true),"idle state unchanged before first native step"):return false
	for i in NATIVE_STEPS:
		var step:=i+1
		var measured:=set_plate_and_measure(nominal_plane(float(step)/60.0))
		if not ck(not measured.is_empty(),"actual plate schedule"):return false
		var before:=capture_now()
		if not validate_capture(before,step-1):return false
		var failed_candidate:Dictionary={}
		if step in INJECT_STEPS and not sibling:
			var old_packet:=packet(before)
			var failed:Variant=host.call("_test_step_curved_cpu",step,true)
			if not ck(failed is Dictionary and failed.get("accepted")==false and failed.get("injected_failure")==true and failed.get("rollback_unchanged")==true and failed.get("committed_step")==step-1 and failed.get("attempted_step")==step,"real candidate injected rollback refusal"):return false
			if not ck(failed["plane_m"]==measured.exact_difference_of_represented_components_m and exact_capture(before,failed["before"],true) and exact_capture(before,failed["after"],true),"rollback same complete core/mesh/RID bytes"):return false
			var after:=capture_now()
			if not ck(exact_capture(before,after,true) and packet(after)==old_packet,"independent rollback surface + core bytes"):return false
			var cq:PackedFloat64Array=failed["candidate_q"];var cv:PackedFloat64Array=failed["candidate_v"]
			var bq:PackedFloat64Array=before["q"];var bv:PackedFloat64Array=before["v"]
			var dq:=0.0;var dv:=0.0
			for j in cq.size():
				dq=maxf(dq,absf(cq[j]-bq[j]));dv=maxf(dv,absf(cv[j]-bv[j]))
			if not ck(cq.size()==1215 and cv.size()==1215 and dq>1e-5 and dv>1e-5,"nontrivial candidate rollback"):return false
			var candidate:=cq.to_byte_array();candidate.append_array(cv.to_byte_array())
			var cand_sha:=output_bytes("rollback-%04d-candidate-qv.bin"%step,candidate)
			var before_sha:=output_bytes("rollback-%04d-before.bin"%step,old_packet)
			var after_sha:=output_bytes("rollback-%04d-after.bin"%step,packet(after))
			if not ck(not cand_sha.is_empty() and not before_sha.is_empty() and before_sha==after_sha,"rollback raw receipts"):return false
			rollback.append({"step":step,"candidate_max_q_delta_m":dq,"candidate_max_v_delta_m_s":dv,"candidate_qv_sha256":cand_sha,"before_sha256":before_sha,"after_sha256":after_sha,"committed_mesh_resource_id":before["mesh_resource_id"],"actual_plate_remains_at_attempt":measured,"before_contact":contact_json(before["contact_state"]),"after_contact":contact_json(after["contact_state"]),"failed_retry_reason":failed["retry_reason"],"failed_stable_events":failed["stable_events"]})
			failed_candidate=failed
		var accepted:Variant=host.call("_test_step_curved_cpu",step,false)
		if not ck(accepted is Dictionary and bool(accepted.get("accepted",false)) and accepted.get("attempted_step")==step and accepted.get("committed_step")==step and accepted.get("injected_failure")==false,"actual commit "+str(step)+" "+str(accepted.get("reason",""))):return false
		if not ck(accepted["plane_m"]==measured.exact_difference_of_represented_components_m and absf(float(accepted["nominal_plane_m"])-float(measured.nominal_bottom_m))<1e-14,"actual exact represented plane"):return false
		if not verify_box(accepted["holder"],holder,holder_shape) or not verify_box(accepted["plate"],upper_plate,upper_shape):return false
		var c:=capture_now()
		if not validate_capture(c,step):return false
		if not ck(exact_capture(c,accepted["committed"],true) and var_to_bytes(c["q"])==var_to_bytes(accepted["candidate_q"]) and var_to_bytes(c["v"])==var_to_bytes(accepted["candidate_v"]),"candidate/committed readback"):return false
		if not ck(c["plane_m"]==accepted["plane_m"] and float(accepted["residual_N"])<2.9575e-6 and float(accepted["min_J"])>.05 and absf(float(accepted["volume_ratio"])-1.0)<=.03 and float(accepted["complementarity_J"])<1e-8*700*.065*.065*.065,"unchanged core acceptance thresholds"):return false
		if not failed_candidate.is_empty():
			if not ck(var_to_bytes(c["q"])==var_to_bytes(failed_candidate["candidate_q"]) and var_to_bytes(c["v"])==var_to_bytes(failed_candidate["candidate_v"]),"retry exact discarded candidate"):return false
			rollback[-1]["retry_qv_bitwise_equal"]=true
			if not ck(failed_candidate["retry_reason"]==accepted["retry_reason"] and var_to_bytes(failed_candidate["stable_events"])==var_to_bytes(accepted["stable_events"]),"retry exact candidate route metadata"):return false
		var data:=packet(c)
		if sibling:
			if not ck(var_to_bytes(c["contact_state"])==primary_contacts[i],"fresh sibling contact metadata bytes"):return false
			if not ck(data==primary_bytes[i],"fresh sibling exact q/v/full mesh array bytes step "+str(step)):return false
		else:
			primary_bytes.append(data)
			primary_contacts.append(var_to_bytes(c["contact_state"]))
		var name:=("sibling" if sibling else "primary")+"-%04d.bin"%step
		var digest:=output_bytes(name,data)
		if digest.is_empty():return false
		var row:={"step":step,"time_s":float(step)/60.0,"plate":measured,"native_plane_m":accepted["plane_m"],"packet":name,"sha256":digest,"packet_bytes":data.size(),"mesh_resource_id":c["mesh_resource_id"],"mesh_instance_id":c["mesh_id"],"holder":c["holder"],"plate_native":c["plate"]}
		row["contact_state"]=contact_json(c["contact_state"])
		row["prior_contact_state"]=contact_json(before["contact_state"])
		for key in ["release_warm_start_retry","stable_line_search_retry","stable_cap_then_warm_retry","retry_reason","stable_events","residual_N","upper_force_N","lower_force_N","complementarity_J","min_J","volume_ratio","linear_residual_N","touch","loaded","newton","pcg","blocked","backtracks"]:row[key]=accepted[key]
		if sibling:sibling_records.append(row)
		else:primary_records.append(row)
		if mode=="native-render" and not sibling:
			stamp.text="MATHDOT LINKED CPU FEM TEST ONLY | FULL 252 NATIVE STEPS\nAccepted step %03d / 252 | t %.3f s | plate %.2f mm | not production solver or FPS"%[step,float(step)/60.0,float(c["plane_m"])*1000.0]
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			if not ck(exact_capture(c,capture_now(),true) and packet(c)==data,"actual commit unchanged during displayed frame"):return false
			var im:=get_viewport().get_texture().get_image()
			var image_name:="frame_%04d.png"%(step-1);var image_path:=output.path_join(image_name)
			if not ck(im!=null and not im.is_empty() and im.get_size()==Vector2i(960,540) and not FileAccess.file_exists(image_path) and im.save_png(image_path)==OK,"actual native viewport PNG"):return false
			image_records.append({"source_step":step,"time_s":float(step)/60.0,"filename":image_name,"sha256":FileAccess.get_sha256(image_path),"state_packet_sha256":digest})
	var stopped:Variant=host.call("_test_stop_curved_cpu")
	if not ck(stopped is Dictionary and bool(stopped.get("accepted",false)),"native owner stop"):return false
	if not ck(not bool(capture_now().get("accepted",true)),"closed owner capture refused"):return false
	for child in get_children():
		remove_child(child);child.free()
	host=null
	return true

func contact_json(c:Dictionary)->Dictionary:
	return {"valid":c["valid"],"loaded":c["loaded"],"plane_m":c["plane_m"],"upper_force_N":c["upper_force_N"],"positive_upper_mask":Array(c["positive_upper_mask"])}
