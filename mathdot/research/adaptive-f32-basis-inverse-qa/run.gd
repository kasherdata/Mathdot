extends SceneTree
func from_bits(v: String) -> float:
 var bytes:=PackedByteArray()
 bytes.resize(4)
 bytes.encode_u32(0,int(v))
 return bytes.decode_float(0)
func row(b: Basis) -> Array:
 return [b.x.x,b.y.x,b.z.x,b.x.y,b.y.y,b.z.y,b.x.z,b.y.z,b.z.z]
func _initialize() -> void:
 var f:=FileAccess.open("res://cases.txt",FileAccess.READ)
 var results: Dictionary={}
 while not f.eof_reached():
  var r:=f.get_line().split(" ",false)
  if r.size()!=20:continue
  var a:Array=[]
  for i in range(1,10):a.append(from_bits(r[i]))
  var b:=Basis(Vector3(a[0],a[3],a[6]),Vector3(a[1],a[4],a[7]),Vector3(a[2],a[5],a[8]))
  var inv:=b.inverse()
  var got:=row(inv)
  var status:=int(r[10])
  var ref:Array=[]
  for i in range(11,20):ref.append(from_bits(r[i]))
  var s:Dictionary=results.get(r[0],{"n":0,"singular":0,"overflow_output":0,"unsupported_finite":0,"invalid":0,"wrong":0,"nonbit":0,"max_rel":0.0})
  s.n+=1
  s.singular+=int(status==0)
  s.overflow_output+=int(status==2)
  if status!=1:
   s.unsupported_finite+=int(inv.is_finite())
  elif not inv.is_finite():s.invalid+=1
  else:
   var er:float=0
   var den:float=0
   var diff:=false
   for i in range(9):
    er=maxf(er,absf(got[i]-ref[i]))
    den=maxf(den,absf(ref[i]))
    diff=diff or got[i]!=ref[i]
   er/=maxf(den,1e-300)
   s.wrong+=int(er>1e-5)
   s.nonbit+=int(diff)
   s.max_rel=maxf(s.max_rel,er)
  results[r[0]]=s
 print(JSON.stringify({"version":Engine.get_version_info(),"stats":results}))
 quit(0)
