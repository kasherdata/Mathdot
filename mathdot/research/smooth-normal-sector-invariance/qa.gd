extends SceneTree
func _initialize():
 call_deferred("run")
func v3(v:Vector3): return [v.x,v.y,v.z]
func sample(tris:Array,groups:Array,indexed:bool):
 var st=SurfaceTool.new()
 st.begin(Mesh.PRIMITIVE_TRIANGLES)
 var flat=[]
 for i in range(tris.size()):
  st.set_smooth_group(groups[i])
  var tri=[]
  for p in tris[i]:
   st.add_vertex(p)
   tri.append(v3(p))
  flat.append(tri)
 if indexed: st.index()
 st.generate_normals()
 var a=st.commit_to_arrays()
 var V=[]
 var N=[]
 for p in a[Mesh.ARRAY_VERTEX]: V.append(v3(p))
 for n in a[Mesh.ARRAY_NORMAL]: N.append(v3(n))
 var out={}
 for j in range(tris.size()):
  var tri2=tris[j]
  var n=Plane(tri2[0],tri2[1],tri2[2]).normal
  for i in range(3):
   var p:Vector3=tri2[i]
   var ea:Vector3=tri2[(i+1)%3]-p
   var eb:Vector3=tri2[(i+2)%3]-p
   var l=float(ea.length_squared())*float(eb.length_squared())
   var cross_len=ea.cross(eb).length()
   var w=cross_len/l if l>0 else 0.0
   var ang=atan2(cross_len,ea.dot(eb))
   var key=Vector4(p.x,p.y,p.z,float(groups[j]))
   if !out.has(key): out[key]=[Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]
   out[key]=[out[key][0]+n*w,out[key][1]+n*ang,out[key][2]+n]
 var model=[]
 for key in out:
  var q=out[key]
  model.append({"p":[key.x,key.y,key.z],"g":int(key.w),"max_model":v3(q[0].normalized()),"angle_model":v3(q[1].normalized()),"equal_model":v3(q[2].normalized())})
 return {"triangles":flat,"groups":groups,"V":V,"N":N,"I":[] if a[Mesh.ARRAY_INDEX]==null else Array(a[Mesh.ARRAY_INDEX]),"native_math_model":model}
func wedge(t:float,theta:float,s:float,hard:bool,indexed:bool):
 var O=Vector3.ZERO
 var A=Vector3(s,0,0)
 var B=Vector3(0,s,0)
 var C=Vector3(0,s*cos(deg_to_rad(theta)),s*sin(deg_to_rad(theta)))
 var tris=[]
 var g=[]
 if t==0:
  tris.append([O,A,B]);g.append(0)
 else:
  var P=Vector3(t*s,t*s,0)
  tris.append([O,A,P]);g.append(0)
  tris.append([A,B,P]);g.append(0)
  tris.append([B,O,P]);g.append(0)
 tris.append([O,C,A]);g.append(1 if hard else 0)
 return sample(tris,g,indexed)
func sphere(lat:Array,lon:Array,indexed:bool):
 var rows=[]
 var nlon=lon.size()
 for u in lat:
  var row=[]
  for v in lon:
   if u==0.0: row.append(Vector3.UP)
   elif u==1.0: row.append(Vector3.DOWN)
   else:
    row.append(Vector3(sin(PI*u)*sin(TAU*v),cos(PI*u),sin(PI*u)*cos(TAU*v)).normalized())
  rows.append(row)
 var tris=[]
 var g=[]
 for j in range(1,lat.size()):
  for i in range(nlon):
   var next=(i+1)%nlon
   var a=rows[j-1][i];var b=rows[j-1][next];var c=rows[j][i];var d=rows[j][next]
   if j>1: tris.append([a,b,c]);g.append(0)
   if j<lat.size()-1: tris.append([b,d,c]);g.append(0)
 return sample(tris,g,indexed)
func run():
 var data={}
 for angle in [60.0,90.0,120.0]:
  for scale in [.1,1.0,10.0]:
   for t in [0.0,.25,.1,.01,.001,.00001]:
    for indexed in [false,true]:
     for hard in [false,true]:
      var d=wedge(t,angle,scale,hard,indexed)
      d["kind"]="wedge"
      d["angle"]=angle;d["scale"]=scale;d["t"]=t;d["hard"]=hard;d["indexed"]=indexed
      data["w_%s_%s_%s_%s_%s"%[str(angle),str(scale),str(t),str(indexed),str(hard)]]=d
 var lat1=[0.0,.125,.25,.375,.5,.625,.75,.875,1.0]
 var lat2=[0.0,.025,.13,.32,.5,.73,.91,.975,1.0]
 var lon1=[]
 for i in range(12): lon1.append(float(i)/12.0)
 var lon2=[0.0,.015,.03,.085,.16,.27,.41,.55,.67,.81,.95,.98]
 for i in range(4):
  var lat=lat1 if i%2==0 else lat2
  var lon=lon1 if i<2 else lon2
  for indexed in [false,true]:
   var d=sphere(lat,lon,indexed)
   d["kind"]="sphere";d["indexed"]=indexed;d["variant"]=i
   data["s_%d_%s"%[i,str(indexed)]]=d
 print(JSON.stringify(data))
 quit()
