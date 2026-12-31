extends SceneTree
func bits(x: float) -> int:
 var b:=PackedByteArray()
 b.resize(4)
 b.encode_float(0,x)
 return b.decode_u32(0)
func cols(p: Projection) -> Array:
 return [bits(p.x.x),bits(p.x.y),bits(p.x.z),bits(p.x.w),bits(p.y.x),bits(p.y.y),bits(p.y.z),bits(p.y.w),bits(p.z.x),bits(p.z.y),bits(p.z.z),bits(p.z.w),bits(p.w.x),bits(p.w.y),bits(p.w.z),bits(p.w.w)]
func guard(p: Projection,n: float) -> bool:
 if not p.x.is_finite() or not p.y.is_finite() or not p.z.is_finite() or not p.w.is_finite() or not is_finite(n):return false
 if not (p.x.x>0.0 and p.y.y>0.0 and p.x.y==0.0 and p.x.z==0.0 and p.x.w==0.0 and p.y.x==0.0 and p.y.z==0.0 and p.y.w==0.0 and p.z.w==-1.0 and p.w.x==0.0 and p.w.y==0.0 and p.w.w==0.0):return false
 var a:float=p.z.z
 var b:float=p.w.z
 return a<=-1.0 and a>=-33554432.0 and b<0.0 and n>0.0 and b-n*(a+1.0)<0.0
func narrow_adjust(p:Projection,n:float,legacy:Projection) -> Dictionary:
 if not guard(p,n):return {"accepted":false,"changed":false,"matrix":cols(legacy)}
 var a:float=p.z.z
 var b:float=p.w.z
 var k:float=a+1.0
 var den:float=b-n*k
 var na:float=-(b+n*k)/den
 var nb:float=-2.0*n*b/den
 var out:=p
 out.z.z=na
 out.w.z=nb
 if not out.z.is_finite() or not out.w.is_finite():return {"accepted":false,"changed":false,"matrix":cols(legacy)}
 var ratio:float=n*k/b
 var direct:=p
 var far:float=b/k if k!=0.0 else INF
 if k==0.0:
  direct.z.z=-1.0
  direct.w.z=-2.0*n
 else:
  direct.z.z=-(far+n)/(far-n)
  direct.w.z=-2.0*n*far/(far-n)
 var reciprocal:=p
 reciprocal.z.z=-(1.0+ratio)/(1.0-ratio)
 reciprocal.w.z=-2.0*n/(1.0-ratio)
 var changed:=not legacy.z.is_finite() or not legacy.w.is_finite()
 return {"accepted":true,"changed":changed,"matrix":cols(out if changed else legacy),"candidate":cols(out),"direct":cols(direct),"reciprocal":cols(reciprocal)}
func _initialize() -> void:
 var data: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
 var rows:Array=[]
 for c in data:
  var p:Projection
  if c.kind=="ortho":
   p=Projection.create_orthogonal(-1,1,-1,1,.1,100)
  elif c.kind=="skew":
   p=Projection(Vector4(1,0,.2,0),Vector4(0,1,0,0),Vector4(.2,-.1,-2,-1),Vector4(0,0,-4,0))
  elif c.kind=="nonfinite-matrix":
   p=Projection(Vector4(INF,0,0,0),Vector4(0,1,0,0),Vector4(.2,-.1,-2,-1),Vector4(0,0,-4,0))
  elif c.kind=="manual" or c.kind=="nonfinite-near":
   p=Projection(Vector4(1,0,0,0),Vector4(0,1,0,0),Vector4(0.2,-0.1,c.A,-1),Vector4(0,0,c.B,0))
  elif c.kind=="frustum":
   p=Projection.create_frustum(-c.n*.8,c.n*1.2,-c.n*.4,c.n*.6,c.n,c.z)
  else:
   p=Projection.create_perspective(60,1.7,c.n,c.z)
  var n:float=NAN if c.kind=="nonfinite-near" else c.new
  var old:=p.perspective_znear_adjusted(n)
  rows.append({"fam":c.fam,"input":cols(p),"new":bits(n),"old":cols(old),"zfar":bits(p.get_z_far()),"result":narrow_adjust(p,n,old)})
 var f:=FileAccess.open("res://receipt.json",FileAccess.WRITE)
 f.store_string(JSON.stringify({"version":Engine.get_version_info(),"rows":rows}))
 print("ROWS ",rows.size())
 quit(0)
