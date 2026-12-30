extends SceneTree
func _initialize():
 call_deferred("run")
func report_node(n:Node, out: Dictionary):
 if n is OccluderInstance3D:
  var o=n.occluder
  var vv=[]
  for v in o.get_vertices(): vv.append([v.x,v.y,v.z])
  out["occluder"]={"vertices":vv,"indices":Array(o.get_indices())}
 if n is MeshInstance3D:
  var m=n.mesh
  var surfaces=[]
  for i in m.get_surface_count():
   var a=m.surface_get_arrays(i)
   var mat=m.surface_get_material(i)
   var v=[]
   for q in a[Mesh.ARRAY_VERTEX]: v.append([q.x,q.y,q.z])
   surfaces.append({"primitive":m.surface_get_primitive_type(i),"indices":Array(a[Mesh.ARRAY_INDEX]),"vertices":v,"material":mat.get_class() if mat else "none","transparency":mat.transparency if mat is BaseMaterial3D else -1})
  out["surfaces"]=surfaces
 for c in n.get_children(): report_node(c,out)
func run():
 var r={}
 for name in ["tri","lines","points","strip","tri_mask","tri_blend"]:
  var scene=load("res://"+name+".gltf")
  if scene == null:
   r[name]={"error":"load"}
   continue
  var n=scene.instantiate()
  var out={}
  report_node(n,out)
  r[name]=out
  n.free()
 print(JSON.stringify(r))
 quit()
