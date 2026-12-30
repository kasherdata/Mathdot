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
 for v in a[Mesh.ARRAY_VERTEX]: V.append(v3(v))
 for n in a[Mesh.ARRAY_NORMAL]: N.append(v3(n))
 for uv in a[Mesh.ARRAY_TEX_UV]: UV.append(v2(uv))
 return {"V":V,"N":N,"T":Array(a[Mesh.ARRAY_TANGENT]),"UV":UV,"I":Array(a[Mesh.ARRAY_INDEX])}
func run():
 var rows={}
 for rings in [1,2,3,4,5,6,7,8,15,16,31,32]:
  for radial in [8,24]:
   for height in [.25,1.0,3.0]:
    var mesh=SphereMesh.new()
    mesh.radius=1
    mesh.height=height
    mesh.rings=rings
    mesh.radial_segments=radial
    mesh.is_hemisphere=true
    var key="hemi_%d_%d_%s"%[rings,radial,str(height)]
    rows[key]={"height":height,"radius":1.0,"rings":rings,"radial":radial,"mesh":dump(mesh),"kind":"hemi"}
 for rings in [1,2,3,4,15,16]:
  for height in [.5,2.0,6.0]:
   var mesh=SphereMesh.new()
   mesh.radius=1
   mesh.height=height
   mesh.rings=rings
   mesh.radial_segments=8
   rows["full_%d_%s"%[rings,str(height)]]={"height":height,"radius":1.0,"rings":rings,"radial":8,"mesh":dump(mesh),"kind":"full"}
 for radial in [8,24]:
  var mesh=CylinderMesh.new()
  mesh.top_radius=.7
  mesh.bottom_radius=1
  mesh.height=1
  mesh.radial_segments=radial
  mesh.rings=2
  rows["cylinder_%d"%radial]={"height":1.0,"radius":1.0,"radial":radial,"mesh":dump(mesh),"kind":"cylinder"}
 print(JSON.stringify(rows))
 quit()
