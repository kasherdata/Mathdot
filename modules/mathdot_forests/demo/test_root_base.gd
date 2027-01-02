extends SceneTree
var checks:=0
var failures:=0
func ck(ok:bool,msg:String)->void:
	checks+=1
	if not ok:
		failures+=1;push_error("FOREST_ROOT_TEST "+msg)
func _initialize():call_deferred("run")
func sig(m:ArrayMesh)->Array:
	var s:Array=[]
	for i in m.get_surface_count():
		s.append([var_to_bytes(m.surface_get_arrays(i)),var_to_bytes(m._get_surfaces()[i].get("lods",[])),m.surface_get_array_index_len(i),m.surface_get_array_len(i)])
	return s
func run()->void:
	ck(ClassDB.class_exists("MathdotForestTree3D"),"actual linked class")
	if failures:quit(2);return
	for kind in 7:
		var t:=ClassDB.instantiate("MathdotForestTree3D") as MeshInstance3D
		root.add_child(t);t.set("species",kind);t.set("tree_seed",1234);t.set("height",7.0)
		ck(t.get("root_base")==0 and t.get("pine_fascicles")==0 and t.get("bark_detail")==0 and not t.get("picture_enabled"),"legacy defaults")
		t.set("wind_strength",.4);t.set("leaf_loss",.2)
		ck(bool(t.call("bake")),"legacy bake")
		if t.mesh==null:root.remove_child(t);t.free();continue
		var old:=t.mesh as ArrayMesh;var os:=sig(old)
		if kind!=0:
			t.set("root_base",1)
			ck(not t.call("bake") and t.mesh==old and sig(t.mesh)==os,"nonoak refusal exact old resource")
		else:
			for mode in [1,2]:
				t.set("root_base",mode)
				ck(bool(t.call("bake")) and t.mesh!=old,"opt-in root geometry bake")
				if t.mesh==old:continue
				var m:=t.mesh as ArrayMesh;var ns:=sig(m)
				var extra:=168 if mode==2 else 0
				ck(ns[0][0]!=os[0][0] and ns[0][2]==os[0][2]+extra and ns[0][1]==os[0][1] and ns[1]==os[1],"wood exact index budget/LOD policy, leaf arrays and both LODs exact")
				for j in 2:
					var a:=old.surface_get_material(j) as ShaderMaterial
					var b:=m.surface_get_material(j) as ShaderMaterial
					ck(a.shader.code==b.shader.code and a.get_shader_parameter("center")==b.get_shader_parameter("center") and not bool(b.get_shader_parameter("use_picture")),"unchanged shader and legacy center")
				var p:PackedVector3Array=m.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
				var n:PackedVector3Array=m.surface_get_arrays(0)[Mesh.ARRAY_NORMAL]
				var bad:=0
				for i in p.size():
					if not p[i].is_finite() or not n[i].is_finite() or absf(n[i].length()-1.0)>.002:bad+=1
				ck(bad==0,"actual finite uploaded vertices and unit normals")
				ck(is_equal_approx(float(t.get_instance_shader_parameter("wind_strength")),.4) and is_equal_approx(float(t.get_instance_shader_parameter("leaf_loss")),.2) and not t.is_processing(),"same live wind/loss, no idle update")
				ck(t.get_node_or_null("ForestPicture")==null and t.visibility_range_end==0.0,"no picture")
				var path:="user://mathdot_root_base_test_%d_%d.res"%[OS.get_process_id(),mode]
				if FileAccess.file_exists(path):
					ck(false,"refuse existing output path")
				else:
					var saved:=ResourceSaver.save(m,path)
					ck(saved==OK,"save actual ArrayMesh")
					var loaded:ArrayMesh
					if saved==OK:loaded=ResourceLoader.load(path,"ArrayMesh",ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
					ck(loaded!=null and sig(loaded)==ns,"reload exact surface and LOD bytes")
					if saved==OK:DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
				ck(bool(t.call("bake")) and sig(t.mesh)==ns,"repeat deterministic")
				var before:=t.mesh
				t.set("picture_enabled",true)
				ck(not t.call("bake") and t.mesh==before and t.get_node_or_null("ForestPicture")==null,"root+picture refuses atomically")
				t.set("picture_enabled",false);t.set("bark_detail",1)
				ck(not t.call("bake") and t.mesh==before,"root+bark refuses atomically")
				t.set("bark_detail",0);t.set("pine_fascicles",1)
				ck(not t.call("bake") and t.mesh==before,"root+pine refuses atomically")
				t.set("pine_fascicles",0)
		t.set("root_base",0);ck(bool(t.call("bake")) and sig(t.mesh)==os,"legacy restoration exact")
		root.remove_child(t);t.free()
	print("FOREST_ROOT_TEST checks=",checks," failures=",failures)
	quit(2 if failures else 0)
