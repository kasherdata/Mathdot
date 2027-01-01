extends SceneTree
func _initialize()->void:call_deferred("_run")
func v3(a:Vector3)->Array:return [a.x,a.y,a.z]
func matrix(t:Transform3D)->Array:
	var b:=t.basis
	return [[b.x.x,b.y.x,b.z.x,t.origin.x],[b.x.y,b.y.y,b.z.y,t.origin.y],[b.x.z,b.y.z,b.z.z,t.origin.z],[0,0,0,1]]
func find_type(n:Node,typ:String)->Node:
	if n.is_class(typ):return n
	var x:=n.find_children("*",typ,true,false)
	return x[0] if x.size()>0 else null
func run_case(row:Dictionary,remove:bool,times:Array)->Dictionary:
	var st:=GLTFState.new();var doc:=GLTFDocument.new()
	var file:String="res://glbs/%s.glb"%row.name
	var err:int=doc.append_from_buffer(FileAccess.get_file_as_bytes(file),"",st)
	if err!=OK:return {"name":row.name,"remove":remove,"error":"append "+str(err)}
	var scene:Node=doc.generate_scene(st,int(row.fps),false,remove)
	if scene==null:return {"name":row.name,"remove":remove,"error":"generate"}
	root.add_child(scene)
	var sk:=find_type(scene,"Skeleton3D") as Skeleton3D
	var mi:=find_type(scene,"MeshInstance3D") as MeshInstance3D
	var ap:=find_type(scene,"AnimationPlayer") as AnimationPlayer
	if sk==null or mi==null or ap==null or mi.skin==null or mi.mesh==null:
		var report={"name":row.name,"remove":remove,"error":"nodes missing","sk":sk!=null,"mesh":mi!=null,"anim":ap!=null}
		root.remove_child(scene);scene.free();return report
	var ar:Array=mi.mesh.surface_get_arrays(0)
	var vv:PackedVector3Array=ar[Mesh.ARRAY_VERTEX];var uv:PackedVector2Array=ar[Mesh.ARRAY_TEX_UV];var bb:PackedInt32Array=ar[Mesh.ARRAY_BONES];var ww:PackedFloat32Array=ar[Mesh.ARRAY_WEIGHTS]
	var vertices:Array=[];var ids:Array=[];var bone_rows:Array=[];var weight_rows:Array=[]
	for i in range(vv.size()):
		vertices.append(v3(vv[i]));ids.append(roundi(uv[i].x*23.0))
		var b:Array=[];var w:Array=[]
		for j in range(4):
			b.append(bb[i*4+j]);w.append(ww[i*4+j])
		bone_rows.append(b);weight_rows.append(w)
	var bind:Array=[];var names:Array=[];var rest:Array=[];var pose_initial:Array=[];var local_rest:Array=[];var parents:Array=[]
	for j in range(mi.skin.get_bind_count()):
		var b:int=mi.skin.get_bind_bone(j)
		if mi.skin.get_bind_name(j)!=&"":b=sk.find_bone(mi.skin.get_bind_name(j))
		if b<0:root.remove_child(scene);scene.free();return {"name":row.name,"remove":remove,"error":"bad bind"}
		names.append(String(sk.get_bone_name(b)));bind.append(matrix(mi.skin.get_bind_pose(j)));rest.append(matrix(sk.get_bone_global_rest(b)));pose_initial.append(matrix(sk.get_bone_global_pose(b)));local_rest.append(matrix(sk.get_bone_rest(b)));parents.append(sk.get_bone_parent(b))
	var anim_name:StringName=&""
	for n in ap.get_animation_list():
		if n!="RESET":anim_name=n;break
	if anim_name==&"":
		root.remove_child(scene);scene.free();return {"name":row.name,"remove":remove,"error":"no animation"}
	var an:=ap.get_animation(anim_name)
	var tracks:Array=[]
	for k in range(an.get_track_count()):tracks.append([String(an.track_get_path(k)),an.track_get_type(k),an.track_get_key_count(k)])
	ap.play(anim_name);ap.advance(0)
	var direct:=Animation.new()
	direct.length=1.0
	var di:=direct.add_track(Animation.TYPE_POSITION_3D)
	direct.track_set_interpolation_type(di,Animation.INTERPOLATION_NEAREST)
	for j in range(row.knots.size()):
		var v:Array=row.values[j];direct.position_track_insert_key(di,float(row.knots[j]),Vector3(v[0],v[1],v[2]))
	var direct_values:Array=[];var actual_values:Array=[];var actual_keys:Array=[]
	for k in range(an.track_get_key_count(0)):
		actual_keys.append([an.track_get_key_time(0,k),v3(an.track_get_key_value(0,k))])
	var poses:Array=[];var local_poses:Array=[];var native_points:Array=[]
	for time in times:
		ap.seek(float(time),true);ap.advance(0);sk.force_update_all_bone_transforms()
		direct_values.append(v3(direct.position_track_interpolate(di,float(time))))
		actual_values.append(v3(an.position_track_interpolate(0,float(time))))
		var jp:Array=[];var lp:Array=[];var transform_rows:Array[Transform3D]=[]
		for j in range(mi.skin.get_bind_count()):
			var b:int=mi.skin.get_bind_bone(j)
			if mi.skin.get_bind_name(j)!=&"":b=sk.find_bone(mi.skin.get_bind_name(j))
			var jt:Transform3D=sk.get_bone_global_pose(b);jp.append(matrix(jt));lp.append(matrix(sk.get_bone_pose(b)));transform_rows.append(jt*mi.skin.get_bind_pose(j))
		poses.append(jp);local_poses.append(lp)
		var pts:Array=[]
		for i in range(vv.size()):
			var p:=Vector3.ZERO
			for j in range(4):
				var b:int=bb[i*4+j];var w:float=ww[i*4+j]
				if w>0:p+=(transform_rows[b]*vv[i])*w
			pts.append(v3(p))
		native_points.append(pts)
	var result={"name":row.name,"remove":remove,"vertices":vertices,"ids":ids,"bones":bone_rows,"weights":weight_rows,"bind":bind,"bind_names":names,"rest":rest,"local_rest":local_rest,"parents":parents,"initial":pose_initial,"poses":poses,"local_poses":local_poses,"native_points":native_points,"tracks":tracks,"direct_values":direct_values,"actual_values":actual_values,"actual_keys":actual_keys,"skeleton_global":matrix(sk.global_transform),"mesh_global":matrix(mi.global_transform)}
	root.remove_child(scene);scene.free();return result
func _run()->void:
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	var out:Array=[];var fail:int=0
	for row in d.rows:
		for remove in [true,false]:
			var r:Dictionary=run_case(row,remove,d.times)
			if r.has("error"):fail+=1
			out.append(r)
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify({"rows":out,"failures":fail}));f.close()
	print("native glTF import runs=",out.size()," failures=",fail)
	quit(0 if fail==0 else 1)
