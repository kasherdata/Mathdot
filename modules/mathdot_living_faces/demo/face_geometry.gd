extends RefCounted
const REF=preload("res://face_reference.gd")
# Independent reusable face mesh. Ellipse parts share one material via vertex colours.
# Vertex positions for each authored coefficient are absolute Godot blend shapes in relative mode.
static func add_ellipse(verts:PackedVector3Array,cols:PackedColorArray,tri:PackedInt32Array,tags:Array,center:Vector3,r:Vector2,color:Color,tag:String,n:int=32):
 var base=verts.size()
 verts.append(center);cols.append(color);tags.append([tag,Vector2.ZERO])
 for j in n:
  var a=TAU*j/n
  var uv=Vector2(cos(a),sin(a))
  verts.append(center+Vector3(uv.x*r.x,uv.y*r.y,0));cols.append(color);tags.append([tag,uv])
 for j in n:tri.append_array(PackedInt32Array([base,base+1+(j+1)%n,base+1+j]))
static func arrays()->Dictionary:
 var v=PackedVector3Array();var c=PackedColorArray();var i=PackedInt32Array();var t=[]
 add_ellipse(v,c,i,t,Vector3(0,0,0),Vector2(.09,.118),Color("#c49777"),"face")
 add_ellipse(v,c,i,t,Vector3(-.035,.031,.008),Vector2(.022,.011),Color.WHITE,"eye_l")
 add_ellipse(v,c,i,t,Vector3(.035,.031,.008),Vector2(.022,.011),Color.WHITE,"eye_r")
 add_ellipse(v,c,i,t,Vector3(-.035,.031,.012),Vector2(.0075,.0085),Color("#33414b"),"pupil_l")
 add_ellipse(v,c,i,t,Vector3(.035,.031,.012),Vector2(.0075,.0085),Color("#33414b"),"pupil_r")
 add_ellipse(v,c,i,t,Vector3(-.035,.05,.009),Vector2(.024,.003),Color("#4d3227"),"brow_l")
 add_ellipse(v,c,i,t,Vector3(.035,.05,.009),Vector2(.024,.003),Color("#4d3227"),"brow_r")
 add_ellipse(v,c,i,t,Vector3(0,-.005,.009),Vector2(.014,.023),Color("#aa795c"),"nose")
 add_ellipse(v,c,i,t,Vector3(0,-.044,.011),Vector2(.032,.004),Color("#8e4b4a"),"lip")
 add_ellipse(v,c,i,t,Vector3(0,-.044,.014),Vector2(.027,.0005),Color("#361e22"),"mouth")
 var deltas=[]
 for k in 52:
  var d=PackedVector3Array();d.resize(v.size())
  for j in v.size():
   var tag=t[j][0];var uv=t[j][1]; var q=Vector3.ZERO
   if tag=="lip" or tag=="mouth":
    var mouth=tag=="mouth"
    if k==24:q=Vector3(0,uv.y*.023-(.005 if mouth else .004),0)
    elif k==26:q.y=-uv.y*(.0005 if mouth else .004)
    elif k in [31,37]:q.x=-uv.x*.013;q.y=uv.y*.008
    elif k in [43,44]:q.y=.006*absf(uv.x);q.x=uv.x*.003
    elif k in [45,46]:q.x=uv.x*.005
    elif k in [29,30]:q.y=-.004*absf(uv.x)
   if tag.begins_with("eye") or tag.begins_with("pupil"):
    var left=tag.ends_with("_l")
    if k==(8 if left else 9):
     q.y=-uv.y*(.011 if tag.begins_with("eye") else .0085)
    elif tag.begins_with("pupil"):
     if k in ([12,14] if left else [13,15]):q.x=.008 if k in [12,15] else -.008
     if k==(16 if left else 17):q.y=.005
     if k==(10 if left else 11):q.y=-.005
   if tag.begins_with("brow"):
    var left=tag.ends_with("_l")
    if k==(0 if left else 1):q.y=-.008
    if k in [2,(3 if left else 4)]:q.y=.007
   d[j]=q
  deltas.append(d)
 return {"vertices":v,"colors":c,"indices":i,"deltas":deltas}
static func lod_for(indices:PackedInt32Array)->PackedInt32Array:
 var result=PackedInt32Array()
 for start in range(0,indices.size(),96):
  var base=indices[start]
  for j in range(0,32,2):result.append_array(PackedInt32Array([base,base+1+(j+2)%32,base+1+j]))
 return result
static func mesh(data:Dictionary)->ArrayMesh:
 var m=ArrayMesh.new()
 for n in REF.NAMES:m.add_blend_shape(n)
 m.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_RELATIVE
 var base=[];base.resize(Mesh.ARRAY_MAX)
 base[Mesh.ARRAY_VERTEX]=data.vertices;base[Mesh.ARRAY_COLOR]=data.colors;base[Mesh.ARRAY_INDEX]=data.indices
 var shapes=[]
 for v in data.deltas:
  var a=[];a.resize(Mesh.ARRAY_MAX);a[Mesh.ARRAY_VERTEX]=v;shapes.append(a)
 var split=int(data.indices.size()/6)*3
 base[Mesh.ARRAY_INDEX]=data.indices.slice(0,split)
 m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,base,shapes,{2.0:lod_for(base[Mesh.ARRAY_INDEX])})
 base[Mesh.ARRAY_INDEX]=data.indices.slice(split)
 m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,base,shapes,{2.0:lod_for(base[Mesh.ARRAY_INDEX])})
 var mat=StandardMaterial3D.new();mat.vertex_color_use_as_albedo=true;mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED;mat.cull_mode=BaseMaterial3D.CULL_DISABLED
 m.surface_set_material(0,mat);m.surface_set_material(1,mat)
 return m
static func evaluated(data:Dictionary,weights:PackedFloat32Array)->PackedVector3Array:
 var v:PackedVector3Array=data.vertices.duplicate()
 for k in weights.size():
  if weights[k]==0:continue
  for j in v.size():v[j]+=data.deltas[k][j]*weights[k]
 return v
