extends SceneTree
func _initialize():
 call_deferred("run")
func v3(v:Vector3): return [v.x,v.y,v.z]
func finite_value(x:float):
 if is_nan(x): return "NaN"
 if is_inf(x): return "Inf" if x>0 else "-Inf"
 return x
func v2(v:Vector2): return [finite_value(v.x),finite_value(v.y)]
func dump(mesh:Mesh):
 var a=mesh.surface_get_arrays(0)
 var V=[]
 var N=[]
 var UV=[]
 for v in a[Mesh.ARRAY_VERTEX]: V.append(v3(v))
 for n in a[Mesh.ARRAY_NORMAL]: N.append(v3(n))
 for uv in a[Mesh.ARRAY_TEX_UV]: UV.append(v2(uv))
 return {"V":V,"N":N,"T":Array(a[Mesh.ARRAY_TANGENT]),"UV":UV,"I":Array(a[Mesh.ARRAY_INDEX])}
func glyphs(font:Font,txt:String,size:int):
 var ts=TextServerManager.get_primary_interface()
 var rid=ts.create_shaped_text()
 ts.shaped_text_add_string(rid,txt,font.get_rids(),size,font.get_opentype_features())
 var out=[]
 for g in ts.shaped_text_get_glyphs(rid):
  out.append({"index":g["index"],"font_valid":g["font_rid"].is_valid(),"advance":g["advance"],"repeat":g["repeat"],"start":g["start"],"end":g["end"]})
 ts.free_rid(rid)
 return out
func candidate(mesh:TextMesh):
 var a=mesh.surface_get_arrays(0)
 var V:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
 var N:PackedVector3Array=a[Mesh.ARRAY_NORMAL]
 var U:PackedVector2Array=a[Mesh.ARRAY_TEX_UV]
 var lo=Vector2(INF,INF)
 var hi=Vector2(-INF,-INF)
 var faces=[]
 for i in range(V.size()):
  if abs(N[i].z)>.999:
   faces.append(i)
   lo=lo.min(Vector2(V[i].x,V[i].y))
   hi=hi.max(Vector2(V[i].x,V[i].y))
 if faces.is_empty(): return null
 var scale=.4 if abs(mesh.depth)>1e-6 else 1.0
 for i in faces:
  var x=(V[i].x-lo.x)/(hi.x-lo.x) if hi.x>lo.x else .5
  var y=(hi.y-V[i].y)/(hi.y-lo.y) if hi.y>lo.y else .5
  U[i]=Vector2(x,y*scale+(.4 if N[i].z<0 and scale==.4 else 0.0))
 a[Mesh.ARRAY_TEX_UV]=U
 var out=ArrayMesh.new()
 out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
 return out
func run():
 var font=ThemeDB.fallback_font
 var text_cases={
  "ordinary":"Abg",
  "ordinary_spaces":" A g ",
  "empty":"",
  "spaces":"   ",
  "private1":String.chr(0xF0000),
  "private2":String.chr(0x10FFFD),
  "unassigned":String.chr(0x0378),
  "missing_pair":String.chr(0xF0000)+String.chr(0x10FFFD),
  "left_missing":String.chr(0xF0000)+"A",
  "right_missing":"A"+String.chr(0xF0000),
  "both_missing":String.chr(0xF0000)+"A"+String.chr(0x10FFFD),
  "middle_missing":"A"+String.chr(0xF0000)+"g",
  "mixed_line":"A\n"+String.chr(0xF0000),
 }
 var results={}
 for label in text_cases:
  for depth in [0.0,.05]:
   for sz in [16,64]:
    var txt=text_cases[label]
    var mesh=TextMesh.new()
    mesh.font=font
    mesh.font_size=sz
    mesh.depth=depth
    mesh.text=txt
    var data={"case":label,"depth":depth,"size":sz,"glyphs":glyphs(font,txt,sz),"native":dump(mesh)}
    var fixed=candidate(mesh)
    if fixed != null: data["candidate"]=dump(fixed)
    results[label+"_"+str(depth)+"_"+str(sz)]=data
 print(JSON.stringify(results))
 quit()
