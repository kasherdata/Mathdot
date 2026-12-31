extends SceneTree
const D:=16.0
const S:=65535.0
func array_from(points:Array,encoded:bool)->PackedVector3Array:
	var out:=PackedVector3Array()
	for p in points:
		var scale:=S if encoded else S*D
		out.append(Vector3(float(p[0])/scale,float(p[1])/scale,0.0))
	out.append(Vector3.ZERO)
	out.append(Vector3(1,0,0))
	out.append(Vector3(0,1,0))
	return out
func decode(p:PackedVector3Array,triangles:Array,compressed:bool)->PackedVector3Array:
	var a:=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=p
	var idx:=PackedInt32Array()
	for t in triangles:
		for i in t:
			idx.append(int(i))
	for i in range(3):
		idx.append(p.size()-3+i)
	a[Mesh.ARRAY_INDEX]=idx
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{},Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if compressed else 0)
	if mesh.get_surface_count()!=1:return PackedVector3Array()
	if ((mesh.surface_get_format(0)&Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)!=0)!=compressed:return PackedVector3Array()
	return mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
func area(a:Vector3,b:Vector3,c:Vector3)->float:
	return (float(b.x)-float(a.x))*(float(c.y)-float(a.y))-(float(b.y)-float(a.y))*(float(c.x)-float(a.x))
func orientation_ok(p:PackedVector3Array,q:PackedVector3Array,ts:Array)->bool:
	for t in ts:
		var i:int=t[0];var j:int=t[1];var k:int=t[2]
		var a:=area(p[i],p[j],p[k])
		var b:=area(q[i],q[j],q[k])
		if a==0.0 or b==0.0 or ((a>0)!=(b>0)) or absf(b)*4.0<absf(a) or absf(b)>absf(a)*4.0:
			return false
		for e in range(3):
			var x:int=t[e];var y:int=t[(e+1)%3]
			var pa:=err(p[x],p[y]);var pb:=err(q[x],q[y])
			if pb*4.0<pa or pb>pa*4.0:
				return false
	return true
func err(a:Vector3,b:Vector3)->float:
	var x:float=float(a.x)-float(b.x)
	var y:float=float(a.y)-float(b.y)
	var z:float=float(a.z)-float(b.z)
	return x*x+y*y+z*z
func exact_codes(decoded:PackedVector3Array,expected:Array)->bool:
	for i in range(expected.size()):
		if roundi(float(decoded[i].x)*S)!=int(expected[i][0]) or roundi(float(decoded[i].y)*S)!=int(expected[i][1]):
			return false
	return true
func _initialize()->void:
	var r:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://strict_cases.json"))
	var rows:=[]
	var failures:=0
	for row in r.rows:
		var src:=array_from(row.source,false)
		var baseline:=decode(src,row.triangles,true)
		var raw:=decode(src,row.triangles,false)
		var nearest:=decode(array_from(row.nearest,true),row.triangles,true)
		if baseline.size()!=src.size() or nearest.size()!=src.size() or raw!=src:
			failures+=1
			continue
		var floor_ok:=orientation_ok(src,baseline,row.triangles)
		var nearest_ok:=orientation_ok(src,nearest,row.triangles)
		var floor_codes_match:=exact_codes(baseline,row.floor)
		var nearest_codes_match:=exact_codes(nearest,row.nearest)
		var chosen_ok:=false
		var chosen_codes:=false
		var chosen_vertex_no_worse:=false
		var chosen:=PackedVector3Array()
		if row.found and row.complete:
			chosen=decode(array_from(row.chosen,true),row.triangles,true)
			if chosen.size()!=src.size():
				failures+=1
			else:
				chosen_codes=exact_codes(chosen,row.chosen)
				chosen_ok=orientation_ok(src,chosen,row.triangles)
				chosen_vertex_no_worse=true
				for i in range(src.size()):
					if err(src[i],chosen[i])>err(src[i],baseline[i])+1e-20:
						chosen_vertex_no_worse=false
		var accepted:=chosen_codes and chosen_ok and chosen_vertex_no_worse
		var mode:="chosen" if accepted else ("native" if floor_ok else "raw")
		var selected:=chosen if accepted else (baseline if floor_ok else raw)
		if not orientation_ok(src,selected,row.triangles):
			failures+=1
		var s0:=0.0;var s1:=0.0;var s2:=0.0;var sf:=0.0
		for i in range(row.source.size()):
			s0+=err(src[i],baseline[i]);s1+=err(src[i],nearest[i]);sf+=err(src[i],selected[i])
			if chosen.size()==src.size():s2+=err(src[i],chosen[i])
		rows.append({"family":row.family,"floor_codes":floor_codes_match,"nearest_codes":nearest_codes_match,"floor_ok":floor_ok,"nearest_ok":nearest_ok,"chosen_codes":chosen_codes,"chosen_ok":chosen_ok,"chosen_vertex_no_worse":chosen_vertex_no_worse,"accepted":accepted,"mode":mode,"floor_error":s0,"nearest_error":s1,"chosen_error":s2,"selected_error":sf})
	var f:=FileAccess.open("res://native_strict.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"rows":rows,"failures":failures}))
	print("Planar strict quantization native rows=",rows.size()," failures=",failures)
	quit(0 if failures==0 else 1)

