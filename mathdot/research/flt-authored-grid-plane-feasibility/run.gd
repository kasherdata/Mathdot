extends SceneTree
func key(v: Vector3) -> String:
 var b := PackedByteArray()
 b.resize(12)
 b.encode_float(0, 0.0 if v.x==0.0 else v.x)
 b.encode_float(4, 0.0 if v.y==0.0 else v.y)
 b.encode_float(8, 0.0 if v.z==0.0 else v.z)
 return "%d,%d,%d" % [b.decode_u32(0),b.decode_u32(4),b.decode_u32(8)]
func oracle_key(r: PackedStringArray) -> String:
 var a:=int(r[1])
 var b:=int(r[2])
 var c:=int(r[3])
 if a==2147483648: a=0
 if b==2147483648: b=0
 if c==2147483648: c=0
 return "%d,%d,%d" % [a,b,c]
func _initialize() -> void:
 var f:=FileAccess.open("res://planes.txt",FileAccess.READ)
 var o:=FileAccess.open("res://oracle.txt",FileAccess.READ)
 var res: Dictionary={}
 while not f.eof_reached():
  var line:=f.get_line().split(" ",false)
  if line.size()!=2:
   continue
  var fam:=line[0]
  var n:=int(line[1])
  var p: Array[Plane]=[]
  for i in range(n):
   var r:=f.get_line().split(" ",false)
   p.append(Plane(Vector3(float(r[0])/1024.0,float(r[1])/1024.0,float(r[2])/1024.0),float(r[3])/1024.0))
  var expected: Dictionary={}
  var want:=0
  for i in range(int(n*(n-1)*(n-2)/6)):
   var r:=o.get_line().split(" ",false)
   if int(r[0])==2:
    want+=1
    var k:=oracle_key(r)
    expected[k]=expected.get(k,0)+1
  var got:=Geometry3D.compute_convex_mesh_points(p)
  var actual: Dictionary={}
  for v in got:
   var k:=key(v)
   actual[k]=actual.get(k,0)+1
  var common:=0
  for k in actual:
   common+=mini(int(actual[k]),int(expected.get(k,0)))
  var s: Dictionary=res.get(fam,{"sets":0,"want":0,"got":0,"count_disagree":0,"multiset_common":0})
  s.sets+=1
  s.want+=want
  s.got+=got.size()
  s.count_disagree+=int(want!=got.size())
  s.multiset_common+=common
  res[fam]=s
 print(JSON.stringify({"version":Engine.get_version_info(),"results":res}))
 quit(0)
