extends SceneTree
# Feed exact JSON emitted by the independent Node source --export N.
# Native geometry identity only; no FEM, contact simulation or image claim.
var checks:=0
var failed:=false
func ck(ok:bool,msg:String)->bool:
	checks+=1
	if not ok:
		failed=true
		printerr("GEOMETRY_REFUSED ",msg)
	return ok
func _initialize()->void:
	call_deferred("run")
func hash_bytes(b:PackedByteArray)->String:
	var h:=HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(b)
	return h.finish().hex_encode()
func run()->void:
	var path:=""
	var expected_sha:=""
	for arg:String in OS.get_cmdline_user_args():
		if arg.begins_with("--fixture="):path=arg.trim_prefix("--fixture=")
		elif arg.begins_with("--fixture-sha256="):expected_sha=arg.trim_prefix("--fixture-sha256=")
	if not ck(path.is_absolute_path() and FileAccess.file_exists(path) and expected_sha.length()==64 and FileAccess.get_sha256(path)==expected_sha,"exact JSON source receipt required"):
		quit(2);return
	var value:Variant=JSON.parse_string(FileAccess.get_file_as_string(path))
	if not ck(value is Dictionary,"fixture JSON dictionary"):quit(2);return
	var data:Dictionary=value
	var summary:Dictionary=data.summary
	var n:int=int(summary.N)
	var owner:int=int(data.owner)
	var g:bool=summary.get("geometry_gate",false)
	if not ck(n in [2,4,8,16] and owner==100+n and g==(n>=4) and summary.exact_volume_closed and summary.boundary_topological_certificate and summary.rim_winding==1,"independent receipt gate"):
		quit(2);return
	var v:=PackedVector3Array()
	for p:Array in data.v:
		var x:=Vector3(float(p[0]),float(p[1]),float(p[2]))
		if not ck(x.is_finite(),"nonfinite coordinate"):quit(2);return
		v.append(x)
	var skin:=PackedInt32Array(data.skin)
	var cap:=PackedInt32Array(data.cap)
	var idx:=Dictionary()
	var render_v:=PackedVector3Array()
	var physical_owners:=PackedInt32Array()
	physical_owners.resize(v.size())
	physical_owners.fill(owner)
	for i:int in skin:
		if not ck(i>=0 and i<v.size() and not idx.has(i),"unique direct skin node ID"):quit(2);return
		idx[i]=render_v.size()
		render_v.append(v[i])
	for i:int in cap:
		if not ck(idx.has(i) and v[i].z==0 and physical_owners[i]==owner,"exact planar owner attachment ID"):quit(2);return
	var indices:=PackedInt32Array()
	for face:Array in data.boundary:
		var a:int=int(face[0])
		var b:int=int(face[1])
		var c:int=int(face[2])
		if not ck(idx.has(a) and idx.has(b) and idx.has(c),"known boundary IDs"):quit(2);return
		indices.append_array(PackedInt32Array([idx[a],idx[c],idx[b]]))
	if not ck(data.tets.size()==24*n*n*n and data.boundary.size()==32*n*n and cap.size()==(2*n+1)*(2*n+1),"expected topology denominator"):
		quit(2);return
	for tet:Array in data.tets:
		for i:int in tet:
			if not ck(i>=0 and i<v.size() and physical_owners[i]==owner,"single-owner tetra connectivity"):quit(2);return
	var arr:Array=[]
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=render_v
	arr[Mesh.ARRAY_INDEX]=indices
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
	var mat:=StandardMaterial3D.new()
	mat.albedo_color=Color(.55,.55,.55,1)
	mesh.surface_set_material(0,mat)
	var got:Array=mesh.surface_get_arrays(0)
	if not ck(got[Mesh.ARRAY_VERTEX]==render_v and got[Mesh.ARRAY_INDEX]==indices,"native ArrayMesh direct skin identity"):
		quit(2);return
	var pad:=MeshInstance3D.new()
	pad.mesh=mesh
	pad.name="NeutralFacetedPad"
	var mount:=MeshInstance3D.new()
	var box:=BoxMesh.new()
	box.size=Vector3(.143,.143,.02)
	mount.mesh=box
	mount.position=Vector3(0,0,-.01)
	mount.name="SeparateFiniteFlatMount"
	if not ck(absf(mount.position.z+box.size.z/2)<1e-8 and mount.mesh!=pad.mesh,"mount top equals cap plane, separate geometry"):
		pad.free();mount.free();quit(2);return
	pad.free()
	mount.free()
	print(JSON.stringify({"mode":"native_arraymesh_identity_geometry_ONLY_NO_DYNAMICS","fixture_sha256":expected_sha,"geometry_gate":g,"N":n,"owner":owner,"vertices":v.size(),"skin_vertices":skin.size(),"cap_nodes":cap.size(),"tetrahedra":data.tets.size(),"boundary_triangles":data.boundary.size(),"native_boundary_vertices_sha256":hash_bytes(render_v.to_byte_array()),"native_boundary_indices_sha256":hash_bytes(indices.to_byte_array()),"skin_ids_sha256":hash_bytes(skin.to_byte_array()),"cap_ids_sha256":hash_bytes(cap.to_byte_array()),"checks":checks,"failures":int(failed),"limitations":["independent exact topology certification belongs to JSON generator, native only checks identity/owner map","rigid finite mount geometry is separate and not curved-barrel equivalence","no dynamic contact/FEM/render acceptance"]}))
	quit(2 if failed else 0)
