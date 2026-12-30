extends SceneTree
var world:Node3D
func _initialize():
 call_deferred("run")
func tri(x:float):
 return PackedVector3Array([Vector3(x-1,0,-1),Vector3(x+1,0,-1),Vector3(x,0,1)])
func add_tri(mesh:Mesh,x:float):
 if mesh is ImmediateMesh:
  mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
  for v in tri(x): mesh.surface_add_vertex(v)
  mesh.surface_end()
 else:
  var a=[]
  a.resize(Mesh.ARRAY_MAX)
  a[Mesh.ARRAY_VERTEX]=tri(x)
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
func vp(arr):
 var o=[]
 for v in arr: o.append([v.x,v.y,v.z])
 return o
func snap(mesh:Mesh):
 var out={"surfaces":[],"faces":vp(mesh.get_faces())}
 for i in range(mesh.get_surface_count()):
  var a=mesh.surface_get_arrays(i)
  out.surfaces.append(vp(a[Mesh.ARRAY_VERTEX]))
 var shape=mesh.create_trimesh_shape()
 out["fresh_shape_faces"]=[] if shape==null else vp(shape.get_faces())
 var body=StaticBody3D.new()
 if shape:
  shape.backface_collision=true
  var cs=CollisionShape3D.new()
  cs.shape=shape
  body.add_child(cs)
 world.add_child(body)
 await physics_frame
 await physics_frame
 await process_frame
 var hits={}
 for x in [0,10,20]:
  var q=PhysicsRayQueryParameters3D.create(Vector3(x,2,0),Vector3(x,-2,0))
  var ray=world.get_world_3d().direct_space_state.intersect_ray(q)
  hits[str(x)]=not ray.is_empty()
 out["hits"]=hits
 body.free()
 await physics_frame
 return out
func run():
 world=Node3D.new()
 root.add_child(world)
 var data={}
 for kind in ["immediate","array"]:
  for act in ["clear","rebuild","append","double_rebuild","no_change"]:
   for warm in [false,true]:
    var mesh:Mesh=ImmediateMesh.new() if kind=="immediate" else ArrayMesh.new()
    add_tri(mesh,0)
    if warm: mesh.get_faces()
    if act=="clear":
     mesh.clear_surfaces()
    elif act=="rebuild":
     mesh.clear_surfaces()
     add_tri(mesh,10)
    elif act=="append":
     add_tri(mesh,10)
    elif act=="double_rebuild":
     mesh.clear_surfaces()
     add_tri(mesh,10)
     if warm: mesh.get_faces()
     mesh.clear_surfaces()
     add_tri(mesh,20)
    data[kind+"_"+act+"_"+("warm" if warm else "cold")]=await snap(mesh)
 for warm in [false,true]:
  var mesh=ArrayMesh.new()
  add_tri(mesh,0)
  add_tri(mesh,10)
  if warm: mesh.get_faces()
  mesh.surface_remove(0)
  data["array_remove_"+("warm" if warm else "cold")]=await snap(mesh)
 print(JSON.stringify({"physics_engine":ProjectSettings.get_setting("physics/3d/physics_engine"),"cases":data}))
 quit()
