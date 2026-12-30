extends SceneTree
func _initialize():
 call_deferred("run")
func v3(v:Vector3): return [v.x,v.y,v.z]
func v2(v:Vector2): return [v.x,v.y]
func dump(mesh:Mesh):
 var a=mesh.surface_get_arrays(0)
 var V=[]
 var N=[]
 var UV=[]
 for v in a[Mesh.ARRAY_VERTEX]: V.append(v3(v))
 for n in a[Mesh.ARRAY_NORMAL]: N.append(v3(n))
 for uv in a[Mesh.ARRAY_TEX_UV]: UV.append(v2(uv))
 return {"V":V,"N":N,"T":Array(a[Mesh.ARRAY_TANGENT]),"UV":UV,"I":Array(a[Mesh.ARRAY_INDEX]),"bones":[] if a[Mesh.ARRAY_BONES]==null else Array(a[Mesh.ARRAY_BONES]),"weights":[] if a[Mesh.ARRAY_WEIGHTS]==null else Array(a[Mesh.ARRAY_WEIGHTS])}
func curve(kind:String,a:float,b:float):
 var c=Curve.new()
 if kind=="linear" or kind=="constant":
  c.add_point(Vector2(0,a),0,0,Curve.TANGENT_LINEAR,Curve.TANGENT_LINEAR)
  c.add_point(Vector2(1,b),0,0,Curve.TANGENT_LINEAR,Curve.TANGENT_LINEAR)
 elif kind=="quadratic":
  c.add_point(Vector2(0,a),0,0)
  c.add_point(Vector2(1,b),2*(b-a),0)
 elif kind=="smoothstep":
  c.add_point(Vector2(0,a),0,0)
  c.add_point(Vector2(1,b),0,0)
 return c
func candidate(mesh:Mesh,rings:int,radial:int,method:String):
 var a=mesh.surface_get_arrays(0)
 var V:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
 var N:PackedVector3Array=a[Mesh.ARRAY_NORMAL]
 var slopes=[]
 var row_width=radial+1
 for j in range(rings):
  var p=V[j*row_width]
  var q=V[(j+1)*row_width]
  slopes.append((q.z-p.z)/(p.y-q.y))
 for j in range(rings+1):
  var s:float
  if j==0: s=slopes[0]
  elif j==rings: s=slopes[rings-1]
  elif method=="bisector": s=tan((atan(slopes[j-1])+atan(slopes[j]))*.5)
  else: s=(V[(j+1)*row_width].z-V[(j-1)*row_width].z)/(V[(j-1)*row_width].y-V[(j+1)*row_width].y)
  for i in range(row_width):
   var idx=j*row_width+i
   var p=V[idx]
   var radial_dir=Vector3(p.x,0,p.z).normalized()
   N[idx]=Vector3(radial_dir.x,s,radial_dir.z).normalized()
 a[Mesh.ARRAY_NORMAL]=N
 var out=ArrayMesh.new()
 out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
 return out
func run():
 var data={}
 for kind in ["constant","linear","quadratic","smoothstep"]:
  for depth in [.2,1.0,4.0]:
   for step in [2,8]:
    for radial in [8,24]:
     for direction in [0,1]:
      if kind=="constant" and direction==1: continue
      var a=.2 if direction==0 else 1.0
      var b=1.0 if direction==0 else .2
      if kind=="constant": a=.6;b=.6
      var mesh=TubeTrailMesh.new()
      mesh.radius=1
      mesh.sections=2
      mesh.section_rings=step
      mesh.section_length=depth/2
      mesh.radial_steps=radial
      mesh.cap_top=true
      mesh.cap_bottom=true
      mesh.curve=curve(kind,a,b)
      var d={"kind":kind,"depth":depth,"a":a,"b":b,"rings":2*step,"radial":radial,"native":dump(mesh),"sampled":[]}
      for j in range(2*step+1): d.sampled.append(mesh.curve.sample_baked(float(j)/float(2*step)))
      var center=candidate(mesh,2*step,radial,"central")
      var bisector=candidate(mesh,2*step,radial,"bisector")
      d["central"]=dump(center)
      d["bisector"]=dump(bisector)
      if kind=="linear" or kind=="constant":
       var cyl=CylinderMesh.new()
       cyl.top_radius=a
       cyl.bottom_radius=b
       cyl.height=depth
       cyl.rings=2*step-1
       cyl.radial_segments=radial
       cyl.cap_top=true
       cyl.cap_bottom=true
       d["cylinder"]=dump(cyl)
      var key="%s_%s_%d_%d_%d"%[kind,str(depth),step,radial,direction]
      data[key]=d
 print(JSON.stringify(data))
 quit()
