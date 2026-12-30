extends SceneTree
func _initialize():
 call_deferred("run")
func v3(v:Vector3): return [v.x,v.y,v.z]
func v2(v:Vector2): return [v.x,v.y]
func dump(mesh:Mesh):
 var a=mesh.surface_get_arrays(0)
 var V=[]
 var N=[]
 var UV=[]
 var UV2=[]
 for v in a[Mesh.ARRAY_VERTEX]: V.append(v3(v))
 for n in a[Mesh.ARRAY_NORMAL]: N.append(v3(n))
 for uv in a[Mesh.ARRAY_TEX_UV]: UV.append(v2(uv))
 for uv in a[Mesh.ARRAY_TEX_UV2]: UV2.append(v2(uv))
 return {"V":V,"N":N,"T":Array(a[Mesh.ARRAY_TANGENT]),"UV":UV,"UV2":UV2,"I":Array(a[Mesh.ARRAY_INDEX])}
func candidate(mesh:Mesh):
 var a=mesh.surface_get_arrays(0)
 var V:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
 var N:PackedVector3Array=a[Mesh.ARRAY_NORMAL]
 var T:PackedFloat32Array=a[Mesh.ARRAY_TANGENT]
 var UV:PackedVector2Array=a[Mesh.ARRAY_TEX_UV]
 var UV2:PackedVector2Array=a[Mesh.ARRAY_TEX_UV2]
 var I:PackedInt32Array=a[Mesh.ARRAY_INDEX]
 var cap={}
 var side={}
 var tri_cap=[]
 for i in range(0,I.size(),3):
  var is_cap=true
  for j in range(3): is_cap=is_cap and abs(V[I[i+j]].y)<1e-6
  tri_cap.append(is_cap)
  for j in range(3):
   if is_cap: cap[I[i+j]]=true
   else: side[I[i+j]]=true
 var new_map={}
 for idx in cap:
  if side.has(idx):
   var ni=V.size()
   new_map[idx]=ni
   V.append(V[idx])
   N.append(Vector3.DOWN)
   N[idx]=Vector3(V[idx].x,0,V[idx].z).normalized()
   UV.append(UV[idx])
   UV2.append(UV2[idx])
   for k in range(4): T.append(T[4*idx+k])
 for i in range(0,I.size(),3):
  if tri_cap[int(float(i)/3.0)]:
   for k in range(3):
    if new_map.has(I[i+k]): I[i+k]=new_map[I[i+k]]
 a[Mesh.ARRAY_VERTEX]=V
 a[Mesh.ARRAY_NORMAL]=N
 a[Mesh.ARRAY_TANGENT]=T
 a[Mesh.ARRAY_TEX_UV]=UV
 a[Mesh.ARRAY_TEX_UV2]=UV2
 a[Mesh.ARRAY_INDEX]=I
 var out=ArrayMesh.new()
 out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
 return out
func run():
 var rows={}
 for rings in [1,2,15,16]:
  for radial in [8,24]:
   for height in [.25,1.0,3.0]:
    var mesh=SphereMesh.new()
    mesh.radius=1
    mesh.height=height
    mesh.rings=rings
    mesh.radial_segments=radial
    mesh.is_hemisphere=true
    mesh.add_uv2=true
    var fixed=candidate(mesh)
    var key="%d_%d_%s"%[rings,radial,str(height)]
    rows["base_"+key]={"height":height,"radius":1.0,"rings":rings,"radial":radial,"mesh":dump(mesh),"kind":"hemi"}
    rows["split_"+key]={"height":height,"radius":1.0,"rings":rings,"radial":radial,"mesh":dump(fixed),"kind":"hemi"}
 print(JSON.stringify(rows))
 quit()
