extends SceneTree
func f32(x:float)->float:
 var b:=PackedFloat32Array([x])
 return b[0]
func offset(x:int,y:int,w:int,h:int,mode:int,repeat:int,a:Vector2,b:Vector2)->float:
 var p:=Vector2(float(x)/(w-1),float(y)/(h-1))
 var o:float=0.0
 if mode==0:
  var c:=Geometry2D.get_closest_point_to_segment_uncapped(p,a,b)
  o=f32((c-a).length()/(b-a).length())
  if (c-a).dot(b-a)<0.0:o=-o
 elif mode==1:o=f32((p-a).length()/(b-a).length())
 elif mode==2:
  var d:=p-a
  var e:=b-a
  o=f32(maxf(absf(d.x),absf(d.y))/maxf(absf(e.x),absf(e.y)))
 else:o=f32(fposmod((b-a).angle_to(p-a),TAU)/TAU)
 if repeat==0:o=clampf(o,0.0,1.0)
 elif repeat==1:
  o=f32(fmod(o,1.0))
  if o<0:o=f32(1.0+o)
 else:
  o=f32(fmod(absf(o),2.0))
  if o>1:o=f32(2.0-o)
 return o
func bits(x:float)->int:
 var b:=PackedByteArray()
 b.resize(4)
 b.encode_float(0,x)
 return b.decode_u32(0)
func c_bits(c:Color)->String:
 return "%d %d %d %d" % [bits(c.r),bits(c.g),bits(c.b),bits(c.a)]
func _initialize()->void:
 call_deferred("_go")
func _go()->void:
 var s:Dictionary={}
 var out:=FileAccess.open("res://native_texture_cases.txt",FileAccess.WRITE)
 for mode in range(3):
  for space in range(3):
   var g:=Gradient.new()
   g.offsets=PackedFloat32Array([0,.3,.7,1])
   g.colors=PackedColorArray([Color(.2,.1,.8,.3),Color(1,.1,.1,.7),Color(.15,.8,.2,.5),Color(.9,.7,.1,1)])
   g.interpolation_mode=mode
   g.interpolation_color_space=space
   for shape in range(4):
    var repeat:int=(shape+space)%3
    for hdr in [false,true]:
     var t:=GradientTexture2D.new()
     t.width=64
     t.height=32
     t.use_hdr=hdr
     t.gradient=g
     t.fill=shape
     t.repeat=repeat
     t.fill_from=Vector2(.17,.22)
     t.fill_to=Vector2(.83,.68)
     await process_frame
     await process_frame
     var im:=t.get_image()
     if im==null:
      print("NO_IMAGE_HEADLESS")
      quit(2)
      return
     var key:String="%d:%d:%d:%s" % [mode,space,shape,str(hdr)]
     var stats:Dictionary={"n":0,"nonbit":0,"byte_mismatch":0,"max":0.0}
     out.store_line("texture %d %d %d %d" % [mode,space,g.offsets.size(),64*32])
     for i in range(g.offsets.size()):out.store_line("%d %s" % [bits(g.offsets[i]),c_bits(g.colors[i])])
     for y in range(32):
      for x in range(64):
       var a:=im.get_pixel(x,y)
       var o:=offset(x,y,64,32,shape,repeat,t.fill_from,t.fill_to)
       var b:=g.sample(o)
       var raw:Color=a if hdr else b
       var quant:Color=b if hdr else a
       out.store_line("%d %s %d %d %d %d" % [bits(o),c_bits(raw),quant.r8,quant.g8,quant.b8,quant.a8])
       stats.n+=1
       if hdr:
        stats.nonbit+=int(a!=b)
        stats.max=maxf(stats.max,maxf(maxf(absf(a.r-b.r),absf(a.g-b.g)),maxf(absf(a.b-b.b),absf(a.a-b.a))))
       else:
        stats.byte_mismatch+=int(a.r8!=b.r8 or a.g8!=b.g8 or a.b8!=b.b8 or a.a8!=b.a8)
     s[key]=stats
 out.close()
 print(JSON.stringify({"version":Engine.get_version_info(),"stats":s}))
 quit(0)
