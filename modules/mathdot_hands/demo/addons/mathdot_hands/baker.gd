@tool
extends RefCounted
const Profile=preload("res://addons/mathdot_hands/grip_profile.gd")
static func snapshot(source:MeshInstance3D,frame:Node3D)->Dictionary:
 if source==null or source.mesh==null or frame==null:return {"ok":false,"error":"Select a static mesh and rigid wrist frame."}
 if not frame.global_transform.is_finite() or not source.global_transform.is_finite():return {"ok":false,"error":"Invalid transform"}
 var basis:=frame.global_transform.basis
 if absf(basis.determinant()-1)>0.0001 or not basis.is_equal_approx(basis.orthonormalized()):return {"ok":false,"error":"Grip frame must use rigid metre coordinates; source mesh may be scaled."}
 var map:Transform3D=frame.global_transform.affine_inverse()*source.global_transform
 if absf(map.basis.determinant())<1e-9:return {"ok":false,"error":"Singular source."}
 var out:=PackedVector3Array()
 # get_faces uses original LOD0 triangles from all triangle surfaces; it does not rewrite mesh or materials.
 var mesh_faces:PackedVector3Array=source.mesh.get_faces()
 if mesh_faces.size()>30000 or mesh_faces.size()<3 or mesh_faces.size()%3:return {"ok":false,"error":"Select a closed grip-region mesh of at most 10,000 triangles."}
 for i in range(0,mesh_faces.size(),3):
  out.append(map*mesh_faces[i]);out.append(map*mesh_faces[i+(2 if map.basis.determinant()<0 else 1)]);out.append(map*mesh_faces[i+(1 if map.basis.determinant()<0 else 2)])
 return {"ok":true,"triangles":out}
static func bake(source:MeshInstance3D,frame:Node3D,profile:Resource)->Dictionary:
 if profile==null or not profile is Profile:return {"ok":false,"error":"Supply Mathdot grip authoring resource."}
 var n:int=profile.bases.size()
 if n<1 or n>5 or profile.forwards.size()!=n or profile.curls.size()!=n or profile.lengths.size()!=n or profile.radii.size()!=n or profile.limits.size()!=n:return {"ok":false,"error":"All 1–5 digit arrays must have matching size."}
 var snap:=snapshot(source,frame)
 if not snap.ok:return snap
 if not ClassDB.class_exists("MathdotHandGeometry"):return {"ok":false,"error":"Native MathdotHandGeometry is required for editor bake."}
 var geometry:Object=ClassDB.instantiate("MathdotHandGeometry")
 var result:Resource=profile.duplicate(true)
 result.angles=PackedVector3Array();result.contact_errors=PackedFloat32Array();result.sample_clearances=PackedFloat32Array();result.admitted=PackedByteArray()
 var failed:int=0
 for i in n:
  var f:Dictionary=geometry.call("fit_finger",snap.triangles,profile.bases[i],profile.forwards[i],profile.curls[i],profile.lengths[i],profile.radii[i],profile.limits[i])
  result.angles.append(f.get("angles",Vector3.ZERO));result.contact_errors.append(f.get("contact_error",1e9));result.sample_clearances.append(f.get("sample_clearance",-1e9));result.admitted.append(1 if f.ok else 0)
  if not f.ok:failed+=1
 result.source_description=String(source.get_path()) if source.is_inside_tree() else source.name
 return {"ok":failed==0,"failed":failed,"resource":result,"error":"One or more digits refused; inspect or reauthor." if failed else ""}
