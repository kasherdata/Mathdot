extends SceneTree
# Ordinary Blender comparison of exact linked-engine fixtures. Diagnostics
# only; never a rendered or accepted finite-view manifest.
const NAMES := ["A_base","B_tall_lean","C_short_broad","D_upper_broad","E_fuller_mid"]
const OUTFITS := ["linen_shirt","tunic_cuff_buckle","shirt_vest_buttons","shirt_vest_open_coat","coat_mantle_free_drape"]
const POSES := ["rest_A","walk_L","walk_R","arms_overhead","arms_forward","elbow_flex","lunge_L","seated","crossbody_twist","deep_crouch"]
const METHODS := ["surface_deform","surface_deform_smooth_shrink","bounded_lbs_smooth_shrink"]
const CAP := 16*1024*1024
# Exact previously authorized generated artifacts, not a Blender download.
const PRIOR_ENGINE := "7ab37291e5de3eecb4c771cbba44300bce3488d0"
const PRIOR_RUN := "53254934181"
const PRIOR_EXPORT_SHA := "f2253d0752bc66451c2b3a3f9d5a068117a5a46d9b0966cf11a6a5bbee0a0737"
const PRIOR_HISTORY_SHA := "5239b3dfd95939ae8f8ee81dd171d1030548d1806111290491bf09462154540c"
const PRIOR_CANDIDATE_SHA := "9e4697ddb0cc7497af55549278b09b7c74f96e8ef3a4eae471bc88621da05a23"
var errors:Array[String]=[]
var checks:=0
var qa:Object
func _initialize()->void:
	call_deferred("run")
func ck(ok:bool,msg:String)->bool:
	checks+=1
	if not ok:
		errors.append(msg)
		printerr("BLENDER_QA_INVALID ",msg)
	return ok
func read_json(path:String,limit:int)->Dictionary:
	if not ck(path.is_absolute_path() and FileAccess.file_exists(path),"input path missing"):return {}
	var f:=FileAccess.open(path,FileAccess.READ)
	if not ck(f!=null and f.get_length()>0 and f.get_length()<=limit,"input size bound"):return {}
	var data:Variant=JSON.parse_string(f.get_as_text())
	f.close()
	if not ck(data is Dictionary,"input JSON dictionary"):return {}
	return data as Dictionary
func digest(raw:PackedByteArray)->String:
	var h:=HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(raw)
	return h.finish().hex_encode()
# JSON.parse_string stores numeric tokens as FLOAT Variants even when the
# JSON number is an integer. Dictionary deep equality is type-sensitive,
# unlike scalar numeric equality. Accept only exact, finite integer values;
# never coerce strings, booleans or fractional counts through int().
func exact_int(value:Variant,wanted:int)->bool:
	if typeof(value)==TYPE_INT:return value==wanted
	if typeof(value)!=TYPE_FLOAT:return false
	var number:float=value
	return is_finite(number) and number==float(wanted)

func exact_number(value:Variant,wanted:float)->bool:
	if typeof(value)!=TYPE_INT and typeof(value)!=TYPE_FLOAT:return false
	var number:float=float(value)
	return is_finite(number) and number==wanted

func exact_count_dictionary(value:Variant,wanted:Dictionary)->bool:
	if typeof(value)!=TYPE_DICTIONARY:return false
	var actual:Dictionary=value
	if actual.size()!=wanted.size():return false
	for key:Variant in wanted:
		if not actual.has(key) or not exact_int(actual[key],wanted[key]):return false
	return true

func unpack(packet:Dictionary,n:int)->PackedByteArray:
	var b:=Marshalls.base64_to_raw(str(packet.get("base64","")))
	if not ck(n>=0 and n<=CAP and b.size()==n and exact_int(packet.get("bytes",-1),n) and digest(b)==str(packet.get("sha256","")),"packed byte length/hash"):return PackedByteArray()
	return b
func decode_vertices(packet:Dictionary,n:int)->PackedVector3Array:
	var b:=unpack(packet,n*12)
	if b.size()!=n*12:return PackedVector3Array()
	var numbers:=b.to_float32_array()
	var v:=PackedVector3Array()
	for j in range(n):
		var p:=Vector3(numbers[3*j],numbers[3*j+1],numbers[3*j+2])
		if not ck(p.is_finite(),"nonfinite vertex"):return PackedVector3Array()
		v.append(p)
	if not ck(v.to_byte_array()==b,"float32 position packet roundtrip"):return PackedVector3Array()
	return v
func decode_indices(packet:Dictionary,n:int,nv:int)->PackedInt32Array:
	var b:=unpack(packet,n*12)
	if b.size()!=n*12:return PackedInt32Array()
	var x:=b.to_int32_array()
	for k:int in x:
		if not ck(k>=0 and k<nv,"triangle index out of bounds"):return PackedInt32Array()
	return x
func mesh(v:PackedVector3Array,ix:PackedInt32Array)->ArrayMesh:
	var arrays:Array=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=v
	arrays[Mesh.ARRAY_INDEX]=ix
	var m:=ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var actual:=m.surface_get_arrays(0)
	if not ck(actual[Mesh.ARRAY_VERTEX]==v and actual[Mesh.ARRAY_INDEX]==ix,"native mesh changed exact exchange geometry"):return null
	return m
func strain(rest:PackedVector3Array,posed:PackedVector3Array,ix:PackedInt32Array)->Dictionary:
	var seen:Dictionary={}
	var lo:=INF
	var hi:=0.0
	var sum:=0.0
	for f in range(ix.size()/3):
		for k in range(3):
			var i:int=ix[3*f+k]
			var j:int=ix[3*f+(k+1)%3]
			var key:=Vector2i(mini(i,j),maxi(i,j))
			if seen.has(key):continue
			seen[key]=true
			var l:float=rest[i].distance_to(rest[j])
			if not ck(l>0,"zero rest garment edge"):return {}
			var r:float=posed[i].distance_to(posed[j])/l
			if not ck(is_finite(r),"nonfinite edge strain"):return {}
			lo=minf(lo,r)
			hi=maxf(hi,r)
			sum+=(r-1.0)*(r-1.0)
	if not ck(seen.size()==1723,"garment topology changed"):return {}
	return {"edges":seen.size(),"min_length_ratio":lo,"max_length_ratio":hi,"rms_relative_length_change":sqrt(sum/seen.size())}
func same_fields(a:Dictionary,b:Dictionary)->bool:
	for k:String in ["body","pose","outfit","withheld","mask_enabled","ordinary_baseline","status","transport_status","smooth_status"]:
		if a.get(k)!=b.get(k):return false
	return true
# Both exports came from the exact diagnostic but distinct linked builds.
# Remove only the two build/report provenance fields for content comparison.
# The entire remaining payload has to be equal, including all raw base64
# packet bytes, stored digests, rest bindings, chart addresses, fifty body/pose
# labels, all 250 historical statuses, and prior successful vertex hashes.
# Both dictionaries are JSON-parsed, hence numeric Variant types agree.
func exact_export_payload(current:Dictionary,prior:Dictionary)->bool:
	if not current.has("engine_commit") or not current.has("historical_report_sha256") or not prior.has("engine_commit") or not prior.has("historical_report_sha256"):return false
	var a:=current.duplicate(false)
	var b:=prior.duplicate(false)
	a.erase("engine_commit")
	a.erase("historical_report_sha256")
	b.erase("engine_commit")
	b.erase("historical_report_sha256")
	return a==b

func report_inputs_match(x:Dictionary,h:Dictionary)->bool:
	return x.get("input_body_sha256")==h.get("input_body_sha256") and x.get("input_exact_body_audit_sha256")==h.get("input_exact_body_audit_sha256") and x.get("selected_face_sha256")==h.get("selected_face_sha256") and x.get("anchor_ids_sha256")==h.get("transport_anchor_ids_sha256")

func exact_prior_success(p:Dictionary,hrow:Dictionary,kind:String)->bool:
	var a:Dictionary=hrow.get("smooth_audits",{}).get("native_lbs_body_same_surface_smooth" if kind=="native" else "frozen_dqs_body_same_surface_smooth",{})
	var prior_key:="prior_"+kind+"_clear"
	var sha_key:="prior_"+kind+"_vertex_sha256"
	if not p.has(prior_key) or typeof(p[prior_key])!=TYPE_BOOL or typeof(a.get("ok"))!=TYPE_BOOL or p[prior_key]!=a.ok:return false
	var recorded:String=p.get(sha_key,"")
	if p[prior_key]:
		return recorded.length()==64 and recorded==a.get("geometry",{}).get("posed_vertex_sha256","")
	return recorded.is_empty()

func run()->void:
	var xfile:=""
	var cfile:=""
	var hfile:=""
	var prior_xfile:=""
	var prior_hfile:=""
	var out:=""
	var expected:=""
	for arg:String in OS.get_cmdline_user_args():
		if arg.begins_with("--export="):xfile=arg.trim_prefix("--export=")
		elif arg.begins_with("--candidates="):cfile=arg.trim_prefix("--candidates=")
		elif arg.begins_with("--historical-report="):hfile=arg.trim_prefix("--historical-report=")
		elif arg.begins_with("--prior-export="):prior_xfile=arg.trim_prefix("--prior-export=")
		elif arg.begins_with("--prior-historical-report="):prior_hfile=arg.trim_prefix("--prior-historical-report=")
		elif arg.begins_with("--output="):out=arg.trim_prefix("--output=")
		elif arg.begins_with("--expected-engine-sha="):expected=arg.trim_prefix("--expected-engine-sha=")
	var engine:=Engine.get_version_info()
	if not ck(expected.length()==40 and expected!=PRIOR_ENGINE and engine.get("hash","")==expected and engine.get("build","")=="custom_build" and ClassDB.class_exists("MathdotOutfitRestQA"),"exact linked Mathdot") or not ck(out.is_absolute_path() and not FileAccess.file_exists(out),"fresh report output"):quit(2);return
	qa=ClassDB.instantiate("MathdotOutfitRestQA")
	var x:=read_json(xfile,CAP)
	var c:=read_json(cfile,CAP)
	var h:=read_json(hfile,64*1024*1024)
	var px:=read_json(prior_xfile,CAP)
	var ph:=read_json(prior_hfile,64*1024*1024)
	if x.is_empty() or c.is_empty() or h.is_empty() or px.is_empty() or ph.is_empty():quit(2);return
	if not ck(FileAccess.get_sha256(prior_xfile)==PRIOR_EXPORT_SHA and FileAccess.get_sha256(prior_hfile)==PRIOR_HISTORY_SHA and FileAccess.get_sha256(cfile)==PRIOR_CANDIDATE_SHA,"prior authorized artifact SHA mismatch"):quit(2);return
	if not ck(FileAccess.get_sha256(xfile)!=PRIOR_EXPORT_SHA and FileAccess.get_sha256(hfile)!=PRIOR_HISTORY_SHA,"current linked export/report must be independently regenerated"):quit(2);return
	if not ck(px.get("schema")=="mathdot_exact_native_mannequin_pose_export_v1" and px.get("engine_commit")==PRIOR_ENGINE and ph.get("engine_commit")==PRIOR_ENGINE and ph.get("engine",{}).get("hash")==PRIOR_ENGINE and ph.get("engine",{}).get("build")=="custom_build" and c.get("engine_commit")==PRIOR_ENGINE and px.get("historical_report_sha256")==PRIOR_HISTORY_SHA and c.get("export_sha256")==PRIOR_EXPORT_SHA and c.get("historical_report_sha256")==PRIOR_HISTORY_SHA,"prior artifact origin chain mismatch"):quit(2);return
	if not ck(exact_export_payload(x,px),"current linked geometry or matrix differs from prior generated export; reuse refused"):quit(2);return
	if not ck(report_inputs_match(px,ph) and report_inputs_match(x,h),"current/prior source input digests disagree"):quit(2);return
	if not ck(x.get("schema")=="mathdot_exact_native_mannequin_pose_export_v1" and c.get("schema")=="mathdot_ordinary_blender_pose_candidates_v1" and x.get("engine_commit")==expected and h.get("engine_commit")==expected and h.get("engine",{}).get("hash")==expected and h.get("engine",{}).get("build")=="custom_build" and x.get("historical_report_sha256")==FileAccess.get_sha256(hfile),"exchange provenance mismatch"):quit(2);return
	if not ck(exact_int(x.get("accepted_views"),0) and exact_int(c.get("accepted_views"),0) and exact_int(h.get("accepted_views"),0) and not h.get("finite_view_gate_passed",true) and x.get("matrix",[]).size()==250 and c.get("matrix")==x.get("matrix") and h.get("cases",[]).size()==250 and x.get("bodies",[]).size()==5 and c.get("bodies",[]).size()==5,"historical 250 denominator"):quit(2);return
	var settings:Dictionary=c.get("settings",{})
	if not ck(exact_number(settings.get("smooth_factor"),.25) and exact_int(settings.get("smooth_iterations"),2) and settings.get("shrinkwrap_method")=="NEAREST_SURFACEPOINT" and settings.get("shrinkwrap_mode")=="OUTSIDE_SURFACE" and exact_number(settings.get("shrinkwrap_offset_m"),.008) and exact_number(settings.get("rest_parity_m"),.000002),"ordinary modifier policy drift"):quit(2);return
	if not ck(exact_int(h.get("smooth_native_clear_of_50"),24) and exact_int(h.get("smooth_frozen_clear_of_50"),42) and exact_int(h.get("smooth_both_clear_of_50"),24) and exact_int(h.get("smooth_withheld_frozen_clear_of_10"),5) and exact_count_dictionary(h.get("smooth_case_status"),{"blocked_body":43,"blocked_fit":168,"blocked_lod":24,"blocked_unmasked_geometry":15}),"historic smooth acceptance prereq not reproduced"):quit(2);return
	if not ck(exact_int(ph.get("smooth_native_clear_of_50"),24) and exact_int(ph.get("smooth_frozen_clear_of_50"),42) and exact_int(ph.get("smooth_both_clear_of_50"),24) and exact_int(ph.get("smooth_withheld_frozen_clear_of_10"),5) and exact_count_dictionary(ph.get("smooth_case_status"),{"blocked_body":43,"blocked_fit":168,"blocked_lod":24,"blocked_unmasked_geometry":15}) and exact_int(ph.get("accepted_views"),0) and not ph.get("finite_view_gate_passed",true) and ph.get("cases",[]).size()==250,"prior historical counts or 250 denominator mismatch"):quit(2);return
	var prior_history_by_key:Dictionary={}
	for r:Dictionary in ph.cases:
		var key:String=r.body+"/"+r.pose+"/"+r.outfit
		if not ck(not prior_history_by_key.has(key) and r.mask_enabled==false,"duplicated or masked prior history row"):quit(2);return
		prior_history_by_key[key]=r
	var history_by_key:Dictionary={}
	for r:Dictionary in h.cases:
		var key:String=r.body+"/"+r.pose+"/"+r.outfit
		if not ck(not history_by_key.has(key) and r.mask_enabled==false,"duplicated or masked historical row"):quit(2);return
		history_by_key[key]=r
	var old:Dictionary={}
	for r:Dictionary in x.matrix:
		var key:String=r.body+"/"+r.pose+"/"+r.outfit
		if not ck(history_by_key.has(key) and prior_history_by_key.has(key) and not old.has(key) and same_fields(r,history_by_key[key]) and same_fields(r,prior_history_by_key[key]),"matrix differs from history"):quit(2);return
		old[key]=r
	var by_body:Dictionary={}
	for b:Dictionary in c.bodies:
		if not ck(b.name in NAMES and not by_body.has(b.name),"candidate body identity"):quit(2);return
		by_body[b.name]=b
	var regions:=PackedInt32Array()
	regions.resize(7232)
	regions.fill(0)
	var q:Dictionary={"body_face_regions":regions,"body_gap":.005,"layer_gap":.005,"chart_gap":.005,"match_tolerance":.0001}
	var outcomes:Dictionary={}
	var method_counts:Dictionary={}
	var native_valid:=0
	var frozen_valid:=0
	var native_bypass:=0
	var frozen_bypass:=0
	var native_recovered:=0
	var both_clear:=0
	var held_recovered:=0
	for idx in range(5):
		var b:Dictionary=x.bodies[idx]
		var name:String=NAMES[idx]
		if not ck(b.name==name and by_body.has(name),"exact body identity"):quit(2);return
		var cb:Dictionary=by_body[name]
		if not ck(cb.get("poses",[]).size()==10 and b.get("poses",[]).size()==10,"pose count"):quit(2);return
		var rb:Dictionary=b.rest_body
		var rg:Dictionary=b.rest_shirt
		if not ck(exact_int(rb.vertices,3618) and exact_int(rb.triangles,7232) and exact_int(rg.vertices,604) and exact_int(rg.triangles,1117),"rest topology counts"):quit(2);return
		var restv:=decode_vertices(rg.xyz_f32le,604)
		var body_ix:=decode_indices(rb.tri_i32le,7232,3618)
		var shirt_ix:=decode_indices(rg.tri_i32le,1117,604)
		if restv.size()!=604 or body_ix.size()!=7232*3 or shirt_ix.size()!=1117*3:quit(2);return
		if unpack(rb.bones_i32le,3618*32).size()!=3618*32 or unpack(rb.weights_f32le,3618*32).size()!=3618*32 or unpack(rg.bones_i32le,604*32).size()!=604*32 or unpack(rg.weights_f32le,604*32).size()!=604*32:quit(2);return
		if unpack(rb.xyz_f32le,3618*12).size()!=3618*12 or unpack(b.chart_faces_i32le,604*4).size()!=604*4 or unpack(b.chart_bary_f32le,604*12).size()!=604*12:quit(2);return
		var strict:bool=cb.get("strict_bind",{}).get("ok",false) and not cb.get("bind_warning_invalid_polygons",true)
		for pi in range(10):
			var p:Dictionary=b.poses[pi]
			var cp:Dictionary=cb.poses[pi]
			var pn:String=POSES[pi]
			# Original order is pinned; no labels or withheld changes.
			if not ck(p.pose==pn and cp.pose==pn and p.withheld==cp.withheld and p.frozen_valid==cp.frozen_valid,"pose/held identity"):quit(2);return
			var k:=name+"/"+pn+"/linen_shirt"
			var result:Dictionary={"prior_native_clear":false,"prior_frozen_clear":false,"native_effective_clear":false,"frozen_effective_clear":false,"methods":{},"blender_status":"blocked_body"}
			if p.frozen_valid:
				for kind:String in ["native","frozen"]:
					if not ck(exact_prior_success(p,history_by_key[k],kind) and exact_prior_success(p,prior_history_by_key[k],kind),"prior successful geometry digest/status did not reproduce"):quit(2);return
			if not p.frozen_valid:
				if not ck(cp.get("state")=="blocked_body" and cp.get("methods",{}).is_empty(),"frozen-invalid body received candidate"):quit(2);return
				outcomes[k]=result
				continue
			for kind:String in ["native","frozen"]:
				var valid:bool=p.native_body_valid if kind=="native" else p.frozen_body_valid_actual
				var prior:bool=p.prior_native_clear if kind=="native" else p.prior_frozen_clear
				var methods:Dictionary=cp.get("methods",{}).get(kind,{})
				result["prior_"+kind+"_clear"]=prior
				if not valid:
					if not ck(methods.get("state")=="blocked_body" and not prior,"invalid body candidate or prior clear"):quit(2);return
					result.methods[kind]={"state":"blocked_body"}
					continue
				if kind=="native":native_valid+=1
				else:frozen_valid+=1
				var packet:Dictionary=p.native_body_xyz_f32le if kind=="native" else p.frozen_body_xyz_f32le
				var bodyv:=decode_vertices(packet,3618)
				if bodyv.size()!=3618:quit(2);return
				var bm:=mesh(bodyv,body_ix)
				if bm==null:quit(2);return
				var expected_methods:Array=METHODS if kind=="native" else METHODS.slice(0,2)
				if not ck(methods.size()==expected_methods.size(),"missing or unknown ordinary method"):quit(2);return
				var tested:Dictionary={}
				var first_clear:=""
				for m:String in expected_methods:
					if not ck(methods.has(m),"missing ordinary method"):quit(2);return
					var t:Dictionary=methods[m]
					var stat_key:=kind+"/"+m
					if not method_counts.has(stat_key):method_counts[stat_key]={"rows":0,"refused":0,"audited":0,"clear":0}
					method_counts[stat_key].rows+=1
					if t.get("state")=="refused":
						if not ck(m!="bounded_lbs_smooth_shrink","independent ordinary chain not attempted"):quit(2);return
						method_counts[stat_key].refused+=1
						tested[m]=t
						continue
					if not ck(t.get("state")=="candidate_geometry_only" and (strict or m=="bounded_lbs_smooth_shrink") and t.get("body_xyz_sha256")==packet.sha256,"untrusted Blender binding or body packet"):quit(2);return
					var gv:=decode_vertices(t.xyz_f32le,604)
					if gv.size()!=604:quit(2);return
					var gm:=mesh(gv,shirt_ix)
					if gm==null:quit(2);return
					var receipt:Dictionary=qa.call("audit_pose_geometry",bm,[{"mesh":gm}],q)
					var good:bool=receipt.get("ok",false)
					if good and not ck(receipt.get("body_closed",false) and receipt.get("exterior_checked",false) and exact_int(receipt.get("exterior_components",0),1) and not receipt.get("budget_exhausted",true) and exact_int(receipt.get("contact_pairs",-1),0) and exact_int(receipt.get("close_pairs",-1),0) and exact_int(receipt.get("unknown_pairs",-1),0),"candidate clear without independent global evidence"):quit(2);return
					method_counts[stat_key].audited+=1
					if good:
						method_counts[stat_key].clear+=1
						if first_clear.is_empty():first_clear=m
					var st:=strain(restv,gv,shirt_ix)
					if st.is_empty():quit(2);return
					tested[m]={"state":"native_global_audited","clear":good,"qa":receipt,"xyz_sha256":t.xyz_f32le.sha256,"edge_strain":st}
				var effective:bool=prior or not first_clear.is_empty()
				result[kind+"_effective_clear"]=effective
				result.methods[kind]=tested
				if prior:
					var previous_sha:String=p.prior_native_vertex_sha256 if kind=="native" else p.prior_frozen_vertex_sha256
					if not ck(previous_sha.length()==64,"existing successful mesh digest missing"):quit(2);return
					result[kind+"_selection"]={"method":"bypass_previous_exact_success","xyz_sha256":previous_sha}
					if kind=="native":native_bypass+=1
					else:frozen_bypass+=1
				elif effective:
					result[kind+"_selection"]={"method":first_clear,"xyz_sha256":tested[first_clear].xyz_sha256}
					if kind=="native":
						native_recovered+=1
						if p.withheld:held_recovered+=1
				else:result[kind+"_selection"]={"method":"none_global_qa_refused"}
			if not p.native_body_valid or not p.frozen_body_valid_actual:
				result.blender_status="blocked_body"
			elif result.native_effective_clear and result.frozen_effective_clear:
				result.blender_status="blocked_lod"
				both_clear+=1
			else:result.blender_status="blocked_unmasked_geometry"
			outcomes[k]=result
	var final:Array=[]
	var counts:Dictionary={}
	for r:Dictionary in x.matrix:
		var rr:Dictionary=r.duplicate(true)
		var key:String=r.body+"/"+r.pose+"/"+r.outfit
		if r.outfit=="linen_shirt":
			if not ck(outcomes.has(key),"missing shirt outcome"):quit(2);return
			rr["ordinary_blender"]=outcomes[key]
			rr["blender_status"]=outcomes[key].blender_status
		else:rr["blender_status"]="blocked_body" if r.smooth_status=="blocked_body" else "blocked_fit"
		counts[rr.blender_status]=int(counts.get(rr.blender_status,0))+1
		final.append(rr)
	if not ck(final.size()==250 and native_valid==39 and frozen_valid==42 and native_bypass==24 and frozen_bypass==42 and both_clear==24+native_recovered and counts.get("blocked_body")==43 and counts.get("blocked_fit")==168 and errors.is_empty(),"preserved denominators and exact previous success invariant"):quit(2);return
	var shared_payload:=x.duplicate(false)
	shared_payload.erase("engine_commit")
	shared_payload.erase("historical_report_sha256")
	var report:Dictionary={"schema":"mathdot_ordinary_blender_reused_linked_qa_NOT_FINAL","engine_commit":expected,"candidate_source_engine_commit":PRIOR_ENGINE,"candidate_source_run_id":PRIOR_RUN,"candidate_source_export_sha256":PRIOR_EXPORT_SHA,"candidate_source_historical_report_sha256":PRIOR_HISTORY_SHA,"exact_prior_current_export_payload_equal":true,"shared_payload_canonical_sha256":digest(JSON.stringify(shared_payload).to_utf8_buffer()),"export_sha256":FileAccess.get_sha256(xfile),"candidate_sha256":FileAccess.get_sha256(cfile),"historical_report_sha256":FileAccess.get_sha256(hfile),"case_status":counts,"native_valid":native_valid,"frozen_valid":frozen_valid,"prior_successes_bypassed":{"native":native_bypass,"frozen":frozen_bypass},"native_recovered":native_recovered,"native_withheld_recovered":held_recovered,"both_clear_of_50":both_clear,"method_counts":method_counts,"cases":final,"checks":checks,"failures":errors,"accepted_views":0,"finite_view_gate_passed":false,"limitations":["ordinary Blender offline diagnostics, no native runtime implementation","prior successful geometry retained by exact digest, no mask or body changes","geometry prerequisite only; authored garments, coverage, LOD, visual acceptance pending"]}
	var raw:=JSON.stringify(report).to_utf8_buffer()
	if not ck(raw.size()<=CAP,"report size limit"):quit(2);return
	var f:=FileAccess.open(out,FileAccess.WRITE)
	if not ck(f!=null,"report open failed"):quit(2);return
	f.store_buffer(raw)
	f.flush()
	var ok:bool=f.get_error()==OK
	f.close()
	if not ck(ok and FileAccess.get_sha256(out)==digest(raw),"report write failed"):quit(2);return
	print("OUTFIT_ORDINARY_BLENDER_REUSED_LINKED_QA_NOT_FINAL rows=250 native_recovered=",native_recovered," native_held_recovered=",held_recovered," paired_clear=",both_clear," accepted_views=0")
	quit(0)
