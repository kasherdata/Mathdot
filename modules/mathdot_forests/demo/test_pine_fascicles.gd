extends SceneTree
var checks:=0
var failures:=0
func ck(ok:bool,msg:String)->void:
	checks+=1
	if not ok:
		failures+=1;push_error("FOREST_PINE_TEST "+msg)
func _initialize():call_deferred("run")
func sig(m:ArrayMesh)->Array:
	var s:Array=[]
	for i in m.get_surface_count():
		s.append([var_to_bytes(m.surface_get_arrays(i)),var_to_bytes(m._get_surfaces()[i].get("lods",[])),m.surface_get_array_index_len(i),m.surface_get_array_len(i)])
	return s
func lod_indices(m:ArrayMesh,level:int)->PackedInt32Array:
	var data:Array=m._get_surfaces()[1].get("lods",[])
	var bytes:PackedByteArray=data[2*level+1]
	var stride:=4 if m.surface_get_array_len(1)>65536 else 2
	var result:=PackedInt32Array()
	for i in range(0,bytes.size(),stride):
		result.append(bytes.decode_u32(i) if stride==4 else bytes.decode_u16(i))
	return result
func check_leaf_lists(old:Array,now:Array,oa:PackedInt32Array,na:PackedInt32Array)->void:
	ck(oa.size()==na.size(),"identical leaf triangle count")
	if oa.size()!=na.size():return
	var u0:PackedVector2Array=old[Mesh.ARRAY_TEX_UV];var u1:PackedVector2Array=now[Mesh.ARRAY_TEX_UV]
	var c0:PackedColorArray=old[Mesh.ARRAY_COLOR];var c1:PackedColorArray=now[Mesh.ARRAY_COLOR]
	var error:=0
	for i in oa.size():
		if oa[i]<0 or oa[i]>=u0.size() or na[i]<0 or na[i]>=u1.size():error+=1;continue
		if u0[oa[i]].x!=u1[na[i]].x or c0[oa[i]].a!=c1[na[i]].a:error+=1
	ck(error==0,"same leaf loss ID and wind weight for all indexed corners")
func run():
	ck(ClassDB.class_exists("MathdotForestTree3D"),"actual linked class")
	if failures:quit(2);return
	for kind in 7:
		var t:=ClassDB.instantiate("MathdotForestTree3D") as MeshInstance3D
		root.add_child(t);t.set("species",kind);t.set("tree_seed",1234);t.set("height",8.0)
		ck(t.get("pine_fascicles")==0 and t.get("bark_detail")==0 and not t.get("picture_enabled"),"default legacy/picture off")
		t.set("wind_strength",.4);t.set("leaf_loss",.2)
		ck(t.call("bake"),"legacy bake")
		var legacy:=t.mesh as ArrayMesh
		var old_sig:=sig(legacy)
		t.set("pine_fascicles",1)
		if kind!=4:
			ck(not t.call("bake") and t.mesh==legacy and sig(t.mesh)==old_sig,"nonpine atomically refused")
		else:
			ck(t.call("bake"),"pine narrow bake")
			var m:=t.mesh as ArrayMesh
			var ns:=sig(m)
			ck(ns[0]==old_sig[0] and ns[1][2]==old_sig[1][2] and ns[1][0]!=old_sig[1][0],"wood exact, leaf triangle count exact, geometry changed")
			ck(float(ns[1][3])<=2.5*float(old_sig[1][3]),"bounded vertex storage expansion")
			var a:=legacy.surface_get_arrays(1);var b:=m.surface_get_arrays(1)
			check_leaf_lists(a,b,a[Mesh.ARRAY_INDEX],b[Mesh.ARRAY_INDEX])
			var la:Array=legacy._get_surfaces()[1].get("lods",[]);var lb:Array=m._get_surfaces()[1].get("lods",[])
			ck(la.size()==lb.size() and la.size()==4,"both leaf LODs")
			if la.size()==lb.size() and la.size()==4:
				for l in 2:
					ck(la[l*2]==lb[l*2],"same LOD threshold")
					check_leaf_lists(a,b,lod_indices(legacy,l),lod_indices(m,l))
			var pp:PackedVector3Array=b[Mesh.ARRAY_VERTEX];var nn:PackedVector3Array=b[Mesh.ARRAY_NORMAL];var ii:PackedInt32Array=b[Mesh.ARRAY_INDEX]
			var bad:=0
			for j in range(0,ii.size(),3):
				var n:Vector3=(pp[ii[j+2]]-pp[ii[j]]).cross(pp[ii[j+1]]-pp[ii[j]]).normalized()
				for k in 3:
					if not nn[ii[j+k]].is_finite() or absf(nn[ii[j+k]].length()-1.0)>.001 or n.dot(nn[ii[j+k]])<.995:bad+=1
			ck(bad==0,"actual uploaded clockwise geometric normals")
			ck(is_equal_approx(float(t.get_instance_shader_parameter("wind_strength")),.4) and is_equal_approx(float(t.get_instance_shader_parameter("leaf_loss")),.2),"same live wind/loss")
			for j in 2:ck(m.surface_get_material(j).shader.code==legacy.surface_get_material(j).shader.code,"unchanged material shader")
			ck(t.get_node_or_null("ForestPicture")==null and t.visibility_range_end==0.0,"no picture")
			ck(t.call("bake") and sig(t.mesh)==ns,"repeat deterministic narrow")
			var before:=t.mesh
			t.set("picture_enabled",true)
			ck(not t.call("bake") and t.mesh==before and t.get_node_or_null("ForestPicture")==null,"experimental pine+picture atomically refused")
			t.set("picture_enabled",false)
		t.set("pine_fascicles",0);ck(t.call("bake"),"restore legacy")
		ck(sig(t.mesh)==old_sig,"legacy bytes exact")
		root.remove_child(t);t.free()
	print("FOREST_PINE_TEST checks=",checks," failures=",failures)
	quit(2 if failures else 0)
