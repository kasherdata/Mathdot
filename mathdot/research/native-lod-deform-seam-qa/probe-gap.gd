extends SceneTree
func _initialize()->void:call_deferred("_run")
func va(v:Vector3)->Array:return [v.x,v.y,v.z]
func append_patch(a:Array,shape:Array,N:int,side:int,mode:String,tag:bool)->void:
	var p:PackedVector3Array=a[Mesh.ARRAY_VERTEX];var n:PackedVector3Array=a[Mesh.ARRAY_NORMAL];var uv:PackedVector2Array=a[Mesh.ARRAY_TEX_UV];var uv2:PackedVector2Array=a[Mesh.ARRAY_TEX_UV2];var ixs:PackedInt32Array=a[Mesh.ARRAY_INDEX]
	var b:PackedInt32Array=PackedInt32Array() if a[Mesh.ARRAY_BONES]==null else a[Mesh.ARRAY_BONES];var w:PackedFloat32Array=PackedFloat32Array() if a[Mesh.ARRAY_WEIGHTS]==null else a[Mesh.ARRAY_WEIGHTS]
	var mp:PackedVector3Array=PackedVector3Array();var mn:PackedVector3Array=PackedVector3Array()
	if mode.begins_with("morph"):mp=shape[Mesh.ARRAY_VERTEX];mn=shape[Mesh.ARRAY_NORMAL]
	var base:int=p.size()
	for j in range(N+1):
		for i in range(N+1):
			var x:float=(float(i)/N-(1. if side==0 else 0.))*.12;var y:float=float(j)/N*.24-.12;var v:=Vector3(x+(.03 if side==1 else 0.),y,0)
			p.append(v);n.append(Vector3(0,0,1));uv.append(Vector2(x*2.+.5,y*2.+.5));uv2.append(Vector2(x*2.+.25+(float(side)*.5 if tag else 0.),y*2.+.5))
			if mode.begins_with("skin"):
				if mode=="skin_mixed":b.append_array([0,1,0,0]);w.append_array([49151.0/65535.0 if side==0 else 16384.0/65535.0,16384.0/65535.0 if side==0 else 49151.0/65535.0,0,0])
				else:b.append_array([0 if mode=="skin_shared" else side,0,0,0]);w.append_array([1.,0.,0.,0.])
			if mode.begins_with("morph"):
				mp.append(v+Vector3(0,0,.06 if mode=="morph_shared" or side==1 else -.06));mn.append(Vector3(0,0,1))
	for j in range(N):
		for i in range(N):
			var k:int=base+j*(N+1)+i;ixs.append_array([k,k+N+1,k+1,k+1,k+N+1,k+N+2])
	a[Mesh.ARRAY_VERTEX]=p;a[Mesh.ARRAY_NORMAL]=n;a[Mesh.ARRAY_TEX_UV]=uv;a[Mesh.ARRAY_TEX_UV2]=uv2;a[Mesh.ARRAY_INDEX]=ixs
	if mode.begins_with("skin"):a[Mesh.ARRAY_BONES]=b;a[Mesh.ARRAY_WEIGHTS]=w
	if mode.begins_with("morph"):shape[Mesh.ARRAY_VERTEX]=mp;shape[Mesh.ARRAY_NORMAL]=mn
func arrays0()->Array:
	var a:Array=[];a.resize(Mesh.ARRAY_MAX);a[Mesh.ARRAY_VERTEX]=PackedVector3Array();a[Mesh.ARRAY_NORMAL]=PackedVector3Array();a[Mesh.ARRAY_TEX_UV]=PackedVector2Array();a[Mesh.ARRAY_TEX_UV2]=PackedVector2Array();a[Mesh.ARRAY_INDEX]=PackedInt32Array();return a
func shape0()->Array:
	var a:Array=[];a.resize(Mesh.ARRAY_MAX);a[Mesh.ARRAY_VERTEX]=PackedVector3Array();a[Mesh.ARRAY_NORMAL]=PackedVector3Array();return a
func add_sur(m:ImporterMesh,a:Array,s:Array,mode:String)->void:
	var bs:Array[Array]=[]
	if mode.begins_with("morph"):bs.append(s)
	m.add_surface(Mesh.PRIMITIVE_TRIANGLES,a,bs)
func run_case(N:int,mode:String,variant:String,reverse:bool)->Dictionary:
	var m:=ImporterMesh.new()
	if mode.begins_with("morph"):m.add_blend_shape("Morph");m.set_blend_shape_mode(Mesh.BLEND_SHAPE_MODE_NORMALIZED)
	var order:Array=[1,0] if reverse else [0,1]
	var arrays:Array=[];var sides:Array=[]
	if variant=="separate" or variant=="collision_separate":
		for side in order:
			var a:=arrays0();var s:=shape0();append_patch(a,s,N,side,mode,false);add_sur(m,a,s,mode);arrays.append(a);sides.append([side])
	else:
		var a:=arrays0();var s:=shape0()
		for side in order:append_patch(a,s,N,side,mode,variant=="uv2_split" or variant=="collision_uv2")
		add_sur(m,a,s,mode);arrays.append(a);sides.append(order)
	var trs:Array=[]
	if variant=="identity_pose":trs=[Transform3D.IDENTITY,Transform3D.IDENTITY]
	if variant.begins_with("collision"):trs=[Transform3D.IDENTITY,Transform3D(Basis.IDENTITY,Vector3(-.03,0,0))]
	if variant=="split_pose":trs=[Transform3D(Basis.IDENTITY,Vector3(0,0,-.1)),Transform3D(Basis.IDENTITY,Vector3(0,0,.1))]
	m.generate_lods(60.,0.,trs)
	var am:=m.get_mesh();var surfaces:Array=[]
	for si in range(m.get_surface_count()):
		var a:Array=am.surface_get_arrays(si);var source:Array=m.get_surface_arrays(si);var p:Array=[];var bones:Array=[];var weights:Array=[];var delta:Array=[];var labels:Array=[]
		var vv:PackedVector3Array=a[Mesh.ARRAY_VERTEX];var src:PackedVector3Array=source[Mesh.ARRAY_VERTEX];var ix:PackedInt32Array=a[Mesh.ARRAY_INDEX];var bi:PackedInt32Array=PackedInt32Array() if a[Mesh.ARRAY_BONES]==null else a[Mesh.ARRAY_BONES];var wi:PackedFloat32Array=PackedFloat32Array() if a[Mesh.ARRAY_WEIGHTS]==null else a[Mesh.ARRAY_WEIGHTS]
		var morph:PackedVector3Array=PackedVector3Array()
		if mode.begins_with("morph"):morph=am.surface_get_blend_shape_arrays(si)[0][Mesh.ARRAY_VERTEX]
		for i in range(vv.size()):
			p.append(va(vv[i]));labels.append(sides[si][i/((N+1)*(N+1))])
			if bi.size()>0:bones.append([bi[4*i],bi[4*i+1],bi[4*i+2],bi[4*i+3]]);weights.append([wi[4*i],wi[4*i+1],wi[4*i+2],wi[4*i+3]])
			if morph.size()>0:delta.append(va(morph[i]-vv[i]))
		var lods:Array=[];var rd:Dictionary=RenderingServer.mesh_get_surface(am.get_rid(),si);var buf_lods:Array=rd.get("lods",[])
		for li in range(m.get_surface_lod_count(si)):
			var raw:PackedInt32Array=m.get_surface_lod_indices(si,li);var packed:Array=[]
			if li<buf_lods.size():
				var bytes:PackedByteArray=buf_lods[li]["index_data"]
				var stride:int=bytes.size()/raw.size() if raw.size()>0 else 0
				for j in range(raw.size()):packed.append(bytes.decode_u16(j*2) if stride==2 else bytes.decode_u32(j*4))
			lods.append({"distance":m.get_surface_lod_size(si,li),"indices":Array(raw),"packed_indices":packed})
		surfaces.append({"p":p,"labels":labels,"bones":bones,"weights":weights,"delta":delta,"base_indices":Array(ix),"source_indices_equal":source[Mesh.ARRAY_INDEX]==ix,"source_vertices_equal":src==vv,"lods":lods,"packed_lod_count":buf_lods.size()})
	return {"N":N,"mode":mode,"variant":variant,"reverse":reverse,"surfaces":surfaces}
func _run()->void:
	var rows:Array=[]
	for N in [8,16]:
		for variant in ["merged","identity_pose","collision_pose","collision_uv2","collision_separate"]:
			for rev in [false,true]:rows.append(run_case(N,"skin_exclusive",variant,rev))
	var f:=FileAccess.open("res://native-gap.json",FileAccess.WRITE);f.store_string(JSON.stringify(rows));f.close();print("native gap LOD cases=",rows.size());quit()
