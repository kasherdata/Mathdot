extends SceneTree
func from_bits(v: String) -> float:
 var bytes:=PackedByteArray()
 bytes.resize(4)
 bytes.encode_u32(0,int(v))
 return bytes.decode_float(0)
func _initialize() -> void:
 var f:=FileAccess.open("res://cases.txt",FileAccess.READ)
 var result: Dictionary={}
 var examples: Dictionary={}
 while not f.eof_reached():
  var h:=f.get_line().split(" ",false)
  if h.size()<3:continue
  var family:=h[0]
  var n:=int(h[1])
  var m:=int(h[2])
  var p:=PackedVector2Array()
  for i in range(n):
   p.append(Vector2(from_bits(h[3+i*2]),from_bits(h[4+i*2])))
  var s: Dictionary=result.get(family,{"n":0,"fp":0,"fn":0,"offedge_fp":0,"offedge_fn":0})
  for j in range(m):
   var r:=f.get_line().split(" ",false)
   var q:=Vector2(from_bits(r[0]),from_bits(r[1]))
   var ref:=bool(int(r[2]))
   var got:=Geometry2D.is_point_in_polygon(q,p)
   s.n+=1
   if got&&!ref:
    s.fp+=1
    if j%4==3:s.offedge_fp+=1
   if !got&&ref:
    s.fn+=1
    if j%4==3:s.offedge_fn+=1
   if got!=ref&&j%4==3&&not examples.has(family):
    var pts: Array=[]
    for v in p:pts.append([v.x,v.y])
    examples[family]={"p":pts,"q":[q.x,q.y],"ref":ref,"got":got}
  result[family]=s
 print(JSON.stringify({"version":Engine.get_version_info(),"stats":result,"random_query_examples":examples}))
 quit(0)
