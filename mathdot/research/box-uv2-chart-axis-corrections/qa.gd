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
func candidate(mesh:BoxMesh,mode:String):
 var a=mesh.surface_get_arrays(0)
 var U:PackedVector2Array=a[Mesh.ARRAY_TEX_UV2]
 var sz=mesh.size
 var w=mesh.subdivide_width+1
 var h=mesh.subdivide_height+1
 var d=mesh.subdivide_depth+1
 var th=sz.x+sz.z+2*PAD*TEXEL
 var tv=2*sz.y+maxf(sz.x,sz.z)+3*PAD*TEXEL
 var wh=sz.x/th
 var dh=sz.z/th
 var hv=sz.y/tv
 var wv=sz.x/tv
 var ph=PAD*TEXEL/th
 var pv=PAD*TEXEL/tv
 var front_n=2*(h+1)*(w+1)
 var side_n=2*(h+1)*(d+1)
 if mode=="front" or mode=="both":
  for j in range(h+1):
   var v2=float(j)/float(h)
   for i in range(w+1):
    var idx=2*(j*(w+1)+i)
    U[idx]=Vector2(U[idx].x,v2*hv)
    U[idx+1]=Vector2(U[idx+1].x,hv+pv+v2*hv)
 if mode=="bottom" or mode=="both":
  for j in range(d+1):
   var v2=float(j)/float(d)
   for i in range(w+1):
    var u2=float(i)/float(w)
    var idx=front_n+side_n+2*(j*(w+1)+i)+1
    U[idx]=Vector2(wh+ph+v2*dh,2*(hv+pv)+(1-u2)*wv)
 a[Mesh.ARRAY_TEX_UV2]=U
 var out=ArrayMesh.new()
 out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
 out.lightmap_size_hint=mesh.lightmap_size_hint
 return out
func run():
 var sizes=[Vector3(1,1,1),Vector3(4,.25,1),Vector3(4,.25,.2),Vector3(1,4,1),Vector3(8,1,2),Vector3(2,1,8)]
 var divisions=[[0,0,0],[0,3,1],[3,0,1],[1,5,2],[5,1,2],[3,3,3]]
 var rows={}
 for sz_i in range(sizes.size()):
  for s in range(divisions.size()):
   var mesh=BoxMesh.new()
   mesh.size=sizes[sz_i]
   mesh.subdivide_width=divisions[s][0]
   mesh.subdivide_height=divisions[s][1]
   mesh.subdivide_depth=divisions[s][2]
   mesh.add_uv2=true
   mesh.uv2_padding=PAD
   var data={"kind":"box","size":v3(sizes[sz_i]),"subdiv":divisions[s],"native":dump(mesh)}
   data["front"]=dump(candidate(mesh,"front"))
   data["bottom"]=dump(candidate(mesh,"bottom"))
   data["both"]=dump(candidate(mesh,"both"))
   rows[str(sz_i)+"_"+str(s)]=data
 print(JSON.stringify(rows))
 quit()
