extends SceneTree
const A=preload("res://addons/mathdot_masonry/masonry_architecture.gd")
var checks:=0
var failures:=0
func ck(ok:bool,message:String)->void:
	checks+=1
	if not ok:
		failures+=1
		if failures<=80:printerr("FAIL ",message)
func _initialize()->void:
	call_deferred("run")
func near(a:float,b:float,e:=.00002)->bool:
	return absf(a-b)<e
func key(p:Vector3)->String:
	var q:=Vector3i((p*100000.0).round())
	return "%d,%d,%d"%[q.x,q.y,q.z]
func edge_key(p:Vector3,q:Vector3)->String:
	var a:=key(p);var b:=key(q)
	return a+"|"+b if a<b else b+"|"+a
func triangles(mesh:ArrayMesh)->Array:
	var out:Array=[]
	for si in mesh.get_surface_count():
		var arr:=mesh.surface_get_arrays(si);var v:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
		for i in range(0,v.size(),3):out.append([v[i],v[i+1],v[i+2]])
	return out
func watertight(mesh:ArrayMesh)->bool:
	var counts:Dictionary={}
	for tri in triangles(mesh):
		for j in 3:
			var k:=edge_key(tri[j],tri[(j+1)%3])
			counts[k]=int(counts.get(k,0))+1
	for k in counts:
		if counts[k]!=2:
			if failures<3:print("EDGE ",k," count=",counts[k])
			return false
	return true
func ray_hits(mesh:ArrayMesh,x:float,y:float)->bool:
	for tri in triangles(mesh):
		if Geometry3D.ray_intersects_triangle(Vector3(x,y,20),Vector3.FORWARD,tri[0],tri[1],tri[2])!=null:return true
	return false
func verify(result:Dictionary,materials:Array,label:String,closed:=true)->void:
	ck(result.get("ok",false),label+" generated "+str(result.get("error","")))
	if not result.get("ok",false):return
	var total:=0
	for p:Dictionary in result.parts:
		var m:ArrayMesh=p.mesh;var tr:=0
		ck(m.get_surface_count()==p.patches.size(),label+" patch count")
		for si in m.get_surface_count():
			var arr:=m.surface_get_arrays(si);var v:PackedVector3Array=arr[Mesh.ARRAY_VERTEX];var n:PackedVector3Array=arr[Mesh.ARRAY_NORMAL];var u:PackedVector2Array=arr[Mesh.ARRAY_TEX_UV];var t:PackedFloat32Array=arr[Mesh.ARRAY_TANGENT]
			ck(v.size()%3==0 and v.size()==n.size() and v.size()==u.size() and t.size()==4*v.size(),label+" native array contract")
			ck(m.surface_get_material(si) in materials,label+" material identity")
			ck(m.surface_get_name(si)==p.patches[si].name,label+" surface names")
			tr+=v.size()/3
			for i in v.size():
				var q:=Vector3(t[i*4],t[i*4+1],t[i*4+2])
				ck(v[i].is_finite() and n[i].is_finite() and u[i].is_finite() and q.is_finite(),label+" finite geometry/UV")
				ck(near(n[i].length(),1.0,.0003) and near(q.length(),1.0,.0003) and absf(n[i].dot(q))<.0004 and near(absf(t[i*4+3]),1.0),label+" unit orthogonal tangent")
			for i in range(0,v.size(),3):
				ck((v[i+2]-v[i]).cross(v[i+1]-v[i]).dot(n[i])>0,label+" Godot clockwise")
			if not str(p.patches[si].tag).is_empty():
				var axis:Vector3=(v[2]-v[0]).cross(v[1]-v[0]).normalized()
				for q in v:
					ck(absf((q-v[0]).dot(axis))<.00003,label+" tagged planar chart")
		ck(tr==p.triangles,label+" part triangle count")
		if closed:ck(watertight(m),label+" welded positional edge closure")
		total+=tr
	ck(total==result.triangles and total<=A.MAX_TRIANGLES,label+" structural budget")
	print("ARCHITECTURE_PART ",label," triangles=",total," parts=",result.parts.size())
func equal_mesh(a:ArrayMesh,b:ArrayMesh)->bool:
	if a.get_surface_count()!=b.get_surface_count():return false
	for i in a.get_surface_count():
		if a.surface_get_arrays(i)!=b.surface_get_arrays(i) or a.surface_get_name(i)!=b.surface_get_name(i):return false
	return true
func run()->void:
	var stone:=StandardMaterial3D.new();stone.albedo_color=Color("787271")
	var mortar:=StandardMaterial3D.new();mortar.albedo_color=Color("3d3832")
	var roof_mat:=StandardMaterial3D.new();roof_mat.albedo_color=Color("9d633d")
	var door:=Rect2(-.8,0,1.6,2.3)
	var wall:=A.wall_panel(8,2.8,.45,door,stone)
	verify(wall,[stone],"door_wall")
	if wall.ok:
		var m:ArrayMesh=wall.parts[0].mesh
		ck(not ray_hits(m,0,1.1) and ray_hits(m,2,1.1) and ray_hits(m,0,2.6),"open doorway and solid lintel/jamb")
	var window:=A.wall_panel(4,2.8,.4,Rect2(-.7,.9,1.4,1.1),stone)
	verify(window,[stone],"window_wall")
	if window.ok:
		ck(not ray_hits(window.parts[0].mesh,0,1.4) and ray_hits(window.parts[0].mesh,0,.3),"through window and sill")
	var walls:=A.walls(8,7,2.8,.45,door,stone,stone,stone)
	verify(walls,[stone],"whole_wall_ring")
	if walls.ok:
		var bounds:=AABB();var started:=false
		for p:Dictionary in walls.parts:
			var a:AABB=p.transform*p.mesh.get_aabb()
			bounds=a if not started else bounds.merge(a);started=true
		ck(near(bounds.position.x,-4) and near(bounds.end.x,4) and near(bounds.position.z,-3.5) and near(bounds.end.z,3.5),"ring exact exterior extents")
	var roof:=A.roof(8,7,5.15,32,.20,.35,.40,roof_mat,stone,mortar,42)
	verify(roof,[roof_mat,stone,mortar],"pitched_roof")
	if roof.ok:
		var meta:Dictionary=roof.meta;var rb:AABB=roof.parts[0].mesh.get_aabb()
		var slope:=tan(deg_to_rad(meta.pitch))
		ck(near(meta.eave_under+.35*slope,5.15),"roof underside meets wall at wall plane")
		ck(near(meta.ridge_under,5.15+3.5*slope) and near(rb.position.y,meta.eave_under) and near(rb.end.y,meta.ridge_top),"roof pitch and exact bounds")
		ck(near(roof.parts[1].mesh.get_aabb().end.y,meta.ridge_under) and near(roof.parts[2].mesh.get_aabb().end.y,meta.ridge_under),"gable ridge contact")
		ck(roof.parts[3].mesh.get_aabb().end.y>meta.ridge_top+.05,"ridge cap extends above roof")
		var again:=A.roof(8,7,5.15,32,.20,.35,.40,roof_mat,stone,mortar,42)
		for i in roof.parts.size():ck(equal_mesh(roof.parts[i].mesh,again.parts[i].mesh),"deterministic roof")
	var stair:=A.staircase(2.4,6.1,1.7,8,.8,stone)
	verify(stair,[stone],"stair")
	if stair.ok:
		var m:ArrayMesh=stair.parts[0].mesh;var bb:=m.get_aabb();var ts:=0;var rs:=0
		ck(near(bb.position.y,0) and near(bb.end.y,1.7) and near(bb.position.z,-6.9) and near(bb.end.z,0),"solid support and physical landing")
		for p:Dictionary in stair.parts[0].patches:
			if p.tag=="tread":
				ts+=1;var arr:=m.surface_get_arrays(p.surface);var vv:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
				ck(near(vv[0].y,ts*1.7/8),"exact stair rise")
				if ts==8:
					var lo:=0.0
					for q in vv:lo=minf(lo,q.z)
					ck(near(lo,-6.9),"last tread includes landing")
			elif p.tag=="riser":rs+=1
		ck(ts==8 and rs==8,"all tread/riser planar charts")
	var arch:=A.arch(1.25,2.05,.68,.72,13,.02,stone,mortar,17)
	verify(arch,[stone,mortar],"arch")
	if arch.ok:
		var backing:ArrayMesh=arch.parts[0].mesh;var stones:ArrayMesh=arch.parts[1].mesh
		ck(not ray_hits(backing,0,1) and not ray_hits(backing,0,3.1) and ray_hits(backing,1.6,1.0) and ray_hits(backing,0,3.55),"arch hole/pier/solid crown")
		ck(not ray_hits(stones,0,1.0) and not ray_hits(stones,0,3.1),"wedge overlays preserve aperture")
		ck(near(backing.get_aabb().position.y,0) and backing.get_aabb().end.y>3.9,"piers connect to continuous annulus")
		var again:=A.arch(1.25,2.05,.68,.72,13,.02,stone,mortar,17)
		ck(equal_mesh(stones,again.parts[1].mesh),"deterministic wedge bevels")
	var frame:=A.door_frame(door,.225,.24,.34,.075,.018,stone,19)
	verify(frame,[stone],"bevel_door_frame")
	if frame.ok:ck(not ray_hits(frame.parts[0].mesh,0,1.1),"surround never occludes door")
	var quoins:=A.corner_quoins(8,7,2.8,.33,.075,.018,stone,22)
	verify(quoins,[stone],"corner_quoins")
	ck(not A.wall_panel(8,2.8,.45,Rect2(-4,0,8,2.6),stone).ok,"refuse unsupported aperture")
	ck(not A.roof(8,7,5.15,90,.2,.35,.4,roof_mat,stone,mortar).ok,"refuse degenerate pitch")
	ck(not A.staircase(2.4,6,1.7,0,.8,stone).ok,"refuse zero steps")
	ck(not A.arch(1.25,2.05,.68,.72,13,.19,stone,mortar).ok,"refuse excessive mortar gap")
	# Vary real architectural dimensions and camera-independent tessellation.
	for k in range(6):
		var pitch:=14.0+float(k)*8.0
		var w:=4.5+float(k)*.6;var d:=4.0+float(k)*.45
		var r:=A.roof(w,d,4.0,pitch,.16+.015*k,.2+.04*k,.3,roof_mat,stone,mortar,81+k)
		verify(r,[roof_mat,stone,mortar],"varied_roof_%d"%k)
		var a:=A.arch(.8+.14*k,1.3+.1*k,.32+.04*k,.42,7+2*k,.014,stone,mortar,40+k)
		verify(a,[stone,mortar],"varied_arch_%d"%k)
		var st:=A.staircase(1.2+.1*k,2.0+.4*k,.6+.2*k,3+2*k,.4+.1*k,stone)
		verify(st,[stone],"varied_stair_%d"%k)
	ck(not A.door_frame(Rect2(-.1,0,.2,.01),.2,.18,.3,.06,.018,stone).ok,"tiny door course refused")
	ck(not A.wall_panel(4,2.8,.4,Rect2(-.7,.0001,1.4,1.1),stone).ok,"tiny aperture sill refused")
	# Small actual MasonryBaker integration, no source mutation and all-or-nothing cap.
	var patch:=A.wall_panel(2,1.5,.2,Rect2(-.35,0,.7,1.0),stone)
	var parent:=Node3D.new();root.add_child(parent)
	var group:=A.add_to(parent,patch,"ArchitectureBake")
	ck(group!=null,"native mesh instantiation")
	if group!=null:
		var source:MeshInstance3D=group.get_child(0)
		var original:=source.mesh
		var settings:={"wall":{"style":0,"width":.34,"height":.25,"depth":.055,"gap":.02,"missing":.03,"wear":.2,"seed":74,"grain":0.0,"res":64}}
		var refused:=A.bake_relief(group,settings,2,16*1048576)
		ck(not refused.ok and source.get_child_count()==0,"refusal atomic")
		var baked:=A.bake_relief(group,settings,20000,32*1048576)
		ck(baked.ok,"actual Baker on segmented wall "+str(baked.get("error","")))
		if baked.ok:
			ck(baked.patches==1 and source.get_child_count()==1 and source.mesh==original,"ordinary original mesh not altered")
			ck(source.get_child(0).mesh.surface_get_material(0)==stone,"detail material identity")
			ck(not A.bake_relief(group,settings,20000,32*1048576).ok and source.get_child_count()==1,"duplicate bake safely refused")
			var detail:ArrayMesh=source.get_child(0).mesh
			for tr in triangles(detail):
				for p:Vector3 in tr:
					# Reveals/front opening remain uncluttered by detail, except exact boundary.
					ck(not (absf(p.x)<.34998 and p.y<.99998 and p.y>0),"detail clipped to door cutout")
		group.queue_free()
	print("MASONRY_ARCHITECTURE checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
