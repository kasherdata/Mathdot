extends SceneTree
func _initialize()->void:call_deferred("_run")
func v3(v:Vector3)->Array:return [v.x,v.y,v.z]
func attrs(a:Array)->Dictionary:
	var pos:Array=[];var normals:Array=[];var tangents:Array=[];var t:PackedFloat32Array=a[Mesh.ARRAY_TANGENT]
	for v in a[Mesh.ARRAY_VERTEX]:pos.append(v3(v))
	for v in a[Mesh.ARRAY_NORMAL]:normals.append(v3(v))
	for i in range(t.size()/4):tangents.append([t[i*4],t[i*4+1],t[i*4+2],t[i*4+3]])
	return {"p":pos,"n":normals,"t":tangents}
func make_arrays(relative:bool,shape:int,theta:float,sign_mode:int,tilt:bool)->Array:
	var out:Array=[];out.resize(Mesh.ARRAY_MAX)
	var p:=PackedVector3Array();var n:=PackedVector3Array();var t:=PackedFloat32Array()
	var base_positions:Array[Vector3]=[Vector3(0,0,0),Vector3(.02,0,0),Vector3(0,.02,0)]
	for i in range(3):
		var alpha:float=(theta if shape==1 else (-.7*theta if shape==2 else 0.0))+.13*i
		var spin:=Quaternion(Vector3(0,0,1),alpha)
		var lean:=Quaternion(Vector3(0,1,0),(.17*i+.23*shape) if tilt else 0.0)
		var tv:Vector3=lean*(spin*Vector3.RIGHT);var nv:Vector3=lean*Vector3(0,0,1)
		var offset:=Vector3(.001*shape,.002*shape,-.003*shape)
		p.append(offset if relative and shape>0 else base_positions[i]+offset)
		n.append(nv);var base_sign:float=-1.0 if i==1 else 1.0;var sign:float=base_sign
		if (sign_mode==1 and shape==1) or (sign_mode==2 and shape==2):sign=-base_sign
		t.append_array([tv.x,tv.y,tv.z,sign])
	out[Mesh.ARRAY_VERTEX]=p;out[Mesh.ARRAY_NORMAL]=n;out[Mesh.ARRAY_TANGENT]=t
	if shape==0:out[Mesh.ARRAY_TEX_UV]=PackedVector2Array([Vector2(0,0),Vector2(1,0),Vector2(0,1)])
	return out
func correct_pack(base:Array,shapes:Array,weights:Array,relative:bool)->Dictionary:
	# Source-math oracle: decoded base and target arrays, normalized RGB only;
	# native ArrayMesh packing supplied as independent author-side strong control.
	var a:Array=base.duplicate(true);var p:PackedVector3Array=base[Mesh.ARRAY_VERTEX];var n:PackedVector3Array=base[Mesh.ARRAY_NORMAL];var t:PackedFloat32Array=base[Mesh.ARRAY_TANGENT]
	var sum_w:float=0.0
	for j in range(weights.size()):
		if absf(float(weights[j]))>.0001:sum_w+=float(weights[j])
	var factor:float=1.0 if relative else 1.0-sum_w
	var out_p:=PackedVector3Array();var out_n:=PackedVector3Array();var out_t:=PackedFloat32Array();var valid:bool=true
	for i in range(p.size()):
		var pp:Vector3=p[i]*factor;var nn:Vector3=n[i]*factor;var tt:=Vector3(t[4*i],t[4*i+1],t[4*i+2])*factor
		for j in range(weights.size()):
			var w:float=weights[j]
			if absf(w)<=.0001:continue
			var sp:PackedVector3Array=shapes[j][Mesh.ARRAY_VERTEX];var sn:PackedVector3Array=shapes[j][Mesh.ARRAY_NORMAL];var st:PackedFloat32Array=shapes[j][Mesh.ARRAY_TANGENT]
			pp+=sp[i]*w;nn+=sn[i]*w;tt+=Vector3(st[i*4],st[i*4+1],st[i*4+2])*w
		if nn.length()<.005 or tt.length()<.005:valid=false
		out_p.append(pp);out_n.append(nn.normalized());var tn:=tt.normalized();out_t.append_array([tn.x,tn.y,tn.z,t[4*i+3]])
	if not valid:return {"refused":true}
	a[Mesh.ARRAY_VERTEX]=out_p;a[Mesh.ARRAY_NORMAL]=out_n;a[Mesh.ARRAY_TANGENT]=out_t
	var m:=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a);return attrs(m.surface_get_arrays(0))
func _run()->void:
	var rows:Array=[];var errors:int=0
	var weight_rows:Array=[[0.,0.],[.000099,0.],[.0001,0.],[.000101,0.],[.1,0.],[.5,0.],[1.,0.],[-.5,0.],[0.,.5],[.2,.3],[1.,1.],[.5,-.25],[-1.,1.],[1.5,0.]]
	for relative in [false,true]:
		for theta0 in [0.,45.,90.,135.,179.9]:
			for signs in range(3):
				for tilt in [false,true]:
					var theta:float=deg_to_rad(theta0);var b:Array=make_arrays(relative,0,theta,signs,tilt);var bs:Array=[make_arrays(relative,1,theta,signs,tilt),make_arrays(relative,2,theta,signs,tilt)]
					var m:=ArrayMesh.new();m.add_blend_shape("A");m.add_blend_shape("B");m.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_RELATIVE if relative else Mesh.BLEND_SHAPE_MODE_NORMALIZED;m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,b,bs)
					var inst:=MeshInstance3D.new();inst.mesh=m;root.add_child(inst)
					var base:Array=m.surface_get_arrays(0);var shapes:Array=m.surface_get_blend_shape_arrays(0)
					for w in weight_rows:
						inst.set_blend_shape_value(0,w[0]);inst.set_blend_shape_value(1,w[1]);var applied:Array=[inst.get_blend_shape_value(0),inst.get_blend_shape_value(1)]
						var baked:=inst.bake_mesh_from_current_blend_shape_mix()
						if baked==null or baked.get_surface_count()!=1:errors+=1;continue
						var expected:Dictionary=correct_pack(base,shapes,applied,relative)
						rows.append({"relative":relative,"theta":theta0,"sign_mode":signs,"tilt":tilt,"weight_request":w,"weights":applied,"base":attrs(base),"shapes":[attrs(shapes[0]),attrs(shapes[1])],"actual":attrs(baked.surface_get_arrays(0)),"control":expected,"format":m.surface_get_format(0)})
					root.remove_child(inst);inst.free()
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify(rows));f.close();print("native morph tangent bakes=",rows.size()," errors=",errors);quit(0 if errors==0 else 1)
