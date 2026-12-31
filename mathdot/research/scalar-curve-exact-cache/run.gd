extends SceneTree
func locate(p:Array,x:float) -> int:
 var l:=0
 var h:=p.size()-1
 while h-l>1:
  var m:int=(l+h)/2
  if p[m][0]<=x:l=m
  else:h=m
 return l
func ref(p:Array,x:float) -> float:
 if x<=p[0][0]:return p[0][1]
 if x>=p[-1][0]:return p[-1][1]
 var i:=locate(p,x)
 var a:Array=p[i]
 var b:Array=p[i+1]
 var d:float=b[0]-a[0]
 if d<=1e-5:return b[1]
 var t:float=(x-a[0])/d
 var s:float=1.0-t
 var c:float=a[1]+d*a[3]/3.0
 var e:float=b[1]-d*b[2]/3.0
 return a[1]*s*s*s+3*c*s*s*t+3*e*s*t*t+b[1]*t*t*t
func _initialize() -> void:
 var data:Variant=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
 var stats:Dictionary={}
 for row in data:
  var c:=Curve.new()
  c.min_value=-100.0
  c.max_value=100.0
  for p in row.p:c.add_point(Vector2(p[0],p[1]),p[2],p[3])
  var pts:Array=[]
  for i in range(c.point_count):
   var p:=c.get_point_position(i)
   pts.append([p.x,p.y,c.get_point_left_tangent(i),c.get_point_right_tangent(i)])
  var s:Dictionary=stats.get(row.fam,{"curves":0,"refused":0,"n":0,"native_sample_max":0.0,"b100_max":0.0,"b1000_max":0.0,"point_mismatch":0})
  s.curves+=1
  var ok:bool=pts.size()==row.p.size()
  if ok:
   for i in range(pts.size()):
    for j in range(4):ok=ok and pts[i][j]==row.p[i][j]
  if not ok:s.point_mismatch+=1
  ok=pts.size()==row.p.size()
  for i in range(1,pts.size()):ok=ok and pts[i][0]-pts[i-1][0]>1e-5
  if not ok:
   s.refused+=1
   stats[row.fam]=s
   continue
  var exacts:Array=[]
  var b100:Array=[]
  c.bake_resolution=100
  c.bake()
  for x in row.q:
   exacts.append(ref(pts,x))
   b100.append(c.sample_baked(x))
  c.bake_resolution=1000
  c.bake()
  for i in range(row.q.size()):
   var x:float=row.q[i]
   var e:float=exacts[i]
   s.n+=1
   s.native_sample_max=maxf(s.native_sample_max,absf(c.sample(x)-e))
   s.b100_max=maxf(s.b100_max,absf(b100[i]-e))
   s.b1000_max=maxf(s.b1000_max,absf(c.sample_baked(x)-e))
  stats[row.fam]=s
 # actual mutation invalidation: simple source sample and baked must update.
 var c:=Curve.new()
 c.add_point(Vector2(0,0))
 c.add_point(Vector2(1,1))
 var old:=c.sample_baked(.5)
 c.set_point_value(1,.2)
 print(JSON.stringify({"version":Engine.get_version_info(),"stats":stats,"mutation":[old,c.sample_baked(.5),c.sample(.5)]}))
 quit(0)
