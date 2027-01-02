extends SceneTree
var checks:=0
var failures:=0
func ck(ok:bool,msg:String)->void:
	checks+=1
	if not ok:
		failures+=1;push_error("FOREST_BARK_TEST "+msg)
func _initialize():call_deferred("run")
func sig(m:ArrayMesh)->Array:
	var s:Array=[]
	for i in m.get_surface_count():
		s.append([var_to_bytes(m.surface_get_arrays(i)),var_to_bytes(m._get_surfaces()[i].get("lods",[])),m.surface_get_array_index_len(i),m.surface_get_array_len(i)])
	return s
func run():
	ck(ClassDB.class_exists("MathdotForestTree3D"),"actual linked class")
	if failures:quit(2);return
	var heights:=[7.0,8.0,7.0,5.0,8.0,6.0,2.0]
	for kind in [0,1,2,3,4,5,6]:
		var t:=ClassDB.instantiate("MathdotForestTree3D") as MeshInstance3D
		root.add_child(t);t.set("species",kind);t.set("tree_seed",1234);t.set("height",heights[kind])
		ck(t.get("bark_detail")==0 and not t.get("picture_enabled"),"default legacy/picture off")
		t.set("wind_strength",.4);t.set("leaf_loss",.2)
		ck(t.call("bake"),"legacy bake")
		var legacy:=t.mesh as ArrayMesh
		var legacy_sig:=sig(legacy)
		var legacy_code:String=legacy.surface_get_material(0).shader.code
		ck(not ("bark_detail_mode" in legacy_code),"legacy shader unchanged")
		var old_leaf:String="" if kind==5 else legacy.surface_get_material(1).shader.code
		for mode in [1,2]:
			t.set("bark_detail",mode);ck(t.call("bake"),"detail bake")
			var m:=t.mesh as ArrayMesh
			ck(sig(m)==legacy_sig and m.get_aabb()==legacy.get_aabb(),"all geometry/index/LOD arrays and bounds exact")
			var wood:=m.surface_get_material(0) as ShaderMaterial
			ck(int(wood.get_shader_parameter("bark_detail_mode"))==mode,"exact colour/relief control")
			if kind!=5:ck(m.surface_get_material(1).shader.code==old_leaf,"exact leaf shader")
			ck(is_equal_approx(float(t.get_instance_shader_parameter("wind_strength")),.4) and is_equal_approx(float(t.get_instance_shader_parameter("leaf_loss")),.2),"same wind/leaf loss")
			ck(not t.get("picture_enabled") and t.get_node_or_null("ForestPicture")==null and t.visibility_range_end==0.0,"no picture")
		var before:=t.mesh
		t.set("picture_enabled",true)
		ck(not t.call("bake") and t.mesh==before and t.get_node_or_null("ForestPicture")==null,"refuse detail+unverified picture atomically")
		t.set("picture_enabled",false)
		t.set("bark_detail",99);ck(t.get("bark_detail")==2,"invalid mode refused")
		t.set("bark_detail",0);ck(t.call("bake"),"restore legacy")
		ck(sig(t.mesh)==legacy_sig and t.mesh.surface_get_material(0).shader.code==legacy_code,"legacy byte parity")
		root.remove_child(t);t.free()
	print("FOREST_BARK_TEST checks=",checks," failures=",failures)
	quit(2 if failures else 0)
