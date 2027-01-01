extends RefCounted
# Original articulated clothed mannequin; no production assets. Same skeleton, exact geometry captured.
const F=preload("res://fixture.gd")
const G=preload("res://gait_reference.gd")
static func decorate(lib:AnimationLibrary)->void:
 for name_value in lib.get_animation_list():
  var animation:=lib.get_animation(name_value)
  var is_idle:=name_value=="idle" or String(name_value).begins_with("stop_")
  var is_attack:=name_value in ["attack","hit"]
  if is_attack:continue
  # The stress-test gait deliberately crouches deeply. Author a more extended
  # separate demo clip, retaining the original ankle target and exact two links.
  var root_track:=animation.find_track(NodePath("Skeleton:pelvis"),Animation.TYPE_POSITION_3D)
  var raise_height:=0.14 if is_idle else 0.095
  if root_track>=0:
   for key in animation.track_get_key_count(root_track):
    var p:Vector3=animation.track_get_key_value(root_track,key)
    p.y+=raise_height
    animation.track_set_key_value(root_track,key,p)
  for side in 2:
   var hip:=7+3*side
   var ids:=PackedInt32Array()
   for b in [hip,hip+1,hip+2]:ids.append(animation.find_track(NodePath("Skeleton:"+F.NAMES[b]),Animation.TYPE_ROTATION_3D))
   if ids.has(-1):continue
   for key in animation.track_get_key_count(ids[0]):
    var h:Quaternion=animation.track_get_key_value(ids[0],key)
    var k:Quaternion=animation.track_get_key_value(ids[1],key)
    var a:Vector3=F.REST[hip]
    var upper_segment:Vector3=F.REST[hip+1]
    var lower_segment:Vector3=F.REST[hip+2]
    var target:=a+h*upper_segment+(h*k)*lower_segment-Vector3.UP*raise_height
    var result:=G.find_knee(a,target,Vector3.FORWARD,upper_segment.length(),lower_segment.length())
    var hq:=Quaternion(upper_segment.normalized(),(Vector3(result.knee)-a).normalized())
    var kq:=Quaternion(lower_segment.normalized(),(hq.inverse()*(Vector3(result.foot)-Vector3(result.knee))).normalized())
    animation.track_set_key_value(ids[0],key,hq)
    animation.track_set_key_value(ids[1],key,kq)
    animation.track_set_key_value(ids[2],key,(hq*kq).inverse())
  for track in animation.get_track_count():
   if animation.track_get_type(track)!=Animation.TYPE_ROTATION_3D:continue
   var bone_path:=String(animation.track_get_path(track))
   if bone_path not in ["Skeleton:upper_l","Skeleton:upper_r","Skeleton:lower_l","Skeleton:lower_r"]:continue
   var side:=0 if bone_path.ends_with("_l") else 1
   var upper:=bone_path.contains("upper")
   for key in animation.track_get_key_count(track):
    var phase:=animation.track_get_key_time(track,key)/animation.length*TAU
    var swing:=0.0 if is_idle else (0.22 if name_value=="walk" else 0.38)*-cos(phase+PI*side)
    var q:=Quaternion(Vector3.RIGHT,swing)*Quaternion(Vector3.BACK,1.42 if side==0 else -1.42) if upper else Quaternion(Vector3.UP,-0.17 if side==0 else 0.17)
    animation.track_set_key_value(track,key,q)
static func mesh(sk:Skeleton3D)->ArrayMesh:
 var mesh:=ArrayMesh.new()
 # Size and local center: limbs span their actual rest joints (rather than detached centered blocks).
 var shapes=[
  [Vector3(.32,.23,.22),Vector3(0,.04,0)], [Vector3(.37,.38,.23),Vector3(0,.11,0)], [Vector3(.19,.23,.20),Vector3(0,.06,0)],
  [Vector3(.31,.14,.15),Vector3(-.13,0,0)],[Vector3(.29,.12,.13),Vector3(-.12,0,0)],
  [Vector3(.31,.14,.15),Vector3(.13,0,0)],[Vector3(.29,.12,.13),Vector3(.12,0,0)],
  [Vector3(.16,.43,.18),Vector3(0,-.20,0)],[Vector3(.135,.39,.15),Vector3(0,-.18,0)],[Vector3(.15,.13,.28),Vector3(0,-.095,-.055)],
  [Vector3(.16,.43,.18),Vector3(0,-.20,0)],[Vector3(.135,.39,.15),Vector3(0,-.18,0)],[Vector3(.15,.13,.28),Vector3(0,-.095,-.055)]]
 for group in 2:
  var tool:=SurfaceTool.new();tool.begin(Mesh.PRIMITIVE_TRIANGLES)
  var mat:=StandardMaterial3D.new();mat.albedo_color=Color(.24,.40,.50) if group==0 else Color(.47,.31,.19)
  for b in F.NAMES.size():
   var accessory:=b in [2,4,6,9,12]
   if int(accessory)!=group:continue
   var box:=BoxMesh.new();box.size=shapes[b][0];var arrays:=box.get_mesh_arrays()
   var rest:=sk.get_bone_global_rest(b)
   for idx in arrays[Mesh.ARRAY_INDEX]:
    tool.set_normal(rest.basis*arrays[Mesh.ARRAY_NORMAL][idx])
    tool.set_bones(PackedInt32Array([b,0,0,0]));tool.set_weights(PackedFloat32Array([1,0,0,0]))
    tool.add_vertex(rest*(arrays[Mesh.ARRAY_VERTEX][idx]+shapes[b][1]))
  tool.index()
  var a:=tool.commit_to_arrays()
  # Cuboid geometry is already minimal; no lower LOD necessary in this optional view.
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
  mesh.surface_set_material(group,mat)
 return mesh
