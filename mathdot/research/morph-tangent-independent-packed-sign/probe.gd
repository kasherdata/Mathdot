extends SceneTree
func _initialize():call_deferred("_run")
func v(vv:Vector3)->Array:return [vv.x,vv.y,vv.z]
func arr(t:Vector3,sgn:float,relative:bool=false)->Array:
 var a=[];a.resize(Mesh.ARRAY_MAX)
 a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]) if relative else PackedVector3Array([Vector3.ZERO,Vector3.RIGHT,Vector3.UP])
 a[Mesh.ARRAY_NORMAL]=PackedVector3Array([Vector3.BACK,Vector3.BACK,Vector3.BACK])
 var p=PackedFloat32Array()
 for i in range(3):p.append_array([t.x,t.y,t.z,sgn])
 a[Mesh.ARRAY_TANGENT]=p
 return a
func word(m:ArrayMesh,blend:bool=false)->int:
 var surfaces=m.get("_surfaces")
 var d=surfaces[0]
 var bytes:PackedByteArray=d["blend_shapes"] if blend else d["vertex_data"]
 # 3 vertices * 12 bytes xyz, first packed normal 4, then tangent word.
 if bytes.size()!=60:
  push_error("unexpected stride "+str(bytes.size()))
  quit(2)
 return bytes.decode_u32(40)
func decoded(a:Array)->Array:
 var t:PackedFloat32Array=a[Mesh.ARRAY_TANGENT]
 return [t[0],t[1],t[2],t[3]]
func pack(t:Vector3,sgn:float,normalize_first:bool)->Array:
 var m=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr(t.normalized() if normalize_first else t,sgn))
 return [word(m),decoded(m.surface_get_arrays(0))]
func test(name:String,p:Vector3,q:Vector3,base_sign:float,target_sign:float,relative:bool,weights:Array)->Array:
 var m=ArrayMesh.new();m.add_blend_shape("Target");m.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_RELATIVE if relative else Mesh.BLEND_SHAPE_MODE_NORMALIZED
 m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr(p,base_sign),[arr(q,target_sign,relative)])
 var node=MeshInstance3D.new();node.mesh=m;root.add_child(node)
 var aa=m.surface_get_arrays(0);var bb=m.surface_get_blend_shape_arrays(0)[0];var a=decoded(aa);var b=decoded(bb)
 var out=[]
 for w0 in weights:
  node.set_blend_shape_value(0,w0);var w=node.get_blend_shape_value(0)
  var baked=node.bake_mesh_from_current_blend_shape_mix();var old=decoded(baked.surface_get_arrays(0))
  var av=Vector3(a[0],a[1],a[2]);var bv=Vector3(b[0],b[1],b[2])
  var t=av
  if absf(w)>.0001:t=av+bv*w if relative else av*(1-w)+bv*w
  var corrected=[];var corrected_norm=[]
  if t.length()>.0001:
   corrected=pack(t,a[3],false);corrected_norm=pack(t,a[3],true)
  out.append({"name":name,"relative":relative,"weight":w,"original_inputs":[v(p),v(q)],"base":a,"shape":b,"base_word":word(m),"shape_word":word(m,true),"bake":old,"bake_word":word(baked),"corrected":corrected,"corrected_norm":corrected_norm,"mix":v(t),"mix_length":t.length()})
 root.remove_child(node);node.free()
 return out
func _run():
 var rows=[]
 rows.append_array(test("normalized90",Vector3.RIGHT,Vector3.UP,1.,1.,false,[0.,.000099,.0001,.000101,.5,1.,-.5]))
 rows.append_array(test("relative_sign",Vector3.RIGHT,Vector3.UP,-1.,1.,true,[0.,.5,1.,2.,-.5]))
 rows.append_array(test("relative_negative_clear",Vector3.RIGHT,Vector3.UP,1.,1.,true,[-2.]))
 rows.append_array(test("relative_cancel",Vector3.RIGHT,Vector3.RIGHT,1.,1.,true,[-1.,0.,1.]))
 rows.append_array(test("nonunit",Vector3.RIGHT*.1,Vector3.UP*2.,1.,1.,true,[.5,1.]))
 for i in range(1,90):
  var theta=deg_to_rad(i)
  var a=Vector3(sin(theta),-cos(theta),0)
  var b=Vector3(-sin(theta),-cos(theta),0)
  rows.append_array(test("south_"+str(i),a,b,1.,1.,false,[0.,.5]))
  rows.append_array(test("south_negative_"+str(i),a,b,-1.,-1.,false,[.5]))
 print(JSON.stringify(rows))
 quit()
