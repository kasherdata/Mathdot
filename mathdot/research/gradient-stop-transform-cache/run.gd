extends SceneTree
func bits(x:float)->int:
 var b:=PackedByteArray()
 b.resize(4)
 b.encode_float(0,x)
 return b.decode_u32(0)
func c_bits(c:Color)->String:
 return "%d %d %d %d" % [bits(c.r),bits(c.g),bits(c.b),bits(c.a)]
func _initialize()->void:
 var rows:Variant=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
 var out:=FileAccess.open("res://native_cases.txt",FileAccess.WRITE)
 var count:=0
 for row in rows:
  for mode in range(3):
   for space in range(3):
    var g:=Gradient.new()
    g.offsets=PackedFloat32Array(row.xs)
    var colors:=PackedColorArray()
    for c in row.colors:colors.append(Color(c[0],c[1],c[2],c[3]))
    g.colors=colors
    g.interpolation_mode=mode
    g.interpolation_color_space=space
    g.sample(0.123)
    var xs:=g.offsets
    var cs:=g.colors
    out.store_line("%s %d %d %d %d" % [row.fam,mode,space,xs.size(),row.q.size()+3])
    for i in range(xs.size()):out.store_line("%d %s" % [bits(xs[i]),c_bits(cs[i])])
    var qs:Array=row.q.duplicate()
    qs.append(INF)
    qs.append(-INF)
    qs.append(NAN)
    for q in qs:
     # exact represented offset as passed to native float method
     var q32:=from_bits(bits(q))
     var c:=g.sample(q32)
     out.store_line("%d %s %d %d %d %d" % [bits(q32),c_bits(c),c.r8,c.g8,c.b8,c.a8])
     count+=1
 out.close()
 print(JSON.stringify({"version":Engine.get_version_info(),"rows":count}))
 quit(0)
func from_bits(x:int)->float:
 var b:=PackedByteArray()
 b.resize(4)
 b.encode_u32(0,x)
 return b.decode_float(0)
