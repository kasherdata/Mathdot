extends SceneTree
func from_bits(v: String) -> float:
 var bytes := PackedByteArray()
 bytes.resize(4)
 bytes.encode_u32(0, int(v))
 return bytes.decode_float(0)
func _initialize() -> void:
 var file := FileAccess.open("res://cases.csv",FileAccess.READ)
 if file == null:
  push_error("cases missing")
  quit(2)
  return
 var stats := {}
 var controls := []
 while not file.eof_reached():
  var r := file.get_csv_line()
  if r.size() != 8:
   continue
  var a := Vector3(from_bits(r[1]),from_bits(r[2]),from_bits(r[3]))
  var b := Vector3(from_bits(r[4]),from_bits(r[5]),from_bits(r[6]))
  var v := a.angle_to(b)
  if r[0]=="control":
   var bytes := PackedByteArray()
   bytes.resize(4)
   bytes.encode_float(0,v)
   controls.append({"result_bits":bytes.decode_u32(0),"finite":is_finite(v),"nan":is_nan(v)})
   continue
  var ref := from_bits(r[7])
  var s: Dictionary=stats.get(r[0],{"n":0,"invalid":0,"wrong":0,"nonbit":0,"max_abs":0.0})
  s.n+=1
  if not is_finite(v):
   s.invalid+=1
  else:
   var err := absf(v-ref)
   s.max_abs=maxf(s.max_abs,err)
   if err>2e-6:
    s.wrong+=1
   if v!=ref:
    s.nonbit+=1
  stats[r[0]]=s
 print(JSON.stringify({"version":Engine.get_version_info(),"stats":stats,"controls":controls}))
 quit(0)
