extends SceneTree
# Geometry-only curved body prerequisite. No dynamic FEM, collision or rendering claim.
# Boundary is exact relative to its faceted construction, not an analytic sphere.
const R := 0.065
const CASES := [[16,4],[32,8],[64,16],[128,32]]
const EXPECTED_REL_ERROR := [0.06259416271923068,0.015958895225680947,0.004009377910088263,0.0010035769073515333]
const MOUNT_THICKNESS := 0.02
var checks := 0
var failures := 0
func _initialize() -> void:
	call_deferred("run")
func ck(ok: bool, description: String) -> bool:
	checks += 1
	if not ok:
		failures += 1
		printerr("GEOMETRY_REFUSED ",description)
	return ok
# Signed determinant in double arithmetic on the actual packed mesh coordinates.
func det(a: Vector3,b: Vector3,c: Vector3,d: Vector3) -> float:
	var ux:float=float(b.x)-float(a.x)
	var uy:float=float(b.y)-float(a.y)
	var uz:float=float(b.z)-float(a.z)
	var vx:float=float(c.x)-float(a.x)
	var vy:float=float(c.y)-float(a.y)
	var vz:float=float(c.z)-float(a.z)
	var wx:float=float(d.x)-float(a.x)
	var wy:float=float(d.y)-float(a.y)
	var wz:float=float(d.z)-float(a.z)
	return ux*(vy*wz-vz*wy)-uy*(vx*wz-vz*wx)+uz*(vx*wy-vy*wx)
func face_key(f: Array) -> String:
	var a := f.duplicate()
	a.sort()
	return "%d/%d/%d" % a
func face_sign(f: Array) -> int:
	var parity := 0
	for i in range(3):
		for j in range(i+1,3):
			if int(f[i]) > int(f[j]): parity += 1
	return 1 if parity%2==0 else -1
func add_incidence(table: Dictionary,f: Array) -> void:
	var k := face_key(f)
	var info: Vector2i = table.get(k,Vector2i.ZERO)
	info.x += 1
	info.y += face_sign(f)
	table[k]=info
func ring_vertex(i: int,j: int,n: int) -> int:
	return 1+(i-1)*n+(j%n)
func analytic_frusta(n: int,m: int) -> float:
	var result := 0.0
	var C := float(n)*0.5*sin(TAU/float(n))
	for i in range(m):
		var a := PI*0.5*float(i)/float(m)
		var b := PI*0.5*float(i+1)/float(m)
		var r0 := R*sin(a)
		var r1 := R*sin(b)
		var h := R*(cos(a)-cos(b))
		result += h*C*(r0*r0+r0*r1+r1*r1)/3.0
	return result
func build(n:int,m:int,owner:int) -> Dictionary:
	var v := PackedVector3Array([Vector3(0,0,R)])
	for i in range(1,m+1):
		var a := PI*0.5*float(i)/float(m)
		for j in range(n):
			var az := TAU*float(j)/float(n)
			var z := 0.0 if i==m else R*cos(a)
			v.append(Vector3(R*sin(a)*cos(az),R*sin(a)*sin(az),z))
	var cap := v.size()
	v.append(Vector3.ZERO)
	var apex := v.size()
	v.append(Vector3(0,0,R/3.0))
	var raw: Array=[]
	for j in range(n):
		raw.append([0,ring_vertex(1,j,n),ring_vertex(1,j+1,n)])
	for i in range(1,m):
		for j in range(n):
			var a := ring_vertex(i,j,n)
			var b := ring_vertex(i,j+1,n)
			var c := ring_vertex(i+1,j,n)
			var d := ring_vertex(i+1,j+1,n)
			raw.append([a,b,d])
			raw.append([a,d,c])
	for j in range(n):
		raw.append([cap,ring_vertex(m,j,n),ring_vertex(m,j+1,n)])
	var indices := PackedInt32Array()
	var tets: Array=[]
	var skin := PackedInt32Array()
	var owners := PackedInt32Array()
	for i in range(apex):
		skin.append(i)
		owners.append(owner)
	owners.append(owner)
	var incidence:Dictionary={}
	var outer:Dictionary={}
	var signed_volume:=0.0
	var min_determinant:=INF
	var min_scaled:=INF
	for f:Array in raw:
		var a:int=f[0]
		var b:int=f[1]
		var c:int=f[2]
		var D:=det(v[apex],v[a],v[b],v[c])
		if D<0:
			var swap:=b
			b=c
			c=swap
			D=-D
		if not ck(is_finite(D) and D>0.0,"positive initial tetrahedral orientation"):
			return {}
		signed_volume+=D/6.0
		min_determinant=minf(min_determinant,D)
		var scale:float=v[apex].distance_to(v[a])*v[apex].distance_to(v[b])*v[apex].distance_to(v[c])
		min_scaled=minf(min_scaled,D/scale)
		tets.append([apex,a,b,c])
		var outward: Array=[a,b,c]
		add_incidence(outer,outward)
		add_incidence(incidence,outward)
		add_incidence(incidence,[apex,c,b])
		add_incidence(incidence,[apex,a,c])
		add_incidence(incidence,[apex,b,a])
		# Godot front faces use clockwise winding.
		indices.append_array(PackedInt32Array([a,c,b]))
	var count_outer:=0
	for key:String in incidence:
		var entry:Vector2i=incidence[key]
		if entry.x==1:
			count_outer+=1
			if not ck(outer.has(key) and outer[key]==entry,"boundary incidence/orientation matches emitted face"):
				return {}
		elif not ck(entry.x==2 and entry.y==0 and not outer.has(key),"interior tetrahedral face opposite pairing"):
			return {}
	if not ck(count_outer==raw.size() and raw.size()==2*n*m and tets.size()==raw.size(),"closed original surface, correct face/tet count"):
		return {}
	# Complete cap vertex IDs; attachment ownership is direct, not voxel interpolation.
	var attachment:=PackedInt32Array([cap])
	for j in range(n): attachment.append(ring_vertex(m,j,n))
	for id:int in attachment:
		if not ck(v[id].z==0.0 and owners[id]==owner,"exact planar cap and single owner"):
			return {}
	# Radius and plane checks on unrounded conceptual surface, with binary32 tolerance.
	for id in range(cap):
		if not ck(absf(v[id].length()-R)<=1e-8 and v[id].z>=0.0,"hemisphere boundary radius"):
			return {}
	var render_v:=PackedVector3Array()
	for id:int in skin:render_v.append(v[id])
	var arrays:Array=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=render_v
	arrays[Mesh.ARRAY_INDEX]=indices
	var pad:=ArrayMesh.new()
	pad.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var material:=StandardMaterial3D.new()
	material.albedo_color=Color(0.55,0.55,0.55,1)
	pad.surface_set_material(0,material)
	var got:Array=pad.surface_get_arrays(0)
	if not ck(got[Mesh.ARRAY_VERTEX]==render_v and got[Mesh.ARRAY_INDEX]==indices,"native ArrayMesh boundary/skin identity"):
		return {}
	var full_volume:=2.0*PI*R*R*R/3.0
	var frusta:=analytic_frusta(n,m)
	var rel_error:=absf(signed_volume-full_volume)/full_volume
	if not ck(absf(signed_volume-frusta)/frusta<2e-6,"tet volume agrees with analytic polygon-frusta volume"):
		return {}
	# Finite flat mount is an independently owned rigid object, not a curved
	# barrel substitute. Its top is exactly in the cap z=0 plane by construction.
	var mount_mesh:=BoxMesh.new()
	mount_mesh.size=Vector3(2.2*R,2.2*R,MOUNT_THICKNESS)
	var mount:=MeshInstance3D.new()
	mount.mesh=mount_mesh
	mount.position=Vector3(0,0,-MOUNT_THICKNESS/2.0)
	mount.name="SeparateRigidFlatMount"
	var pad_node:=MeshInstance3D.new()
	pad_node.mesh=pad
	pad_node.name="NeutralHemisphere"
	var scene:=Node3D.new()
	scene.add_child(pad_node)
	scene.add_child(mount)
	if not ck(absf(mount.position.z+mount_mesh.size.z/2.0)<1e-8 and mount_mesh.size.x>2.0*R and not skin.has(apex),"mount top lies on full cap; interior apex not skinned"):
		scene.free()
		return {}
	scene.free()
	return {"owner":owner,"vertices":v.size(),"skin_vertices":skin.size(),"attachment_nodes":attachment.size(),"tets":tets.size(),"boundary_triangles":raw.size(),"volume_m3":signed_volume,"frustum_volume_m3":frusta,"analytic_hemisphere_volume_m3":full_volume,"relative_analytic_error":rel_error,"min_determinant_m3":min_determinant,"min_apex_scaled_determinant":min_scaled,"volume_geometry_gate":rel_error<=.03,"boundary_positions_sha256":hash_bytes(render_v.to_byte_array()),"boundary_indices_sha256":hash_bytes(indices.to_byte_array()),"skin_ids_sha256":hash_bytes(skin.to_byte_array()),"attachment_ids_sha256":hash_bytes(attachment.to_byte_array())}
func hash_bytes(b:PackedByteArray)->String:
	var h:=HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(b)
	return h.finish().hex_encode()
func run()->void:
	var report:Array=[]
	for i in range(CASES.size()):
		var n:int=CASES[i][0]
		var m:int=CASES[i][1]
		var a:=build(n,m,100+i)
		if a.is_empty():quit(2);return
		var b:=build(n,m,200+i)
		if b.is_empty():quit(2);return
		if not ck(a.owner!=b.owner and a.boundary_positions_sha256==b.boundary_positions_sha256 and a.boundary_indices_sha256==b.boundary_indices_sha256 and a.skin_ids_sha256==b.skin_ids_sha256,"repeat geometry stable, distinct owner namespaces"):
			quit(2);return
		if not ck(absf(a.relative_analytic_error-float(EXPECTED_REL_ERROR[i]))<2e-6 and a.volume_geometry_gate==(i>0),"expected geometric resolution refusal/acceptance"):
			quit(2);return
		report.append(a)
	print(JSON.stringify({"mode":"native_faceted_hemisphere_geometry_ONLY_NO_DYNAMICS","cases":report,"checks":checks,"failures":failures,"limitations":["convex faceted ring frusta cone fan; skinny tets near apex, not a quality-converged FEM mesh","flat finite mount only, no curved barrel or contact test","no dynamic solver, no actual physics or visual acceptance","owner namespaces demonstrated in independent local geometry, no multi-pad simulation"]},"\t"))
	quit(0 if failures==0 else 2)
