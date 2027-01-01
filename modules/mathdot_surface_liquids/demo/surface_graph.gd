extends RefCounted
# Offline builder. Geometry is sampled into conforming triangular cells:
# one subdivision factor across the source prevents T junctions on formerly shared edges.
const MAX_CELLS:=8192
var points:=PackedVector3Array()
var tri_vertices:=PackedInt32Array()
var centers:=PackedVector3Array()
var normals:=PackedVector3Array()
var areas:=PackedFloat32Array()
var boundary:=PackedFloat32Array()
var endpoints:=PackedInt32Array()
var widths:=PackedFloat32Array()
var lengths:=PackedFloat32Array()
var kinds:=PackedInt32Array()
var tags:=PackedInt32Array()
var vertex_map:Dictionary={}
var edge_map:Dictionary={}
var pair_map:Dictionary={}
var spatial:Dictionary={}
var open_edges:Array=[]
var warnings:Array[String]=[]
var error:=""
func _id(p:Vector3)->int:
	var key:=Vector3i(roundi(p.x*10000),roundi(p.y*10000),roundi(p.z*10000))
	if vertex_map.has(key):return vertex_map[key]
	var id:=points.size();points.append(p);vertex_map[key]=id
	return id
func _edge(a:int,b:int,cell:int):
	var key:=Vector2i(mini(a,b),maxi(a,b))
	if not edge_map.has(key):edge_map[key]=[]
	edge_map[key].append(cell)
func _triangle(a:Vector3,b:Vector3,c:Vector3,n:Vector3,tag:int)->bool:
	var cross:Vector3=(b-a).cross(c-a)
	if cross.length_squared()<1e-12:return true # degenerate authored face discarded, counted below
	if centers.size()>=MAX_CELLS:return false
	var ids:=PackedInt32Array([_id(a),_id(b),_id(c)])
	if ids[0]==ids[1] or ids[1]==ids[2] or ids[2]==ids[0]:return true
	var cell:=centers.size()
	var center:Vector3=(a+b+c)/3.
	tri_vertices.append_array(ids);centers.append(center);areas.append(cross.length()*.5);boundary.append(0)
	normals.append(n.normalized() if n.length_squared()>.1 else cross.normalized());tags.append(tag)
	for j in 3:_edge(ids[j],ids[(j+1)%3],cell)
	var key:=Vector3i(floori(center.x/.25),floori(center.y/.25),floori(center.z/.25))
	if not spatial.has(key):spatial[key]=[]
	spatial[key].append(cell)
	return true
func _link(a:int,b:int,width:float,kind:int)->bool:
	if a==b:return false
	var key:=Vector2i(mini(a,b),maxi(a,b))
	if pair_map.has(key):return false
	var distance:float=centers[a].distance_to(centers[b])
	if distance<.0001:return false
	pair_map[key]=true
	endpoints.append_array([a,b]);widths.append(width);lengths.append(distance);kinds.append(kind)
	return true
func _bary(a:Vector3,b:Vector3,c:Vector3,i:int,j:int,n:int)->Vector3:
	return a+(b-a)*(float(i)/n)+(c-a)*(float(j)/n)
func from_triangles(triangles:Array,subdivision:int=1,auto_drips:=true)->bool:
	if not centers.is_empty():error="new builder instance per bake";return false
	if subdivision<1 or subdivision>16 or triangles.is_empty() or triangles.size()*subdivision*subdivision>MAX_CELLS:
		error="bounded cell count; select fewer surfaces or coarser subdivision";return false
	for t in triangles:
		var a:Vector3=t[0];var b:Vector3=t[1];var c:Vector3=t[2];var n:Vector3=t[3];var tag:int=t[4]
		if not a.is_finite() or not b.is_finite() or not c.is_finite() or not n.is_finite() or maxf(a.length(),maxf(b.length(),c.length()))>1000:
			error="invalid local geometry";return false
		for i in subdivision:
			for j in range(subdivision-i):
				var p0:=_bary(a,b,c,i,j,subdivision)
				var p1:=_bary(a,b,c,i+1,j,subdivision)
				var p2:=_bary(a,b,c,i,j+1,subdivision)
				if not _triangle(p0,p1,p2,n,tag):error="cell limit";return false
				if i+j+1<subdivision:
					var p3:=_bary(a,b,c,i+1,j+1,subdivision)
					if not _triangle(p1,p3,p2,n,tag):error="cell limit";return false
	if centers.is_empty():error="no valid triangles";return false
	if centers.size()<triangles.size()*subdivision*subdivision:warnings.append("Degenerate geometric triangles skipped.")
	for key in edge_map:
		var linked:Array=edge_map[key]
		var width:=points[key.x].distance_to(points[key.y])
		if linked.size()>2:error="nonmanifold welded edge; remove overlapping or double-sided triangles";return false
		if linked.size()==2:
			var a:int=linked[0];var b:int=linked[1]
			_link(a,b,width,1 if tags[a]!=0 or tags[b]!=0 else 0)
		else:
			boundary[linked[0]]+=width
			open_edges.append([linked[0],key,width])
	if auto_drips:
		var made:=0
		for item in open_edges:
			var source:int=item[0];var key:Vector2i=item[1];var width:float=item[2]
			var edge_center:Vector3=(points[key.x]+points[key.y])*.5
			var outward:=edge_center-centers[source];outward.y=0
			var p:=edge_center+outward.normalized()*.006
			var target:=_landing(p,source,2.5)
			if target>=0 and _link(source,target,width,2):
				made+=1
				if made>256:error="more than 256 drip links; select smaller patch";return false
	if endpoints.size()/2>32768:error="link budget exceeded";return false
	return true
func _landing(p:Vector3,source:int,max_drop:float)->int:
	var best:=-1;var height:float=p.y-max_drop
	# Offline actual triangle projection; never create a link through an intervening upward face.
	for i in centers.size():
		if i==source or normals[i].y<.25:continue
		var aa:=points[tri_vertices[i*3]];var bb:=points[tri_vertices[i*3+1]];var cc:=points[tri_vertices[i*3+2]]
		var a:=Vector2(aa.x,aa.z);var b:=Vector2(bb.x,bb.z);var c:=Vector2(cc.x,cc.z);var q:=Vector2(p.x,p.z)
		var v:=b-a;var w:=c-a;var det:=v.cross(w)
		if absf(det)<1e-10:continue
		var u:float=(q-a).cross(w)/det;var t:float=v.cross(q-a)/det
		if u<-.0001 or t<-.0001 or u+t>1.0001:continue
		var y:float=aa.y+u*(bb.y-aa.y)+t*(cc.y-aa.y)
		if y>height and y<p.y-.025 and centers[source].y-centers[i].y>.03:
			height=y;best=i
	return best
func from_scene(layout:Node3D,objects:Array,subdivision:int=1,auto_drips:=true)->bool:
	var triangles:Array=[]
	for obj in objects:
		if not is_instance_valid(obj) or not obj is MeshInstance3D or obj.mesh==null or not obj.mesh is ArrayMesh:error="select ArrayMesh instances";return false
		if obj.mesh.get_blend_shape_count()>0 or obj.skin!=null:error="static geometry only; use baked posed mesh";return false
		var tr:Transform3D=layout.global_transform.affine_inverse()*obj.global_transform
		if absf(tr.basis.determinant())<1e-8:error="singular scale";return false
		var normal_tr:Basis=tr.basis.inverse().transposed()
		for surface in obj.mesh.get_surface_count():
			if obj.mesh.surface_get_primitive_type(surface)!=Mesh.PRIMITIVE_TRIANGLES:error="nontriangle mesh";return false
			var arr:Array=obj.mesh.surface_get_arrays(surface)
			var vertices:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
			var indices:PackedInt32Array=arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			var count:int=indices.size() if not indices.is_empty() else vertices.size()
			if count%3!=0:error="invalid triangles";return false
			var material=obj.mesh.surface_get_material(surface)
			var is_joint:bool=bool(obj.get_meta("liquid_joint",false)) or (material!=null and bool(material.get_meta("liquid_joint",false)))
			for t in range(0,count,3):
				var ids:PackedInt32Array=PackedInt32Array([indices[t],indices[t+1],indices[t+2]]) if not indices.is_empty() else PackedInt32Array([t,t+1,t+2])
				var a:Vector3=tr*vertices[ids[0]];var b:Vector3=tr*vertices[ids[1]];var c:Vector3=tr*vertices[ids[2]]
				var n:Vector3=normal_tr*(arr[Mesh.ARRAY_NORMAL][ids[0]]+arr[Mesh.ARRAY_NORMAL][ids[1]]+arr[Mesh.ARRAY_NORMAL][ids[2]]) if arr[Mesh.ARRAY_NORMAL]!=null else -(b-a).cross(c-a)
				triangles.append([a,b,c,n,1 if is_joint else 0])
	return from_triangles(triangles,subdivision,auto_drips)
func nearest_cell(p:Vector3,max_distance:=.45)->int:
	if max_distance<=0 or max_distance>.75:return -1
	var q:=Vector3i(floori(p.x/.25),floori(p.y/.25),floori(p.z/.25))
	var step:=ceili(max_distance/.25)
	var best:=-1;var d:=max_distance*max_distance
	for x in range(-step,step+1):
		for y in range(-step,step+1):
			for z in range(-step,step+1):
				var key:=q+Vector3i(x,y,z)
				for id in spatial.get(key,[]):
					var dist:=p.distance_squared_to(centers[id])
					if dist<d:d=dist;best=id
	return best
func configure(node:Node)->bool:
	if not error.is_empty():return false
	return node.configure(centers,areas,boundary,tri_vertices,points.size(),endpoints,widths,lengths,kinds)
func overlay()->ArrayMesh:
	var vertices:=PackedVector3Array();var ns:=PackedVector3Array();var uv:=PackedVector2Array()
	var rows:=ceili(points.size()/256.0)
	for i in centers.size():
		for j in 3:
			var v:=tri_vertices[i*3+j]
			vertices.append(points[v]+normals[i]*.002)
			ns.append(normals[i]);uv.append(Vector2((v%256+.5)/256.,(floori(v/256.0)+.5)/rows)) # floor integer division
	var arr:Array=[];arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=vertices;arr[Mesh.ARRAY_NORMAL]=ns;arr[Mesh.ARRAY_TEX_UV]=uv
	var mesh:=ArrayMesh.new();mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
	return mesh
func bake_resource()->Resource:
	if not error.is_empty() or centers.is_empty():return null
	var out=preload("res://baked_surface_graph.gd").new()
	out.centers=centers;out.areas=areas;out.boundaries=boundary;out.cell_vertices=tri_vertices;out.vertex_count=points.size()
	out.endpoints=endpoints;out.widths=widths;out.lengths=lengths;out.kinds=kinds;out.mesh=overlay()
	return out
