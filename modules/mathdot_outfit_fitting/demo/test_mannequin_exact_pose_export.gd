extends SceneTree
# Native HEADLESS prerequisite only. Never submit its JSON as a finite-view manifest.
# Single connected body-conformal shirt (not an authored/draped linen garment).
# Poses use one rest garment per shape; no per-pose refitting or weight changes.
const BODIES := ["A_base","B_tall_lean","C_short_broad","D_upper_broad","E_fuller_mid"]
const OUTFITS := ["linen_shirt","tunic_cuff_buckle","shirt_vest_buttons","shirt_vest_open_coat","coat_mantle_free_drape"]
const POSES := ["rest_A","walk_L","walk_R","arms_overhead","arms_forward","elbow_flex","lunge_L","seated","crossbody_twist","deep_crouch"]
const HELD := ["crossbody_twist","deep_crouch"]
const BODY_SHA := ["422a098df09e9219782488a20e641bcd61511db3ec300f96ccd0a93a1aa3618a","60729ffff7dd21717015e48b21b6165a9f1148f52e783cc395f633152abe65ad","9b6ce0ab8588080531bcd73d0805a524fa96bed7b5b58bc5fe4dbcbc5899d777","4b7736ad18455615c5405366420dfb8bbe63f84f14b0b12c1625e56df3149420","330f23e320cc52b67f3742f1d1cadf2a0cb44fc6a347f8f5ded8107b989579f0"]
const EXACT_SHA := "6f38ffd20940e6c75b3daecaf8af51f16abcdacdf34adce9c2d8d1d1c2b2ee5d"
const FACE_SHA := "5cdee370f6fc8b7e006138e3f1041ce1df6033f0ec4b8bd22de2f78d93e4e93c"
const FROZEN_INVALID := {"A_base/deep_crouch":124, "B_tall_lean/deep_crouch":102, "C_short_broad/elbow_flex":9, "C_short_broad/seated":14, "C_short_broad/deep_crouch":138, "D_upper_broad/elbow_flex":4, "D_upper_broad/deep_crouch":118, "E_fuller_mid/deep_crouch":130}
const BODY_GAP := .005
const SOURCE_OFFSET := .004
const OFFSET_STEP := .002
const MAX_ADDITION := .024
const TRANSPORT_OFFSET := .008
const TRANSPORT_EPS := .000002
const ANCHOR_ID_SHA := "aa6e4913b32bded3290ccb37b71fb1669df485b250740e22c27c4e1c38a2f415"
var fit:Object
var qa:Object
var checks:=0
var errors:Array[String]=[]
func _initialize()->void:
	call_deferred("run")
func ck(ok:bool,msg:String)->bool:
	checks+=1
	if not ok:
		errors.append(msg)
		printerr("PREREQUISITE_INVALID ",msg)
	return ok
func read_exact(path:String,sha:String)->Dictionary:
	if not ck(FileAccess.file_exists(path) and FileAccess.get_sha256(path)==sha,"input digest mismatch "+path.get_file()): return {}
	var raw:Variant=JSON.parse_string(FileAccess.get_file_as_string(path))
	if not ck(raw is Dictionary,"input JSON not dictionary "+path.get_file()): return {}
	return raw as Dictionary
func digest(bytes:PackedByteArray)->String:
	var context:=HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	context.update(bytes)
	return context.finish().hex_encode()
func v3(a:Array)->Vector3:
	return Vector3(float(a[0]),float(a[1]),float(a[2]))
func vertices(a:Array)->PackedVector3Array:
	var s:=PackedVector3Array()
	for p:Array in a: s.append(v3(p))
	return s
func indices(a:Array)->PackedInt32Array:
	var s:=PackedInt32Array()
	for f:Array in a: s.append_array(PackedInt32Array(f))
	return s
func array_data(v:PackedVector3Array,i:PackedInt32Array)->Array:
	var a:Array=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=v
	a[Mesh.ARRAY_INDEX]=i
	return a
func mesh_from(v:PackedVector3Array,i:PackedInt32Array)->ArrayMesh:
	var m:=ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,array_data(v,i))
	return m
func body(d:Dictionary)->ArrayMesh:
	var a:=array_data(vertices(d.vertices),indices(d.triangles_clockwise))
	var w:=PackedFloat32Array()
	var j:=PackedInt32Array()
	for i in range(d.vertices.size()):
		w.append_array(PackedFloat32Array(d.joint_weights[i]))
		j.append_array(PackedInt32Array(d.joint_indices[i]))
	a[Mesh.ARRAY_BONES]=j
	a[Mesh.ARRAY_WEIGHTS]=w
	var m:=ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{},Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
	return m
func regions()->PackedInt32Array:
	var r:=PackedInt32Array()
	r.resize(7232)
	r.fill(0)
	return r
func topo(shirt_indices:PackedInt32Array,nv:int)->Dictionary:
	var edges:Dictionary={}
	var adj:Array=[]
	adj.resize(nv)
	for j in range(nv): adj[j]=[]
	for f in range(0,shirt_indices.size(),3):
		for k in range(3):
			var x:int=shirt_indices[f+k]
			var y:int=shirt_indices[f+(k+1)%3]
			var e:=Vector2i(mini(x,y),maxi(x,y))
			edges[e]=int(edges.get(e,0))+1
			adj[x].append(y)
			adj[y].append(x)
	var boundary:Dictionary={}
	for e:Vector2i in edges:
		var count:int=edges[e]
		if count<1 or count>2:return {}
		if count==1:
			if not boundary.has(e.x):boundary[e.x]=[]
			if not boundary.has(e.y):boundary[e.y]=[]
			boundary[e.x].append(e.y)
			boundary[e.y].append(e.x)
	for j:int in boundary:
		if boundary[j].size()!=2:return {}
	var todo:Array=[0]
	var seen:Dictionary={}
	while not todo.is_empty():
		var j:int=todo.pop_back()
		if seen.has(j):continue
		seen[j]=true
		todo.append_array(adj[j])
	var nloops:=0
	var bv:Dictionary={}
	for j:int in boundary:
		if bv.has(j):continue
		nloops+=1
		todo=[j]
		while not todo.is_empty():
			var k:int=todo.pop_back()
			if bv.has(k):continue
			bv[k]=true
			todo.append_array(boundary[k])
	return {"vertices":nv,"triangles":shirt_indices.size()/3,"edges":edges.size(),"connected_vertices":seen.size(),"boundary_loops":nloops,"boundary_edges":boundary.size(),"euler":nv-edges.size()+shirt_indices.size()/3}
func garment(src:ArrayMesh)->Dictionary:
	var a:Array=src.surface_get_arrays(0)
	var v:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var ix:PackedInt32Array=a[Mesh.ARRAY_INDEX]
	var use:Dictionary={}
	var selected:=PackedInt32Array()
	var area:=PackedVector3Array()
	area.resize(v.size())
	var normals:=PackedVector3Array()
	var incident:Array=[]
	incident.resize(v.size())
	for j in range(v.size()): incident[j]=[]
	for f in range(ix.size()/3):
		var t:=Vector3i(ix[3*f],ix[3*f+1],ix[3*f+2])
		var n:Vector3=(v[t.z]-v[t.x]).cross(v[t.y]-v[t.x])
		if not ck(n.length_squared()>0,"degenerate body triangle"):return {}
		normals.append(n.normalized())
		for k in range(3):
			area[t[k]]+=n
			incident[t[k]].append(f)
		var c:Vector3=(v[t.x]+v[t.y]+v[t.z])/3.0
		if c.y>.94 and c.y<1.455 and absf(c.x)<.31:
			selected.append(f)
			for k in range(3): use[t[k]]=true
	if not ck(selected.size()==1117 and use.size()==604 and digest(selected.to_byte_array())==FACE_SHA,"frozen hem/neck/cuff chart selection mismatch"):return {}
	var local_ids:Array=use.keys()
	local_ids.sort()
	var index_by_body_id:Dictionary={}
	var gv:=PackedVector3Array()
	var gix:=PackedInt32Array()
	var af:=PackedInt32Array()
	var bary:=PackedVector3Array()
	var offset:=PackedFloat32Array()
	var reg:=PackedInt32Array()
	var groups:=PackedInt32Array()
	var alignment:=1.0
	for j:int in local_ids:
		# Frozen deterministic exact one-vertex chart. Choose incident face
		# most aligned with the body area-weighted vertex normal. No pose used.
		var n:Vector3=area[j].normalized()
		var f_best:=-1
		var d_best:=-INF
		for f:int in incident[j]:
			var dot:float=normals[f].dot(n)
			if dot>d_best:
				f_best=f
				d_best=dot
		if not ck(f_best>=0 and d_best>.95,"weak chart orientation"):return {}
		alignment=minf(alignment,d_best)
		var b:=Vector3.ZERO
		for k in range(3):
			if ix[3*f_best+k]==j:b[k]=1
		index_by_body_id[j]=gv.size()
		af.append(f_best)
		bary.append(b)
		offset.append(SOURCE_OFFSET)
		reg.append(0)
		groups.append(-1)
		gv.append(v[j]+normals[f_best]*offset[offset.size()-1])
	for f:int in selected:
		for k in range(3): gix.append(int(index_by_body_id[ix[3*f+k]]))
	var topology:Dictionary=topo(gix,gv.size())
	if not ck(topology.get("vertices",0)==604 and topology.get("triangles",0)==1117 and topology.get("edges",0)==1723 and topology.get("connected_vertices",0)==604 and topology.get("boundary_loops",0)==4 and topology.get("boundary_edges",0)==95 and topology.get("euler",0)==-2,"one connected shirt with four open boundaries"):return {}
	var bind_map:=PackedInt32Array()
	for j in range(21):bind_map.append(j)
	var recipe:Dictionary={"source_face_regions":regions(),"target_face_regions":regions(),"surface_maps":[{"face":af,"bary":bary,"offset":offset,"region":reg,"rigid_group":groups}],"rigid_groups":[],"target_bind_map":bind_map,"destination_bind_count":21,"max_influences":8,"max_dropped_mass":.005,"source_match_tolerance":.0001}
	var g:=mesh_from(gv,gix)
	var mat:=StandardMaterial3D.new()
	mat.albedo_color=Color(.42,.32,.23,1)
	g.surface_set_material(0,mat)
	g.surface_set_name(0,"diagnostic_connected_shirt")
	return {"garment":g,"fit_recipe":recipe,"topology":topology,"selected_face_sha256":FACE_SHA,"minimum_anchor_alignment":alignment}
func transform_rows(rows:Array)->Transform3D:
	var b:=Basis(Vector3(rows[0][0],rows[1][0],rows[2][0]),Vector3(rows[0][1],rows[1][1],rows[2][1]),Vector3(rows[0][2],rows[1][2],rows[2][2]))
	return Transform3D(b,Vector3(rows[0][3],rows[1][3],rows[2][3]))
func palette(data:Dictionary,p:Dictionary)->Array:
	var mats:Array=[]
	for k in range(21):
		var m:Transform3D=transform_rows(p.pose_model_matrices[k])*transform_rows(data.inverse_bind_model_matrices[k])
		var a:Vector3=m.basis.x
		var b:Vector3=m.basis.y
		var c:Vector3=m.basis.z
		if not ck(m.is_finite() and absf(m.basis.determinant()-1)<.00001 and absf(a.length_squared()-1)<.00001 and absf(b.length_squared()-1)<.00001 and absf(c.length_squared()-1)<.00001 and absf(a.dot(b))<.00001 and absf(a.dot(c))<.00001 and absf(b.dot(c))<.00001,"original palette non-rigid"):return []
		mats.append(m)
	return mats
func valid_skin(m:ArrayMesh,topology:PackedInt32Array)->bool:
	if m==null or m.get_surface_count()!=1:return false
	var a:Array=m.surface_get_arrays(0)
	var p:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var w:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
	var j:PackedInt32Array=a[Mesh.ARRAY_BONES]
	if a[Mesh.ARRAY_INDEX]!=topology or w.size()!=8*p.size() or j.size()!=w.size():return false
	for x in range(p.size()):
		if not p[x].is_finite():return false
		var sum:=0.0
		for k in range(8):
			var i:=x*8+k
			if not is_finite(w[i]) or w[i]<0 or w[i]>1 or j[i]<0 or j[i]>=21:return false
			sum+=w[i]
		if absf(sum-1.0)>.0005:return false
	return true
func bake(m:ArrayMesh,palette_mats:Array)->ArrayMesh:
	var a:Array=m.surface_get_arrays(0)
	var p:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var w:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
	var j:PackedInt32Array=a[Mesh.ARRAY_BONES]
	var v:=PackedVector3Array()
	for i in range(p.size()):
		var q:=Vector3.ZERO
		for k in range(8):
			var t:Transform3D=palette_mats[j[i*8+k]]
			q+=(t*p[i])*w[i*8+k]
		v.append(q)
	return mesh_from(v,a[Mesh.ARRAY_INDEX])
func pose_audits(b:ArrayMesh,g:ArrayMesh,offline:ArrayMesh,q:Dictionary,mats:Array)->Dictionary:
	var pg:=bake(g,mats)
	var native:Dictionary=qa.call("audit_pose_geometry",b,[{"mesh":pg}],q)
	var mixed:Dictionary=qa.call("audit_pose_geometry",offline,[{"mesh":pg}],q)
	return {"native_lbs_pair":native,"frozen_dqs_body_vs_native_lbs_shirt_diagnostic":mixed}
# This is a separately baked posed surface, not a second deformation of the
# fitted mesh and not a runtime skinning implementation. Only body geometry,
# frozen recipe and constant 8mm enter the candidate. No collision data enter.
# Edge strain relative to the exact frozen fitted rest garment. Diagnostic,
# not a fit criterion; count unique edges, report ratio min/max and RMS.
func garment_strain(rest_v:PackedVector3Array,pose_v:PackedVector3Array,ix:PackedInt32Array)->Dictionary:
	var seen:Dictionary={}
	var lo:=INF
	var hi:=0.0
	var sq:=0.0
	for f in range(ix.size()/3):
		for k in range(3):
			var i:int=ix[3*f+k]
			var j:int=ix[3*f+(k+1)%3]
			var key:=Vector2i(mini(i,j),maxi(i,j))
			if seen.has(key):continue
			seen[key]=true
			var length:float=rest_v[i].distance_to(rest_v[j])
			if length<=0.0:return {"ok":false,"reason":"zero rest garment edge"}
			var ratio:float=pose_v[i].distance_to(pose_v[j])/length
			if not is_finite(ratio):return {"ok":false,"reason":"nonfinite garment edge strain"}
			lo=minf(lo,ratio)
			hi=maxf(hi,ratio)
			sq+=(ratio-1.0)*(ratio-1.0)
	if seen.size()!=1723:return {"ok":false,"reason":"garment changed edge topology"}
	return {"ok":true,"edges":seen.size(),"min_length_ratio":lo,"max_length_ratio":hi,"rms_relative_length_change":sqrt(sq/seen.size())}

func transport_surface(posed:ArrayMesh,rest:ArrayMesh,fitted:ArrayMesh,rec:Dictionary)->Dictionary:
	var pa:Array=posed.surface_get_arrays(0)
	var ra:Array=rest.surface_get_arrays(0)
	var ga:Array=fitted.surface_get_arrays(0)
	var pv:PackedVector3Array=pa[Mesh.ARRAY_VERTEX]
	var rv:PackedVector3Array=ra[Mesh.ARRAY_VERTEX]
	var ri:PackedInt32Array=ra[Mesh.ARRAY_INDEX]
	var gi:PackedInt32Array=ga[Mesh.ARRAY_INDEX]
	var gv:PackedVector3Array=ga[Mesh.ARRAY_VERTEX]
	var chart:Dictionary=rec.surface_maps[0]
	var af:PackedInt32Array=chart.face
	var bary:PackedVector3Array=chart.bary
	if pa[Mesh.ARRAY_INDEX]!=ri or pv.size()!=rv.size() or af.size()!=604 or bary.size()!=604 or gv.size()!=604:
		return {"ok":false,"reason":"inconsistent frozen topology or chart"}
	var output:=PackedVector3Array()
	var ids:=PackedInt32Array()
	var min_ratio:=INF
	var max_rest_error:=0.0
	var max_anchor_error:=0.0
	var min_anchor_distance:=INF
	for j in range(af.size()):
		var f:int=af[j]
		var b:Vector3=bary[j]
		if f<0 or 3*f+2>=ri.size() or b not in [Vector3(1,0,0),Vector3(0,1,0),Vector3(0,0,1)]:
			return {"ok":false,"reason":"invalid frozen one-hot anchor"}
		var i0:int=ri[3*f]
		var i1:int=ri[3*f+1]
		var i2:int=ri[3*f+2]
		var id:int=i0 if b.x==1 else (i1 if b.y==1 else i2)
		ids.append(id)
		var rn:Vector3=(rv[i2]-rv[i0]).cross(rv[i1]-rv[i0])
		var pn:Vector3=(pv[i2]-pv[i0]).cross(pv[i1]-pv[i0])
		var rlen:float=rn.length()
		var plen:float=pn.length()
		if not rn.is_finite() or not pn.is_finite() or rlen<=0.0 or plen<=1e-8*rlen:
			return {"ok":false,"reason":"degenerate posed or rest anchor chart", "vertex":j}
		min_ratio=minf(min_ratio,plen/rlen)
		var rnormal:Vector3=rn/rlen
		var pnormal:Vector3=pn/plen
		var rpos:Vector3=rv[id]+TRANSPORT_OFFSET*rnormal
		max_rest_error=maxf(max_rest_error,rpos.distance_to(gv[j]))
		var pos:Vector3=pv[id]+TRANSPORT_OFFSET*pnormal
		if not pos.is_finite():
			return {"ok":false,"reason":"nonfinite posed cloth vertex","vertex":j}
		var gap:float=(pos-pv[id]).dot(pnormal)
		min_anchor_distance=minf(min_anchor_distance,gap)
		max_anchor_error=maxf(max_anchor_error,absf(gap-TRANSPORT_OFFSET))
		output.append(pos)
	if digest(ids.to_byte_array())!=ANCHOR_ID_SHA or max_rest_error>TRANSPORT_EPS or max_anchor_error>TRANSPORT_EPS:
		return {"ok":false,"reason":"anchor identity or fixed rest/pose offset parity mismatch","max_rest_error_m":max_rest_error,"max_anchor_error_m":max_anchor_error}
	var m:=mesh_from(output,gi)
	m.surface_set_material(0,fitted.surface_get_material(0))
	m.surface_set_name(0,fitted.surface_get_name(0))
	var actual:Array=m.surface_get_arrays(0)
	if actual[Mesh.ARRAY_INDEX]!=gi or actual[Mesh.ARRAY_VERTEX]!=output:
		return {"ok":false,"reason":"baked posed surface lost original mesh indexing or positions"}
	var strain:Dictionary=garment_strain(gv,output,gi)
	if not strain.get("ok",false):return strain
	return {"ok":true,"mesh":m,"posed_vertex_sha256":digest(output.to_byte_array()),"rest_edge_strain":strain,"anchor_ids_sha256":ANCHOR_ID_SHA,"anchor_faces_sha256":digest(af.to_byte_array()),"min_posed_rest_area_ratio":min_ratio,"max_rest_error_m":max_rest_error,"max_anchor_error_m":max_anchor_error,"min_signed_own_anchor_distance_m":min_anchor_distance}

# Native QA is independent of transport and sees all original body and garment
# faces, including self-contact, exterior checks and the original 5mm body gap.
func transport_audit(posed:ArrayMesh,rest:ArrayMesh,fitted:ArrayMesh,rec:Dictionary,q:Dictionary)->Dictionary:
	var before:Array=posed.surface_get_arrays(0).duplicate(true)
	var candidate:Dictionary=transport_surface(posed,rest,fitted,rec)
	if not candidate.get("ok",false):
		return {"generated":false,"ok":false,"geometry":candidate}
	var m:ArrayMesh=candidate.mesh
	candidate.erase("mesh")
	var receipt:Dictionary=qa.call("audit_pose_geometry",posed,[{"mesh":m}],q)
	if not ck(posed.surface_get_arrays(0)==before,"posed body mutated during transport/audit"):
		return {"generated":true,"ok":false,"geometry":candidate,"qa":receipt}
	var good:bool=receipt.get("ok",false)
	if good and not ck(receipt.get("body_closed",false) and receipt.get("exterior_checked",false) and receipt.get("exterior_components",0)==1 and not receipt.get("budget_exhausted",true) and receipt.get("contact_pairs",-1)==0 and receipt.get("close_pairs",-1)==0 and receipt.get("unknown_pairs",-1)==0,"global successful transport audit missing mandatory evidence"):
		good=false
	return {"generated":true,"ok":good,"geometry":candidate,"qa":receipt}

# Full 3618-vertex body area normals, using every incident triangle and
# identical outward clockwise convention to the original anchor mapper.
func all_area_normals(v:PackedVector3Array,ix:PackedInt32Array)->PackedVector3Array:
	var n:=PackedVector3Array()
	n.resize(v.size())
	for f in range(ix.size()/3):
		var i:int=ix[3*f]
		var j:int=ix[3*f+1]
		var k:int=ix[3*f+2]
		var face:Vector3=(v[k]-v[i]).cross(v[j]-v[i])
		if not face.is_finite() or face.length_squared()<=0.0:return PackedVector3Array()
		n[i]+=face
		n[j]+=face
		n[k]+=face
	for j in range(n.size()):
		if not n[j].is_finite() or n[j].length_squared()<=0.0:return PackedVector3Array()
		n[j]=n[j].normalized()
	return n

# Conventional smooth-normal rotation of existing fitted-rest offset vector.
# R(n_rest,n_pose): Rodrigues shortest arc in closed form. No global gap or
# contact information affects output. Degenerate or antipodal charts refuse.
func smooth_surface(posed:ArrayMesh,rest:ArrayMesh,fitted:ArrayMesh,rec:Dictionary)->Dictionary:
	var pa:Array=posed.surface_get_arrays(0)
	var ra:Array=rest.surface_get_arrays(0)
	var ga:Array=fitted.surface_get_arrays(0)
	var pv:PackedVector3Array=pa[Mesh.ARRAY_VERTEX]
	var rv:PackedVector3Array=ra[Mesh.ARRAY_VERTEX]
	var ri:PackedInt32Array=ra[Mesh.ARRAY_INDEX]
	var gi:PackedInt32Array=ga[Mesh.ARRAY_INDEX]
	var gv:PackedVector3Array=ga[Mesh.ARRAY_VERTEX]
	var chart:Dictionary=rec.surface_maps[0]
	var af:PackedInt32Array=chart.face
	var bary:PackedVector3Array=chart.bary
	if pa[Mesh.ARRAY_INDEX]!=ri or pv.size()!=rv.size() or af.size()!=604 or bary.size()!=604 or gv.size()!=604:
		return {"ok":false,"reason":"inconsistent frozen topology or chart"}
	var rn:=all_area_normals(rv,ri)
	var pn:=all_area_normals(pv,ri)
	if rn.size()!=rv.size() or pn.size()!=pv.size():
		return {"ok":false,"reason":"degenerate body face or area normal"}
	var output:=PackedVector3Array()
	var ids:=PackedInt32Array()
	var min_dot:=1.0
	var min_gap:=INF
	var max_offset_error:=0.0
	var max_delta_fixed:=0.0
	var max_rest_error:=0.0
	for j in range(af.size()):
		var f:int=af[j]
		var b:Vector3=bary[j]
		if f<0 or 3*f+2>=ri.size() or b not in [Vector3(1,0,0),Vector3(0,1,0),Vector3(0,0,1)]:
			return {"ok":false,"reason":"invalid original one-hot anchor"}
		var i0:int=ri[3*f]
		var i1:int=ri[3*f+1]
		var i2:int=ri[3*f+2]
		var id:int=i0 if b.x==1 else (i1 if b.y==1 else i2)
		ids.append(id)
		var c:float=clampf(rn[id].dot(pn[id]),-1.0,1.0)
		min_dot=minf(min_dot,c)
		if not is_finite(c) or 1.0+c<=1e-6:
			return {"ok":false,"reason":"antipodal or invalid normal transport","vertex":j,"normal_dot":c}
		var axis:Vector3=rn[id].cross(pn[id])
		var offset:Vector3=gv[j]-rv[id]
		var pface:Vector3=(pv[i2]-pv[i0]).cross(pv[i1]-pv[i0])
		var rface:Vector3=(rv[i2]-rv[i0]).cross(rv[i1]-rv[i0])
		if pface.length_squared()<=0.0 or rface.length_squared()<=0.0:
			return {"ok":false,"reason":"degenerate frozen anchor chart","vertex":j}
		var r_expected:Vector3=rv[id]+TRANSPORT_OFFSET*rface.normalized()
		max_rest_error=maxf(max_rest_error,r_expected.distance_to(gv[j]))
		var rotated:Vector3=offset+axis.cross(offset)+axis.cross(axis.cross(offset))/(1.0+c)
		var pos:Vector3=pv[id]+rotated
		if not pos.is_finite():return {"ok":false,"reason":"nonfinite rotated garment vertex","vertex":j}
		max_offset_error=maxf(max_offset_error,absf((pos-pv[id]).length()-offset.length()))
		min_gap=minf(min_gap,(pos-pv[id]).dot(pface.normalized()))
		max_delta_fixed=maxf(max_delta_fixed,pos.distance_to(pv[id]+TRANSPORT_OFFSET*pface.normalized()))
		output.append(pos)
	if digest(ids.to_byte_array())!=ANCHOR_ID_SHA or max_rest_error>TRANSPORT_EPS or max_offset_error>TRANSPORT_EPS:
		return {"ok":false,"reason":"anchor identity or rotated offset parity mismatch","max_rest_error_m":max_rest_error,"max_offset_length_error_m":max_offset_error}
	var m:=mesh_from(output,gi)
	m.surface_set_material(0,fitted.surface_get_material(0))
	m.surface_set_name(0,fitted.surface_get_name(0))
	var actual:Array=m.surface_get_arrays(0)
	if actual[Mesh.ARRAY_INDEX]!=gi or actual[Mesh.ARRAY_VERTEX]!=output:
		return {"ok":false,"reason":"posed smooth surface changed indexing or positions"}
	var strain:Dictionary=garment_strain(gv,output,gi)
	if not strain.get("ok",false):return strain
	return {"ok":true,"mesh":m,"posed_vertex_sha256":digest(output.to_byte_array()),"rest_edge_strain":strain,"anchor_ids_sha256":ANCHOR_ID_SHA,"anchor_faces_sha256":digest(af.to_byte_array()),"min_normal_dot":min_dot,"max_rest_error_m":max_rest_error,"max_offset_length_error_m":max_offset_error,"min_signed_own_anchor_distance_m":min_gap,"max_delta_from_fixed_transport_m":max_delta_fixed}

func smooth_or_bypass(posed:ArrayMesh,rest:ArrayMesh,fitted:ArrayMesh,rec:Dictionary,q:Dictionary,fixed:Dictionary)->Dictionary:
	# Retain every previously globally clear mesh, including the six
	# frozen-only successes. No smooth geometry or second bake is computed.
	if fixed.get("ok",false):
		return {"mode":"bypass_exact_fixed_success","generated":false,"ok":true,"geometry":fixed.geometry.duplicate(true),"qa":fixed.qa.duplicate(true)}
	# An immutable invalid body cannot be repaired by changing the shirt.
	if not fixed.get("qa",{}).get("body_closed",false):
		return {"mode":"blocked_body","generated":false,"ok":false}
	var before:Array=posed.surface_get_arrays(0).duplicate(true)
	var candidate:Dictionary=smooth_surface(posed,rest,fitted,rec)
	if not candidate.get("ok",false):
		return {"mode":"smooth_refused","generated":false,"ok":false,"geometry":candidate}
	var m:ArrayMesh=candidate.mesh
	candidate.erase("mesh")
	var receipt:Dictionary=qa.call("audit_pose_geometry",posed,[{"mesh":m}],q)
	if not ck(posed.surface_get_arrays(0)==before,"smooth candidate mutated posed body"):
		return {"mode":"smooth_attempted","generated":true,"ok":false,"geometry":candidate,"qa":receipt}
	var good:bool=receipt.get("ok",false)
	if good and not ck(receipt.get("body_closed",false) and receipt.get("exterior_checked",false) and receipt.get("exterior_components",0)==1 and not receipt.get("budget_exhausted",true) and receipt.get("contact_pairs",-1)==0 and receipt.get("close_pairs",-1)==0 and receipt.get("unknown_pairs",-1)==0,"global smooth success missing required evidence"):
		good=false
	return {"mode":"smooth_attempted","generated":true,"ok":good,"geometry":candidate,"qa":receipt}

# Raw packed bytes are preserved, not decimal round-tripped. Endian and
# float/vector-width are checked before export; downstream validates digests.
func byte_packet(raw:PackedByteArray)->Dictionary:
	return {"bytes":raw.size(),"sha256":digest(raw),"base64":Marshalls.raw_to_base64(raw)}

func export_mesh(m:ArrayMesh,skinned:bool)->Dictionary:
	var a:Array=m.surface_get_arrays(0)
	var v:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var i:PackedInt32Array=a[Mesh.ARRAY_INDEX]
	var d:Dictionary={"vertices":v.size(),"triangles":i.size()/3,"xyz_f32le":byte_packet(v.to_byte_array()),"tri_i32le":byte_packet(i.to_byte_array())}
	if skinned:
		var w:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
		var j:PackedInt32Array=a[Mesh.ARRAY_BONES]
		d["bones_i32le"]=byte_packet(j.to_byte_array())
		d["weights_f32le"]=byte_packet(w.to_byte_array())
	return d

func position_packet(m:ArrayMesh)->Dictionary:
	var v:PackedVector3Array=m.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	return byte_packet(v.to_byte_array())

func run()->void:
	var folder:=""
	var out:=""
	var expected_sha:=""
	var export_path:=""
	for arg:String in OS.get_cmdline_user_args():
		if arg.begins_with("--fixtures="):folder=arg.trim_prefix("--fixtures=")
		elif arg.begins_with("--output="):out=arg.trim_prefix("--output=")
		elif arg.begins_with("--expected-engine-sha="):expected_sha=arg.trim_prefix("--expected-engine-sha=")
		elif arg.begins_with("--pose-export="):export_path=arg.trim_prefix("--pose-export=")
	var engine:=Engine.get_version_info()
	if not ck(folder.is_absolute_path() and out.is_absolute_path() and not FileAccess.file_exists(out),"fresh absolute inputs/output required") or not ck(expected_sha.length()==40 and engine.get("hash","")==expected_sha and engine.get("build","")=="custom_build","exact custom linked Mathdot required") or not ck(ClassDB.class_exists("MathdotOutfitFitting") and ClassDB.class_exists("MathdotOutfitRestQA"),"native classes required"):
		quit(2)
		return
	if not ck(export_path.is_absolute_path() and export_path!=out and not FileAccess.file_exists(export_path),"fresh separate absolute pose export required") or not ck(PackedInt32Array([0x01020304]).to_byte_array().hex_encode()=="04030201" and PackedVector3Array([Vector3(1,2,3)]).to_byte_array().hex_encode()=="0000803f0000004000004040","export requires little-endian 32-bit Godot vectors"):quit(2);return
	fit=ClassDB.instantiate("MathdotOutfitFitting")
	qa=ClassDB.instantiate("MathdotOutfitRestQA")
	var exact:=read_exact(folder.path_join("exact_diffused.json"),EXACT_SHA)
	if exact.is_empty():quit(2);return
	var statuses:Dictionary={}
	for row:Dictionary in exact.results:
		var name:String=String(row.body).trim_suffix("_diffused8")
		var p:String=row.pose
		var k:=name+"/"+p
		var ct:int=int(row.summary.contacts)
		var valid:bool=int(row.return_code)==0 and int(row.summary.self_clear)==1 and ct==0 and int(row.summary.unknown)==0 and int(row.summary.budget)==0
		if not ck(name in BODIES and p in POSES and row.withheld==(p in HELD) and not statuses.has(k) and valid==(not FROZEN_INVALID.has(k)) and (valid or ct==int(FROZEN_INVALID.get(k,-1))),"frozen exact audit row mismatch "+k):
			quit(2)
			return
		statuses[k]={"valid":valid,"receipt":row}
	if not ck(statuses.size()==50 and FROZEN_INVALID.size()==8,"frozen complete body grid"):quit(2);return
	var datasets:Array=[]
	for i in range(5):
		var d:=read_exact(folder.path_join(BODIES[i]+"_diffused8.json"),BODY_SHA[i])
		if d.is_empty():quit(2);return
		if not ck(d.vertices.size()==3618 and d.triangles_clockwise.size()==7232 and d.slots==8 and d.bone_names.size()==21 and d.poses.size()==10 and (i==0 or d.triangles_clockwise==datasets[0].triangles_clockwise),"frozen original mesh and topology"):
			quit(2)
			return
		datasets.append(d)
	var src:=body(datasets[0])
	var cloth:=garment(src)
	if cloth.is_empty():quit(2);return
	var g:ArrayMesh=cloth.garment
	var shirt_ix:PackedInt32Array=g.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
	var src_arrays:=src.surface_get_arrays(0).duplicate(true)
	var g_arrays:=g.surface_get_arrays(0).duplicate(true)
	var rec0:Dictionary=cloth.fit_recipe.duplicate(true)
	var q:Dictionary={"body_face_regions":regions(),"body_gap":BODY_GAP,"layer_gap":.005,"chart_gap":.005,"match_tolerance":.0001}
	# Freeze bounded repair before pose checks. Same rest fit for train and held-out;
	# poses never influence offset choices; this is not a pose-aware optimizer.
	var prop:Dictionary={"step_m":OFFSET_STEP,"max_addition_m":MAX_ADDITION,"max_candidates":16,"max_audits":16,"pose_transforms":[]}
	var rows:Array=[]
	var rest_reports:Array=[]
	var counts:Dictionary={}
	var native_clear:=0
	var mixed_clear:=0
	var ordinary_clear:=0
	var recovered_native:=0
	var lost_native:=0
	var frozen_body_blocks:=0
	var transport_counts:Dictionary={}
	var transport_native_clear:=0
	var transport_frozen_clear:=0
	var transport_pair_clear:=0
	var transport_recovered_native:=0
	var transport_lost_native:=0
	var transport_held_native:=0
	var transport_held_frozen:=0
	var transport_native_body_blocks:=0
	var transport_generated:=0
	var smooth_counts:Dictionary={}
	var smooth_native_clear:=0
	var smooth_frozen_clear:=0
	var smooth_both_clear:=0
	var smooth_native_attempts:=0
	var smooth_frozen_attempts:=0
	var smooth_native_bypass:=0
	var smooth_frozen_bypass:=0
	var smooth_both_bypass:=0
	var smooth_held_native:=0
	var smooth_held_frozen:=0
	var exported_bodies:Array=[]
	for i in range(5):
		var name:String=BODIES[i]
		var d:Dictionary=datasets[i]
		var tgt:=body(d)
		var t_arrays:=tgt.surface_get_arrays(0).duplicate(true)
		var body_ix:PackedInt32Array=t_arrays[Mesh.ARRAY_INDEX]
		if not ck(valid_skin(tgt,body_ix),"native decoded body weight validation "+name):quit(2);return
		# Ordinary direct Stage1 first. Do not use bounded result to define baseline.
		var old:Dictionary=fit.call("fit",src,tgt,g,cloth.fit_recipe)
		var base:ArrayMesh=old.get("mesh",null)
		var old_rest:Dictionary={}
		if old.get("ok",false):
			if not ck(valid_skin(base,shirt_ix) and base.surface_get_material(0)==g.surface_get_material(0),"ordinary topology/bind/material invariant"):quit(2);return
			old_rest=qa.call("audit",tgt,[{"mesh":base}],q)
		else:
			if not ck(base==null and old.has("reason"),"ordinary refusal leaked mesh"):quit(2);return
		var result:Dictionary=fit.call("fit_layered",src,tgt,[{"garment":g,"fit_recipe":cloth.fit_recipe}],q,prop)
		var candidate:ArrayMesh=null
		var candidate_rest:Dictionary={}
		var extra:Variant=null
		if result.get("ok",false):
			if not ck(result.get("meshes",[]).size()==1 and result.get("offset_additions",[]).size()==1 and result.get("pose_count",-1)==0,"one rest-only bounded result"):quit(2);return
			candidate=result.meshes[0]
			extra=result.offset_additions[0]
			if not ck(valid_skin(candidate,shirt_ix) and candidate.surface_get_material(0)==g.surface_get_material(0) and float(extra)>=0 and float(extra)<=MAX_ADDITION and absf(float(extra)/OFFSET_STEP-roundf(float(extra)/OFFSET_STEP))<.0001,"bounded topology/bind/material invariant"):quit(2);return
			candidate_rest=qa.call("audit",tgt,[{"mesh":candidate}],q)
			if not ck(candidate_rest.get("ok",false),"independent native rest audit contradicted accepted fit"):quit(2);return
		else:
			if not ck(not result.has("mesh") and not result.has("meshes") and result.has("reason"),"bounded transactional refusal"):quit(2);return
		var candidate_snapshot:Array=[]
		var rest_transport:Dictionary={}
		var rest_smooth:Dictionary={}
		if candidate!=null:
			if not ck(absf(SOURCE_OFFSET+float(extra)-TRANSPORT_OFFSET)<1e-7,"historical bounded rest offset differs from fixed 8mm"):quit(2);return
			candidate_snapshot=candidate.surface_get_arrays(0).duplicate(true)
			rest_transport=transport_audit(tgt,tgt,candidate,cloth.fit_recipe,q)
			if not ck(rest_transport.get("generated",false) and rest_transport.get("ok",false),"fixed transport did not reproduce globally clear rest fit"):quit(2);return
			rest_smooth=smooth_surface(tgt,tgt,candidate,cloth.fit_recipe)
			if not ck(rest_smooth.get("ok",false),"smooth transport rejected original rest geometry"):quit(2);return
			var smooth_rest_mesh:ArrayMesh=rest_smooth.mesh
			var sv:PackedVector3Array=smooth_rest_mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			var cv:PackedVector3Array=candidate_snapshot[Mesh.ARRAY_VERTEX]
			var rest_parity:=0.0
			for j in range(cv.size()):rest_parity=maxf(rest_parity,sv[j].distance_to(cv[j]))
			rest_smooth.erase("mesh")
			rest_smooth["max_rest_pose_vertex_error_m"]=rest_parity
			if not ck(rest_parity<=TRANSPORT_EPS,"smooth rest transport changed fitted rest geometry"):quit(2);return
		if not ck(candidate!=null,"export requires exact previously validated fitted rest shirt"):quit(2);return
		var fit_map:Dictionary=cloth.fit_recipe.surface_maps[0]
		var fit_faces:PackedInt32Array=fit_map.face
		var fit_bary:PackedVector3Array=fit_map.bary
		var body_export:Dictionary={"name":name,"body_source_sha256":BODY_SHA[i],"rest_body":export_mesh(tgt,true),"rest_shirt":export_mesh(candidate,true),"chart_faces_i32le":byte_packet(fit_faces.to_byte_array()),"chart_bary_f32le":byte_packet(fit_bary.to_byte_array()),"poses":[]}
		var fit_receipt:Dictionary=result.duplicate()
		fit_receipt.erase("meshes")
		rest_reports.append({"body":name,"ordinary_fit_ok":old.get("ok",false),"ordinary_reason":old.get("reason",""),"ordinary_rest_qa":old_rest,"bounded_fit":fit_receipt,"bounded_rest_qa_independent":candidate_rest,"offset_addition_m":extra,"fixed_transport_rest":rest_transport,"smooth_rest_control":rest_smooth})
		for p:Dictionary in d.poses:
			var pn:String=p.name
			var key:=name+"/"+pn
			if not ck(statuses.has(key) and p.withheld==(pn in HELD),"original pose label/split mismatch "+key):quit(2);return
			var frozen:Dictionary=statuses[key]
			var pose_export:Dictionary={"pose":pn,"withheld":pn in HELD,"frozen_valid":frozen.valid}
			var row:Dictionary={"body":name,"pose":pn,"outfit":"linen_shirt","withheld":pn in HELD,"mask_enabled":false,"ordinary_baseline":"not_run","status":"blocked_fit","reason":"rest fit refused; no pose garment"}
			row["transport_status"]="blocked_fit"
			row["transport_reason"]="rest fit refused; no transport"
			row["smooth_status"]="blocked_fit"
			row["smooth_reason"]="original bounded rest fit unavailable"
			if not frozen.valid:
				row["transport_status"]="blocked_body"
				row["transport_reason"]="original frozen invalid body"
				row["smooth_status"]="blocked_body"
				row["smooth_reason"]="original frozen invalid body"
				row.status="blocked_body"
				row.reason="exact frozen body contact; no garment evaluation"
				row.block_evidence=frozen.receipt
			else:
				var mats:=palette(d,p)
				if mats.size()!=21:quit(2);return
				var native_body:=bake(tgt,mats)
				var frozen_body:=mesh_from(vertices(p.positions),body_ix)
				var bv:PackedVector3Array=native_body.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
				var fv:PackedVector3Array=frozen_body.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
				var discrepancy:=0.0
				pose_export["native_body_xyz_f32le"]=position_packet(native_body)
				pose_export["frozen_body_xyz_f32le"]=position_packet(frozen_body)
				pose_export["bounded_lbs_shirt_xyz_f32le"]=position_packet(bake(candidate,mats))
				if base!=null:pose_export["ordinary_lbs_shirt_xyz_f32le"]=position_packet(bake(base,mats))
				for j in range(bv.size()):discrepancy=maxf(discrepancy,bv[j].distance_to(fv[j]))
				row["native_vs_frozen_body_max_m"]=discrepancy
				var ob:=false
				var cb:=false
				if base!=null:
					var audit:=pose_audits(native_body,base,frozen_body,q,mats)
					row["ordinary_pose_audits"]=audit
					ob=old_rest.get("ok",false) and audit.native_lbs_pair.get("ok",false)
					row.ordinary_baseline="pass" if ob else "refuse"
				else:
					row.ordinary_baseline="refuse"
				if ob:ordinary_clear+=1
				if candidate!=null:
					var audit:=pose_audits(native_body,candidate,frozen_body,q,mats)
					row["bounded_pose_audits"]=audit
					cb=candidate_rest.get("ok",false) and audit.native_lbs_pair.get("ok",false)
					if cb:
						native_clear+=1
						if not ob:recovered_native+=1
					elif ob:lost_native+=1
					if audit.frozen_dqs_body_vs_native_lbs_shirt_diagnostic.get("ok",false):mixed_clear+=1
					if not audit.native_lbs_pair.get("body_closed",false):
						row.status="blocked_body"
						row.reason="native CPU LBS body not certified; separate from frozen offline body"
					elif not cb:
						row.status="blocked_unmasked_geometry"
						row.reason="native paired LBS unmasked pose audit refused"
					elif not audit.frozen_dqs_body_vs_native_lbs_shirt_diagnostic.get("ok",false):
						row.status="blocked_unmasked_geometry"
						row.reason="native LBS pair clear; mixed offline-body stress refused (diagnostic only)"
					else:
						row.status="blocked_lod"
						row.reason="geometry prerequisite only; authored garment/LOD/coverage/render/visual gates pending"
				elif ob:
					lost_native+=1
				if candidate!=null:
					var tna:Dictionary=transport_audit(native_body,tgt,candidate,cloth.fit_recipe,q)
					var tfa:Dictionary=transport_audit(frozen_body,tgt,candidate,cloth.fit_recipe,q)
					row["transport_audits"]={"native_lbs_body_same_surface_transport":tna,"frozen_dqs_body_same_surface_transport":tfa}
					var tn:bool=tna.get("ok",false)
					var tf:bool=tfa.get("ok",false)
					var tg:bool=tna.get("generated",false) and tfa.get("generated",false)
					if tg:transport_generated+=1
					if tn:
						transport_native_clear+=1
						if pn in HELD:transport_held_native+=1
						if not cb:transport_recovered_native+=1
					elif cb:transport_lost_native+=1
					if tf:
						transport_frozen_clear+=1
						if pn in HELD:transport_held_frozen+=1
					if tn and tf:transport_pair_clear+=1
					var nbody:bool=tna.get("qa",{}).get("body_closed",false)
					var fbody:bool=tfa.get("qa",{}).get("body_closed",false)
					if not tg:
						row.transport_status="blocked_unmasked_geometry"
						row.transport_reason="transport refused; chart or topology invalid"
					elif not nbody or not fbody:
						if not nbody:transport_native_body_blocks+=1
						row.transport_status="blocked_body"
						row.transport_reason="independent audit refused at least one actual posed body"
					elif not tn or not tf:
						row.transport_status="blocked_unmasked_geometry"
						row.transport_reason="global unmasked transport QA refused at least one paired geometry"
					else:
						row.transport_status="blocked_lod"
						row.transport_reason="paired geometry prerequisite only; no authored garment, LOD, coverage or rendered views"
					var sna:Dictionary=smooth_or_bypass(native_body,tgt,candidate,cloth.fit_recipe,q,tna)
					var sfa:Dictionary=smooth_or_bypass(frozen_body,tgt,candidate,cloth.fit_recipe,q,tfa)
					row["smooth_audits"]={"native_lbs_body_same_surface_smooth":sna,"frozen_dqs_body_same_surface_smooth":sfa}
					var sn:bool=sna.get("ok",false)
					var sf:bool=sfa.get("ok",false)
					if tn:
						if not ck(sn and sna.mode=="bypass_exact_fixed_success" and sna.geometry==tna.geometry and sna.qa==tna.qa,"lost or changed prior clear native transport"):quit(2);return
						smooth_native_bypass+=1
					elif sna.mode!="blocked_body":smooth_native_attempts+=1
					if tf:
						if not ck(sf and sfa.mode=="bypass_exact_fixed_success" and sfa.geometry==tfa.geometry and sfa.qa==tfa.qa,"lost or changed prior clear frozen transport"):quit(2);return
						smooth_frozen_bypass+=1
					elif sfa.mode!="blocked_body":smooth_frozen_attempts+=1
					if tn and tf:smooth_both_bypass+=1
					if sn:
						smooth_native_clear+=1
						if pn in HELD:smooth_held_native+=1
					if sf:
						smooth_frozen_clear+=1
						if pn in HELD:smooth_held_frozen+=1
					if sn and sf:smooth_both_clear+=1
					pose_export["native_body_valid"]=tna.get("qa",{}).get("body_closed",false)
					pose_export["frozen_body_valid_actual"]=tfa.get("qa",{}).get("body_closed",false)
					pose_export["prior_native_clear"]=sn
					pose_export["prior_frozen_clear"]=sf
					pose_export["prior_native_vertex_sha256"]=sna.get("geometry",{}).get("posed_vertex_sha256","") if sn else ""
					pose_export["prior_frozen_vertex_sha256"]=sfa.get("geometry",{}).get("posed_vertex_sha256","") if sf else ""
					if sna.mode=="blocked_body" or sfa.mode=="blocked_body":
						row.smooth_status="blocked_body"
						row.smooth_reason="immutable posed body failed initial independent body QA"
					elif not sn or not sf:
						row.smooth_status="blocked_unmasked_geometry"
						row.smooth_reason="at least one consistent smooth/bypassed pair refused globally"
					else:
						row.smooth_status="blocked_lod"
						row.smooth_reason="same-method paired geometry prerequisite only; no authored garment or visual acceptance"
			body_export.poses.append(pose_export)
			for o:String in OUTFITS:
				var r:Dictionary=row.duplicate(true) if o=="linen_shirt" else {"body":name,"pose":pn,"outfit":o,"withheld":pn in HELD,"mask_enabled":false,"ordinary_baseline":"not_run","status":"blocked_fit","reason":"outfit not authored; outside single-shirt prerequisite"}
				if o!="linen_shirt":
					r["transport_status"]="blocked_fit"
					r["transport_reason"]="outfit not authored; outside single-shirt prerequisite"
					r["smooth_status"]="blocked_fit"
					r["smooth_reason"]="outfit not authored; outside single-shirt prerequisite"
				if not frozen.valid:
					r["transport_status"]="blocked_body"
					r["transport_reason"]="original frozen invalid body"
					r["smooth_status"]="blocked_body"
					r["smooth_reason"]="original frozen invalid body"
					r.status="blocked_body"
					r.reason="exact frozen body contact; no garment evaluation"
					r.block_evidence=frozen.receipt
					frozen_body_blocks+=1
				rows.append(r)
				counts[r.status]=int(counts.get(r.status,0))+1
				transport_counts[r.transport_status]=int(transport_counts.get(r.transport_status,0))+1
				smooth_counts[r.smooth_status]=int(smooth_counts.get(r.smooth_status,0))+1
		exported_bodies.append(body_export)
		if candidate!=null and not ck(candidate.surface_get_arrays(0)==candidate_snapshot and valid_skin(candidate,shirt_ix),"fitted rest garment or its original bone binding mutated"):quit(2);return
		if not ck(tgt.surface_get_arrays(0)==t_arrays,"target rest body unchanged "+name):quit(2);return
	if not ck(src.surface_get_arrays(0)==src_arrays and g.surface_get_arrays(0)==g_arrays and cloth.fit_recipe==rec0,"source garment and recipe unchanged") or not ck(rows.size()==250 and frozen_body_blocks==40,"complete 250-row denominator; 40 frozen invalid rows retained"):quit(2);return
	var dedup:Dictionary={}
	for r:Dictionary in rows:
		var k:String=r.body+"/"+r.outfit+"/"+r.pose
		if not ck(not dedup.has(k),"duplicate matrix row"):quit(2);return
		dedup[k]=true
	var report:Dictionary={"mode":"native_headless_single_mannequin_shirt_prerequisite_NOT_FINAL","finite_view_gate_passed":false,"universal_view_claim":false,"engine":engine,"engine_commit":expected_sha,"input_body_sha256":BODY_SHA,"input_exact_body_audit_sha256":EXACT_SHA,"topology":cloth.topology,"selected_face_sha256":FACE_SHA,"minimum_anchor_alignment":cloth.minimum_anchor_alignment,"original_offset_m":SOURCE_OFFSET,"offset_step_m":OFFSET_STEP,"max_addition_m":MAX_ADDITION,"body_gap_m":BODY_GAP,"case_status":counts,"planned_views":12000,"accepted_views":0,"frozen_valid_bodies":42,"frozen_invalid_body_rows":frozen_body_blocks,"ordinary_native_lbs_clear_of_50_shirt_poses":ordinary_clear,"bounded_native_lbs_clear_of_50_shirt_poses":native_clear,"bounded_mixed_method_clear_of_50_shirt_poses":mixed_clear,"recovered_native":recovered_native,"lost_native":lost_native,"rest_reports":rest_reports,"cases":rows,"checks":checks,"failures":errors,"inputs_unchanged":true,"limitations":["one diagnostic body-conformal shirt, not actual authored linen/drape","no multilayer fitting, body mask, LOD, coverage or render","native decoded CPU LBS paired body and shirt; frozen Blender DQS/corrective-smoothed body vs LBS shirt is only a separate cross-method stress diagnostic","four outfits not authored; their admissible rows explicitly blocked_fit","no final finite-view gate or production acceptance"]}
	report["mode"]="native_headless_mannequin_fixed_same_surface_transport_NOT_FINAL"
	report["transport_offset_m"]=TRANSPORT_OFFSET
	report["transport_tolerance_m"]=TRANSPORT_EPS
	report["transport_anchor_ids_sha256"]=ANCHOR_ID_SHA
	report["transport_case_status"]=transport_counts
	report["transport_generated_of_50_shirt_poses"]=transport_generated
	report["transport_native_clear_of_50_shirt_poses"]=transport_native_clear
	report["transport_frozen_clear_of_50_shirt_poses"]=transport_frozen_clear
	report["transport_both_clear_of_50_shirt_poses"]=transport_pair_clear
	report["transport_recovered_native_vs_bounded_lbs"]=transport_recovered_native
	report["transport_lost_native_vs_bounded_lbs"]=transport_lost_native
	report["transport_withheld_native_clear_of_10"]=transport_held_native
	report["transport_withheld_frozen_clear_of_10"]=transport_held_frozen
	report["transport_native_body_blocks_additional"]=transport_native_body_blocks
	report["limitations"].append("posed 8mm face-normal surface transport is a diagnostic baked mesh, not a new native runtime deformer; local offset parity is not global clearance")
	report["limitations"].append("frozen DQS same-surface transport is a separate consistent geometry diagnostic using the original unmodified offline body positions; no native DQS renderer claim")
	var total_transport:int=0
	for n:int in transport_counts.values():total_transport+=n
	if not ck(total_transport==250 and transport_counts.get("blocked_body",0)>=40 and transport_generated<=42 and transport_pair_clear<=mini(transport_native_clear,transport_frozen_clear),"transport denominator or paired counts invalid") or not errors.is_empty():quit(2);return
	if not ck(ordinary_clear==0 and native_clear==23 and mixed_clear==7 and recovered_native==23 and lost_native==0 and counts=={"blocked_body":43,"blocked_fit":168,"blocked_lod":7,"blocked_unmasked_geometry":32},"historical linked baseline did not replay; investigate before accepting transport comparison"):quit(2);return
	report["historical_baseline_replayed"]=true
	if not ck(transport_counts=={"blocked_body":43,"blocked_fit":168,"blocked_lod":24,"blocked_unmasked_geometry":15} and transport_generated==42 and transport_native_clear==24 and transport_frozen_clear==30 and transport_pair_clear==24 and transport_held_native==0 and transport_held_frozen==0 and transport_recovered_native==1 and transport_lost_native==0,"historic fixed transport did not reproduce"):quit(2);return
	var sum_smooth:int=0
	for n:int in smooth_counts.values():sum_smooth+=n
	if not ck(sum_smooth==250 and smooth_counts.get("blocked_body",0)>=40 and smooth_native_bypass==24 and smooth_frozen_bypass==30 and smooth_both_bypass==24 and smooth_native_attempts==15 and smooth_frozen_attempts==12 and smooth_native_clear>=24 and smooth_frozen_clear>=30 and smooth_both_clear>=24,"smooth denominator or byte-exact bypass invalid"):quit(2);return
	report["mode"]="native_headless_mannequin_continuous_normal_transport_NOT_FINAL"
	report["historical_fixed_transport_replayed"]=true
	report["smooth_case_status"]=smooth_counts
	report["smooth_native_clear_of_50"]=smooth_native_clear
	report["smooth_frozen_clear_of_50"]=smooth_frozen_clear
	report["smooth_both_clear_of_50"]=smooth_both_clear
	report["smooth_native_attempts"]=smooth_native_attempts
	report["smooth_frozen_attempts"]=smooth_frozen_attempts
	report["smooth_native_exact_bypass_count"]=smooth_native_bypass
	report["smooth_frozen_exact_bypass_count"]=smooth_frozen_bypass
	report["smooth_both_exact_bypass_count"]=smooth_both_bypass
	report["smooth_withheld_native_clear_of_10"]=smooth_held_native
	report["smooth_withheld_frozen_clear_of_10"]=smooth_held_frozen
	report["limitations"].append("smooth normal transport is standard geometry-only shortest-arc rotation of original rest offset; edge strain logged descriptively, not cloth realism or runtime validation; prior clear fixed transport meshes are retained by exact position digest")
	report["limitations"].append("no collision-driven parameter adjustments; failed globally audited smooth outputs not accepted; 24 previously paired clear cases bypassed exactly")
	if not ck(smooth_counts=={"blocked_body":43,"blocked_fit":168,"blocked_lod":24,"blocked_unmasked_geometry":15} and smooth_native_clear==24 and smooth_frozen_clear==42 and smooth_both_clear==24 and smooth_held_native==0 and smooth_held_frozen==5,"exact historical smooth comparison did not replay"):quit(2);return
	report["checks"]=checks
	var writer:=FileAccess.open(out,FileAccess.WRITE)
	if not ck(writer!=null,"cannot write fresh evidence JSON"):quit(2);return
	writer.store_string(JSON.stringify(report,"\t")+"\n")
	writer.flush()
	var write_ok:bool=writer.get_error()==OK
	writer.close()
	if not ck(write_ok,"failed writing evidence JSON"):quit(2);return
	# Compact list retains all 250 historical rows; do not duplicate large QA
	# receipts already written in report. Export is a diagnostic exchange.
	var matrix:Array=[]
	for r:Dictionary in rows:
		matrix.append({"body":r.body,"pose":r.pose,"outfit":r.outfit,"withheld":r.withheld,"mask_enabled":r.mask_enabled,"ordinary_baseline":r.ordinary_baseline,"status":r.status,"transport_status":r.transport_status,"smooth_status":r.smooth_status})
	var exported:Dictionary={"schema":"mathdot_exact_native_mannequin_pose_export_v1","engine_commit":expected_sha,"historical_report_sha256":FileAccess.get_sha256(out),"input_exact_body_audit_sha256":EXACT_SHA,"input_body_sha256":BODY_SHA,"selected_face_sha256":FACE_SHA,"anchor_ids_sha256":ANCHOR_ID_SHA,"offset_m":TRANSPORT_OFFSET,"body_gap_m":BODY_GAP,"float_format":"little_endian_f32_xyz_i32_indices","accepted_views":0,"finite_view_gate_passed":false,"bodies":exported_bodies,"matrix":matrix}
	var payload:PackedByteArray=JSON.stringify(exported).to_utf8_buffer()
	if not ck(payload.size()>0 and payload.size()<=16*1024*1024 and matrix.size()==250 and exported_bodies.size()==5,"pose export dimensions or 16MiB bound"):quit(2);return
	var exchange:=FileAccess.open(export_path,FileAccess.WRITE)
	if not ck(exchange!=null,"cannot write pose export"):quit(2);return
	exchange.store_buffer(payload)
	exchange.flush()
	var exchange_ok:bool=exchange.get_error()==OK
	exchange.close()
	if not ck(exchange_ok and FileAccess.get_sha256(export_path)==digest(payload),"pose export write/hash mismatch"):quit(2);return
	print("OUTFIT_EXACT_POSE_EXPORT_NOT_FINAL bytes=",payload.size()," sha256=",digest(payload)," matrix_rows=250")
	print("OUTFIT_MANNEQUIN_CONTINUOUS_NORMAL_TRANSPORT_NOT_FINAL smooth_native_clear=",smooth_native_clear," smooth_frozen_clear=",smooth_frozen_clear," smooth_both_clear=",smooth_both_clear," native_attempts=",smooth_native_attempts," frozen_attempts=",smooth_frozen_attempts," paired_exact_bypass=",smooth_both_bypass)
	print("OUTFIT_MANNEQUIN_FIXED_SURFACE_TRANSPORT_NOT_FINAL transport_generated=",transport_generated," native_clear=",transport_native_clear," frozen_clear=",transport_frozen_clear," both_clear=",transport_pair_clear," recovered=",transport_recovered_native," lost=",transport_lost_native)
	print("OUTFIT_MANNEQUIN_SHIRT_PREREQUISITE_NOT_FINAL rows=250 frozen_invalid_rows=40 ordinary_native_clear=",ordinary_clear," bounded_native_clear=",native_clear," mixed_clear=",mixed_clear," recovered=",recovered_native," lost=",lost_native," accepted_views=0")
	quit(0)
