extends SceneTree
var checks := 0
var failed := 0
func require(x:bool, label:String) -> void:
 checks+=1
 if not x:
  failed+=1
  push_error(label)
func _initialize() -> void:
 call_deferred("test")
func test() -> void:
 require(ClassDB.class_exists("MathdotForestTree3D"),"native class")
 if failed: quit(1); return
 var heights := [7.,8.,7.,5.,8.,6.,2.]
 var trees:Array[MeshInstance3D]=[]
 for k in range(7):
  var hashes:Dictionary={}
  for v in range(5):
   var t:=ClassDB.instantiate("MathdotForestTree3D") as MeshInstance3D
   root.add_child(t)
   t.set("species",k); t.set("tree_seed",1234+v);t.set("height",heights[k]);t.set("atlas_size",64);t.set("picture_enabled",true)
   require(t.call("bake"),"bake")
   var mesh:=t.mesh as ArrayMesh
   require(mesh.get_surface_count()==(1 if k==5 else 2),"surface count")
   var h:=hash(mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX])
   require(not hashes.has(h),"unique seed")
   hashes[h]=true
   require(t.get_node_or_null("ForestPicture")!=null,"impostor")
   if k!=5: require(mesh._get_surfaces()[1].get("lods",[]).size()==4,"foliage LOD")
   if v==0:
    require(t.call("bake"),"repeat bake")
    require(hash(t.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX])==h,"repeat seed")
   trees.append(t)
 for i in range(15):
  var a:=trees[i].duplicate() as MeshInstance3D
  root.add_child(a); a.scale=Vector3(.9,1.2,1.1);a.rotation.y=PI if i%2 else 0.0
  require(a.mesh==trees[i].mesh,"shared source resource")
  trees.append(a)
 require(trees.size()==50,"50 trees")
 for t in trees: t.call("shake",.5,.1)
 for i in range(120): await process_frame
 for t in trees: require(is_equal_approx(float(t.get("leaf_loss")),.1),"leaf loss")
 print("native checks=",checks," failures=",failed)
 quit(1 if failed else 0)
