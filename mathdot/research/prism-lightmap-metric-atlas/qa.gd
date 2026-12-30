extends SceneTree
func _initialize():
 call_deferred("run")
const TEXEL=.2
const PAD=2.0
func v3(v:Vector3): return [v.x,v.y,v.z]
func v2(v:Vector2): return [v.x,v.y]
func dump(mesh:Mesh):
 var a=mesh.surface_get_arrays(0)
 var V=[]
 var N=[]
 var UV=[]
 var U2=[]
 for v in a[Mesh.ARRAY_VERTEX]: V.append(v3(v))
 for n in a[Mesh.ARRAY_NORMAL]: N.append(v3(n))
 for uv in a[Mesh.ARRAY_TEX_UV]: UV.append(v2(uv))
 for uv in a[Mesh.ARRAY_TEX_UV2]: U2.append(v2(uv))
 return {"V":V,"N":N,"T":Array(a[Mesh.ARRAY_TANGENT]),"UV":UV,"U2":U2,"I":Array(a[Mesh.ARRAY_INDEX]),"hint":[mesh.lightmap_size_hint.x,mesh.lightmap_size_hint.y]}
func dim(sz:Vector3,l:float,k:float):
 var wf=sz.x*(maxf(1,l)-minf(0,l))
 var sr=sqrt(sz.y*sz.y+pow(sz.x*(1-l),2))
 var sl=sqrt(sz.y*sz.y+pow(sz.x*l,2))
 return Vector2i(ceili(k*(wf+sz.z)+2*PAD),ceili(k*(sr+sl+sz.z)+3*PAD))
func candidate(mesh:PrismMesh,budget:bool):
 var sz=mesh.size
 var l=mesh.left_to_right
 var wf=sz.x*(maxf(1,l)-minf(0,l))
 var xmin=sz.x*(minf(0,l)-.5)
 var xmax=sz.x*(maxf(1,l)-.5)
 var sr=sqrt(sz.y*sz.y+pow(sz.x*(1-l),2))
 var sl=sqrt(sz.y*sz.y+pow(sz.x*l,2))
 var k=1.0/TEXEL
 if budget:
  var area=mesh.lightmap_size_hint.x*mesh.lightmap_size_hint.y
  var lo=0.0
  var hi=k
  for i in range(48):
   var v=(lo+hi)*.5
   var dd=dim(sz,l,v)
   if dd.x*dd.y<=area: lo=v
   else: hi=v
  k=lo*(1.0-1e-8)
 var hint=dim(sz,l,k)
 var a=mesh.surface_get_arrays(0)
 var V:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
 var U:PackedVector2Array=a[Mesh.ARRAY_TEX_UV2]
 var nfront=2*(mesh.subdivide_height+2)*(mesh.subdivide_width+2)
 var nside=2*(mesh.subdivide_height+2)*(mesh.subdivide_depth+2)
 for i in range(V.size()):
  var p=V[i]
  var pos=Vector2()
  var y=sz.y/2-p.y
  if i<nfront:
   if i%2==0: pos=Vector2((p.x-xmin)*k,y*k)
   else: pos=Vector2((xmax-p.x)*k, sr*k+PAD+y*k)
  elif i<nfront+nside:
   if (i-nfront)%2==0: pos=Vector2(wf*k+PAD+(sz.z/2-p.z)*k,y/sz.y*sr*k)
   else: pos=Vector2(wf*k+PAD+(p.z+sz.z/2)*k,sr*k+PAD+y/sz.y*sl*k)
  else: pos=Vector2((p.x+sz.x/2)*k,(sr+sl)*k+2*PAD+(sz.z/2-p.z)*k)
  U[i]=pos/Vector2(hint)
 a[Mesh.ARRAY_TEX_UV2]=U
 var out=ArrayMesh.new()
 out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
 out.lightmap_size_hint=hint
 return [out,k]
func run():
 var rows={}
 var sizes=[Vector3(1,1,1),Vector3(4,.25,1),Vector3(4,.25,.2),Vector3(1,4,1),Vector3(8,1,2),Vector3(2,1,8)]
 for sz_i in range(sizes.size()):
  var sz=sizes[sz_i]
  for l in [-1.0,0.0,.5,1.0,2.0]:
   for subdiv in [0,3]:
    var mesh=PrismMesh.new()
    mesh.size=sz
    mesh.left_to_right=l
    mesh.subdivide_depth=subdiv
    mesh.subdivide_height=subdiv
    mesh.subdivide_width=subdiv
    mesh.add_uv2=true
    mesh.uv2_padding=PAD
    var native=dump(mesh)
    var exact=candidate(mesh,false)
    var budget=candidate(mesh,true)
    var atlas=ArrayMesh.new()
    atlas.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,mesh.surface_get_arrays(0))
    var err=atlas.lightmap_unwrap(Transform3D.IDENTITY,TEXEL)
    var d={"kind":"prism","size":v3(sz),"l":l,"subdiv":subdiv,"native":native,"exact":dump(exact[0]),"budget":dump(budget[0]),"k_exact":exact[1],"k_budget":budget[1],"xatlas_err":err}
    if err==OK: d["xatlas"]=dump(atlas)
    var key="%d_%s_%d"%[sz_i,str(l),subdiv]
    rows[key]=d
 for sz_i in range(sizes.size()):
  var mesh=BoxMesh.new()
  mesh.size=sizes[sz_i]
  mesh.add_uv2=true
  mesh.uv2_padding=PAD
  rows["box_"+str(sz_i)]={"kind":"box","size":v3(sizes[sz_i]),"native":dump(mesh)}
 print(JSON.stringify(rows))
 quit()
