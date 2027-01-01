# Stock Godot replay: exact native-core exported geometry, not native class.
extends SceneTree
var checks := 0
var failed := 0
func req(b:bool, s:String) -> void:
 checks+=1
 if not b: failed+=1; push_error(s)
func v3(f:FileAccess)->Vector3:
 return Vector3(f.get_float(),f.get_float(),f.get_float())
func _initialize()->void:
 call_deferred("run")
func run()->void:
 var path:=OS.get_cmdline_user_args()[0]
 var meshes:Array[ArrayMesh]=[]
 var cards:Array[ArrayMesh]=[]
 var elapsed:=Time.get_ticks_usec()
 for k in range(7):
  var f:=FileAccess.open(path+"/tree"+str(k)+".bin",FileAccess.READ)
  var total:=f.get_32()
  var center:=v3(f)
  var radius:=f.get_float()
  var data: Array=[]
  for j in range(2): data.append([PackedVector3Array(),PackedVector3Array(),PackedColorArray(),PackedVector2Array(),PackedInt32Array(),PackedInt32Array(),PackedInt32Array()])
  for i in range(total):
   var leaf:=f.get_8()
   var lod:=f.get_8()
   var d:Array=data[leaf]
   var p:=PackedVector3Array()
   var n:=PackedVector3Array()
   var c:=PackedColorArray()
   var uv:=PackedVector2Array()
   var anchor:=PackedVector3Array()
   for j in range(3):
    p.push_back(v3(f));n.push_back(v3(f))
    var col:=v3(f)
    c.push_back(Color(col.x,col.y,col.z,f.get_float()))
    uv.push_back(Vector2(f.get_float(),0))
    anchor.push_back(v3(f))
   var base:int=d[0].size()
   d[0].append_array(p);d[1].append_array(n);d[2].append_array(c);d[3].append_array(uv)
   for j in range(3): d[4].push_back(base+j)
   for l in [1,2]:
    if not leaf:
     for j in range(3): d[4+l].push_back(base+j)
    elif lod>=l:
     var at:int=d[0].size()
     for j in range(3):
      d[0].push_back(anchor[j]+(p[j]-anchor[j])*(sqrt(2.0) if l==1 else 2.0))
      d[1].push_back(n[j]);d[2].push_back(c[j]);d[3].push_back(uv[j]);d[4+l].push_back(at+j)
   data[leaf]=d
  var mesh:=ArrayMesh.new()
  for d in data:
   if d[0].is_empty():continue
   var arr:Array=[];arr.resize(Mesh.ARRAY_MAX)
   arr[Mesh.ARRAY_VERTEX]=d[0];arr[Mesh.ARRAY_NORMAL]=d[1];arr[Mesh.ARRAY_COLOR]=d[2];arr[Mesh.ARRAY_TEX_UV]=d[3];arr[Mesh.ARRAY_INDEX]=d[4]
   var lods:Dictionary={}
   if d[5].size()<d[4].size():lods[.08]=d[5]
   if d[6].size()<d[5].size():lods[.18]=d[6]
   mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],lods)
   var m:=StandardMaterial3D.new();m.vertex_color_use_as_albedo=true
   mesh.surface_set_material(mesh.get_surface_count()-1,m)
  req(mesh.get_surface_count()==(1 if k==5 else 2),"surfaces")
  if k!=5: req(mesh._get_surfaces()[1].get("lods",[]).size()==4,"two indexed LODs")
  var w:=f.get_32();var h:=f.get_32()
  var rgba:=f.get_buffer(w*h*4);var normal:=f.get_buffer(w*h*4)
  req(rgba.size()==w*h*4 and normal.size()==w*h*4,"atlas bytes")
  req(f.get_position()==f.get_length(),"exact consumption")
  var im:=Image.create_from_data(w,h,false,Image.FORMAT_RGBA8,rgba)
  var nm:=Image.create_from_data(w,h,false,Image.FORMAT_RGBA8,normal)
  var mt:=StandardMaterial3D.new();mt.albedo_texture=ImageTexture.create_from_image(im);mt.normal_texture=ImageTexture.create_from_image(nm)
  var quad:=QuadMesh.new();quad.size=Vector2.ONE*radius*2
  var card:=ArrayMesh.new()
  card.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,quad.get_mesh_arrays())
  card.surface_set_material(0,mt)
  meshes.append(mesh);cards.append(card)
 print("actual stock resource imports took ms=", (Time.get_ticks_usec()-elapsed)/1000.0)
 var nodes:Array[MeshInstance3D]=[]
 for i in range(50):
  var a:=MeshInstance3D.new();a.mesh=meshes[i%7];a.position=Vector3((i%10)*8,0,(i/10)*8)
  a.scale=Vector3(.9+i*.003,1.2,1.1);a.rotation.y=PI if i%2 else 0.0
  root.add_child(a);nodes.append(a);a.visibility_range_end=55
  var b:=MeshInstance3D.new();b.mesh=cards[i%7];b.visibility_range_begin=45;a.add_child(b)
  req(a.mesh==meshes[i%7] and b.mesh==cards[i%7],"shared mesh and card")
  req(abs(a.global_basis.determinant())>.1,"scaled basis")
 var start:=Time.get_ticks_usec()
 for i in range(120): await process_frame
 print("stock actual nodes=50, card children=50, 120 headless frame mean ms=", (Time.get_ticks_usec()-start)/120000.0)
 print("stock checks=",checks," failures=",failed)
 quit(1 if failed else 0)
