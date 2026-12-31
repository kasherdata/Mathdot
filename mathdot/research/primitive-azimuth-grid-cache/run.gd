extends SceneTree
func _initialize():
 var f=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
 var total=0
 var aabb_differences=0
 var start=Time.get_ticks_usec()
 for k in range(144):
  var m: PrimitiveMesh
  var radius: float = 0.125 + float(k%11)/5.0
  var h: float = radius * (2.0 + float(k%7)/3.0)
  var rad: int = [4,7,8,11,16,32,64,127,128][k%9]
  var rings: int = [1,2,5,8,16,33,64,127][(k/9)%8]
  if k%2 == 0:
   m=SphereMesh.new()
   m.is_hemisphere=k%4==0
  else:
   m=CapsuleMesh.new()
  m.radius=radius
  m.height=h
  m.radial_segments=rad
  m.rings=rings
  m.add_uv2=k%3==0
  var a=m.get_mesh_arrays()
  if a.is_empty():
   print("EMPTY")
   quit(2)
   return
  var v: PackedVector3Array=a[Mesh.ARRAY_VERTEX]
  var nn: PackedVector3Array=a[Mesh.ARRAY_NORMAL]
  var tt: PackedFloat32Array=a[Mesh.ARRAY_TANGENT]
  var uv: PackedVector2Array=a[Mesh.ARRAY_TEX_UV]
  var ii: PackedInt32Array=a[Mesh.ARRAY_INDEX]
  var uv2: PackedVector2Array=PackedVector2Array() if not m.add_uv2 else a[Mesh.ARRAY_TEX_UV2]
  var box=m.get_aabb()
  var expected=AABB(v[0],Vector3.ZERO)
  for q in range(1,v.size()):
   expected=expected.expand(v[q])
  if box!=expected:
   aabb_differences+=1
  f.store_line("%d %d %d %d %d %d %d %d %d %d %d" % [k,rad,rings,v.size(),nn.size(),tt.size(),uv.size(),uv2.size(),ii.size(),int(m.add_uv2),int(m is SphereMesh and m.is_hemisphere)])
  f.store_float(m.radius)
  f.store_float(m.height)
  f.store_float(m.uv2_padding*0.2)
  f.store_buffer(v.to_byte_array())
  f.store_buffer(nn.to_byte_array())
  f.store_buffer(tt.to_byte_array())
  f.store_buffer(uv.to_byte_array())
  f.store_buffer(uv2.to_byte_array())
  f.store_buffer(ii.to_byte_array())
  total+=v.size()
 print("native cases 144 vertices ",total," AABB differences ",aabb_differences," full fixture us ",Time.get_ticks_usec()-start)
 quit()
