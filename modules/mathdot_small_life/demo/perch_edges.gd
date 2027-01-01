@tool
extends RefCounted
# Select boundary edges of actual almost-horizontal triangles on a mesh. Works across seams using metre quantization.
static func key(v:Vector3)->String:
 return "%d,%d,%d"%[roundi(v.x*10000),roundi(v.y*10000),roundi(v.z*10000)]
static func extract(instance:MeshInstance3D,root:Node3D,underside=false,min_length=.04)->PackedVector3Array:
 var edges={}
 if instance==null or instance.mesh==null or root==null:return PackedVector3Array()
 var points=instance.mesh.get_faces()
 var trans=root.global_transform.affine_inverse()*instance.global_transform
 if points.size()>600000:return PackedVector3Array() # editor-only cap
 for i in range(0,points.size(),3):
  var a=trans*points[i];var b=trans*points[i+1];var c=trans*points[i+2]
  var n=(c-a).cross(b-a).normalized()
  if n.y*( -1 if underside else 1)<.8:continue
  for edge in [[a,b],[b,c],[c,a]]:
   var k1=key(edge[0]);var k2=key(edge[1]);var k=k1+"|"+k2 if k1<k2 else k2+"|"+k1
   if not edges.has(k):edges[k]=[1,edge[0],edge[1]]
   else:edges[k][0]+=1
 var result=PackedVector3Array()
 for k in edges:
  var row=edges[k]
  if row[0]==1 and row[1].distance_to(row[2])>=min_length:
   result.append(row[1]);result.append(row[2])
 return result
