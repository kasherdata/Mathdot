extends SceneTree
func from_bits(v: String)->float:
 var b:=PackedByteArray()
 b.resize(4)
 b.encode_u32(0,int(v))
 return b.decode_float(0)
func _initialize()->void:
 var f:=FileAccess.open("res://cases.txt",FileAccess.READ)
 var s:Dictionary={}
 while not f.eof_reached():
  var r:=f.get_line().split(" ",false)
  if r.size()!=10:continue
  var a:=Vector3(from_bits(r[1]),from_bits(r[2]),from_bits(r[3]))
  var b:=Vector3(from_bits(r[4]),from_bits(r[5]),from_bits(r[6]))
  var t:=from_bits(r[7])
  var ok:=bool(int(r[8]))
  var c:=from_bits(r[9])
  var d:=a.distance_to(b)
  var q:=a.distance_squared_to(b)
  var lt:=d<t
  var ge:=d>=t
  var cutoff_value:float=c
  if not ok:
   if is_nan(t):cutoff_value=NAN
   elif t<=0.0:cutoff_value=-1.0
   else:cutoff_value=from_bits("2139095039")
  var candidate_lt:=q<=cutoff_value
  var candidate_ge:=q>cutoff_value
  var z:Dictionary=s.get(r[0],{"n":0,"eligible":0,"lt_mismatch":0,"ge_mismatch":0})
  z.n+=1
  z.eligible+=int(ok)
  z.lt_mismatch+=int(candidate_lt!=lt)
  z.ge_mismatch+=int(candidate_ge!=ge)
  s[r[0]]=z
 var ag:=NavigationAgent3D.new()
 var initial:=ag.path_desired_distance
 ag.path_desired_distance=initial+0.000001
 var no_op:=ag.path_desired_distance
 ag.path_desired_distance=2.0
 var changed:=ag.path_desired_distance
 ag.free()
 print(JSON.stringify({"version":Engine.get_version_info(),"stats":s,"setter":[initial,no_op,changed]}))
 quit(0)
