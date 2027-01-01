extends Node3D
var trees: Array[MeshInstance3D] = []
var camera: Camera3D
var elapsed := 0.0
func _ready() -> void:
 if not ClassDB.class_exists("MathdotForestTree3D"):
  push_error("Build Mathdot with modules/mathdot_forests enabled.")
  get_tree().quit(2)
  return
 var ground := MeshInstance3D.new()
 var plane := PlaneMesh.new()
 plane.size = Vector2(220,220)
 ground.mesh = plane
 var soil := StandardMaterial3D.new()
 soil.albedo_color = Color(.28,.32,.18)
 ground.material_override = soil
 add_child(ground)
 var sun := DirectionalLight3D.new()
 sun.rotation_degrees = Vector3(-48,-35,0)
 sun.shadow_enabled = true
 add_child(sun)
 var world := WorldEnvironment.new()
 var env := Environment.new()
 env.background_mode = Environment.BG_COLOR
 env.background_color = Color(.52,.71,.86)
 env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
 env.ambient_light_color = Color(.77,.85,.95)
 env.ambient_light_energy = .55
 world.environment = env
 add_child(world)
 var heights := [7.,8.,7.,5.,8.,6.,2.]
 for j in range(5):
  for k in range(7):
   var tree := ClassDB.instantiate("MathdotForestTree3D") as MeshInstance3D
   add_child(tree)
   tree.position = Vector3((k-3)*8,0,j*11)
   tree.set("species",k)
   tree.set("tree_seed",1234+j)
   tree.set("height",heights[k])
   tree.set("atlas_size",96)
   tree.set("picture_enabled",true)
   if not tree.call("bake"):
    push_error(str(tree.call("get_last_error")))
    get_tree().quit(3)
    return
   trees.append(tree)
 # Fifteen more instances reuse the baked meshes and cards, varied rotation and scale.
 for j in range(15):
  var src := trees[j]
  var t := src.duplicate() as MeshInstance3D
  add_child(t)
  t.position=Vector3((j%7-3)*8,0,-11-floor(j/7.0)*11)
  t.rotation.y = j*.71
  t.scale=Vector3(1+j*.01,.9+j*.015,1-j*.008)
  trees.append(t)
 camera=Camera3D.new()
 add_child(camera)
 camera.current=true
 camera.position=Vector3(0,9,12)
 camera.look_at(Vector3(0,3,0))
func _process(dt:float) -> void:
 if not is_instance_valid(camera): return
 elapsed += dt
 camera.position=Vector3(24*sin(elapsed*.12),9+min(elapsed*1.3,12),12+min(elapsed*6,120))
 camera.look_at(Vector3(0,3,0))
 if elapsed > 2 and elapsed-dt <= 2:
  for i in range(5):
   trees[i].call("shake",.8,.2)
