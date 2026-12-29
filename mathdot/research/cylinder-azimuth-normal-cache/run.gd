extends SceneTree
func _initialize():
 var f=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
 var total=0
 var aabb_differences=0
 for k in range(144):
  var m=CylinderMesh.new()
  m.top_radius=0.0 if k%7==0 else 0.125+float(k%11)/5.0
  m.bottom_radius=0.0 if k%11==0 and m.top_radius>0 else 0.25+float(k%13)/6.0
  m.height=0.125+float(k%17)/3.0
  m.radial_segments=[4,7,8,11,16,32,64,127,128][k%9]
  m.rings=[0,1,2,5,8,16,33,64][(k/9)%8]
  m.cap_top=k%4!=0
  m.cap_bottom=k%4!=1
  m.add_uv2=k%3==0
  var a=m.get_mesh_arrays()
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
  f.store_line("%d %d %d %d %d %d %d %d %d %d %d" % [m.radial_segments,m.rings,int(m.cap_top),int(m.cap_bottom),int(m.add_uv2),v.size(),nn.size(),tt.size(),uv.size(),uv2.size(),ii.size()])
  f.store_float(m.top_radius)
  f.store_float(m.bottom_radius)
  f.store_float(m.height)
  f.store_float(m.uv2_padding*0.2)
  f.store_buffer(v.to_byte_array())
  f.store_buffer(nn.to_byte_array())
  f.store_buffer(tt.to_byte_array())
  f.store_buffer(uv.to_byte_array())
  f.store_buffer(uv2.to_byte_array())
  f.store_buffer(ii.to_byte_array())
  total+=v.size()
 print("native cases 144 vertices ",total," AABB differences ",aabb_differences)
 quit()
