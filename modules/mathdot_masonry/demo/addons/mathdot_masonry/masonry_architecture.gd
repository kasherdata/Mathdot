@tool
extends RefCounted
## Offline, ordinary architecture geometry with explicit planar relief charts.
## Units: local metres. No node is edited by any builder; no runtime processing.
const Baker = preload("res://addons/mathdot_masonry/masonry_baker.gd")
const MAX_TRIANGLES := 24000
const EPS := 0.000001

class MeshBuild:
	var surfaces: Dictionary = {}
	var triangles := 0
	var invalid := false
	var uv_m: float
	func _init(metres: float) -> void:
		uv_m=metres
	func polygon(key: String, pts: Array, normal: Vector3, mat: Material, relief_tag: String="", concave: bool=false) -> void:
		if invalid:return
		if pts.size()<3 or not normal.is_finite() or normal.length_squared()<1e-15 or mat==null:
			invalid=true;return
		normal=normal.normalized()
		var axis := Vector3.RIGHT if absf(normal.x)<0.9 else Vector3.FORWARD
		var u := (axis-normal*normal.dot(axis)).normalized()
		var v := normal.cross(u)
		var coords := PackedVector2Array()
		var origin: Vector3=pts[0]
		for pp in pts:
			var p:Vector3=pp
			if not p.is_finite() or absf((p-origin).dot(normal))>0.00002:
				invalid=true;return
			coords.append(Vector2(p.dot(u),p.dot(v))/uv_m)
		var ids := PackedInt32Array()
		if concave:
			ids=Geometry2D.triangulate_polygon(coords)
			if ids.size()!=3*(pts.size()-2):
				invalid=true;return
		else:
			for j in range(1,pts.size()-1):ids.append_array(PackedInt32Array([0,j,j+1]))
		if not surfaces.has(key):
			surfaces[key]={"p":PackedVector3Array(),"n":PackedVector3Array(),"uv":PackedVector2Array(),"tan":PackedFloat32Array(),"material":mat,"relief":relief_tag,"normal":normal,"origin":origin}
		var row:Dictionary=surfaces[key]
		if row.material!=mat or row.relief!=relief_tag or (not relief_tag.is_empty() and (row.normal.dot(normal)<0.99999 or absf((origin-Vector3(row.origin)).dot(Vector3(row.normal)))>0.00002)):
			invalid=true;return
		for j in range(0,ids.size(),3):
			var ii := [ids[j],ids[j+1],ids[j+2]]
			var cr:Vector3=(pts[ii[2]]-pts[ii[0]]).cross(pts[ii[1]]-pts[ii[0]])
			if cr.length_squared()<1e-15:
				invalid=true;return
			if cr.dot(normal)<0:
				var t:int=ii[1];ii[1]=ii[2];ii[2]=t
			for k:int in ii:
				row.p.append(pts[k]);row.n.append(normal);row.uv.append(coords[k])
				row.tan.append_array(PackedFloat32Array([u.x,u.y,u.z,1.0]))
			triangles+=1
			if triangles>MAX_TRIANGLES:
				invalid=true;return
		surfaces[key]=row
	func part(name_s: String, t:=Transform3D.IDENTITY) -> Dictionary:
		if invalid or triangles==0:return {}
		var mesh:=ArrayMesh.new()
		var patches:Array=[]
		for key:String in surfaces:
			var s:Dictionary=surfaces[key]
			var a:=[];a.resize(Mesh.ARRAY_MAX)
			a[Mesh.ARRAY_VERTEX]=s.p;a[Mesh.ARRAY_NORMAL]=s.n;a[Mesh.ARRAY_TEX_UV]=s.uv;a[Mesh.ARRAY_TANGENT]=s.tan
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
			if mesh.get_surface_count()!=patches.size()+1:return {}
			var si:=mesh.get_surface_count()-1
			mesh.surface_set_name(si,key)
			mesh.surface_set_material(si,s.material)
			patches.append({"surface":si,"name":key,"tag":s.relief})
		return {"name":name_s,"mesh":mesh,"transform":t,"patches":patches,"triangles":triangles}

static func fail(reason: String) -> Dictionary:
	return {"ok":false,"error":reason}
static func dims(values: Array, uv_m: float) -> bool:
	if not is_finite(uv_m) or uv_m<.01 or uv_m>100:return false
	for v in values:
		if not is_finite(float(v)) or float(v)<.01 or float(v)>100:return false
	return true
static func complete(parts: Array, metadata: Dictionary={}) -> Dictionary:
	var triangles:=0
	for p in parts:
		if p.is_empty():return fail("Invalid/degenerate generated part")
		triangles+=int(p.triangles)
	if parts.is_empty() or triangles>MAX_TRIANGLES:return fail("Structural triangle budget exceeded")
	return {"ok":true,"parts":parts,"triangles":triangles,"meta":metadata}
static func placed(parts: Array, transform: Transform3D, prefix: String="") -> Array:
	var out:Array=[]
	for p in parts:
		var q:Dictionary=p.duplicate()
		q.transform=transform*p.transform
		q.name=prefix+str(p.name)
		out.append(q)
	return out

## Rect2 in local x/y with bottom wall at y=0; empty rect means solid wall.
## Grid decomposition gives real through-door/window, jamb surfaces and continuous front/back charts.
static func wall_panel(width: float,height: float,thick: float,opening: Rect2,mat: Material,uv_m: float=1.0) -> Dictionary:
	if not dims([width,height,thick],uv_m) or mat==null or thick>minf(width,height)*.5:
		return fail("Invalid wall dimensions")
	if not opening.position.is_finite() or not opening.size.is_finite() or opening.size.x<0 or opening.size.y<0:return fail("Invalid aperture")
	var has_open:=opening.has_area()
	var xs:Array=[-width*.5,width*.5];var ys:Array=[0.0,height]
	if has_open:
		if opening.position.x<=-width*.5+.01 or opening.end.x>=width*.5-.01 or opening.position.y<0 or (opening.position.y>0 and opening.position.y<.01) or opening.end.y>=height-.01 or minf(opening.size.x,opening.size.y)<.02:
			return fail("Aperture must fit with solid side/top support")
		xs=[-width*.5,opening.position.x,opening.end.x,width*.5]
		ys=[0.0,opening.end.y,height] if opening.position.y==0.0 else [0.0,opening.position.y,opening.end.y,height]
	elif opening.size!=Vector2.ZERO:return fail("Zero width/height aperture")
	var nx:=xs.size()-1;var ny:=ys.size()-1
	var cells:=PackedByteArray();cells.resize(nx*ny)
	for j in ny:
		for i in nx:
			var q:=Vector2((xs[i]+xs[i+1])*.5,(ys[j]+ys[j+1])*.5)
			cells[j*nx+i]=int(not has_open or not opening.has_point(q))
	var b:=MeshBuild.new(uv_m);var z:=thick*.5
	for j in ny:
		for i in nx:
			if cells[j*nx+i]==0:continue
			var x0:float=xs[i];var x1:float=xs[i+1];var y0:float=ys[j];var y1:float=ys[j+1]
			var l:=Vector3(x0,y0,z);var r:=Vector3(x1,y0,z);var t:=Vector3(x1,y1,z);var u:=Vector3(x0,y1,z)
			var dz:=Vector3(0,0,-thick)
			b.polygon("front",[l,r,t,u],Vector3.BACK,mat,"wall")
			b.polygon("back",[l+dz,u+dz,t+dz,r+dz],Vector3.FORWARD,mat,"wall_back")
			if i==0 or cells[j*nx+i-1]==0:
				b.polygon("left_%d"%i,[l,u,u+dz,l+dz],Vector3.LEFT,mat,"reveal" if i>0 else "corner")
			if i==nx-1 or cells[j*nx+i+1]==0:
				b.polygon("right_%d"%i,[r,r+dz,t+dz,t],Vector3.RIGHT,mat,"reveal" if i<nx-1 else "corner")
			if j==0 or cells[(j-1)*nx+i]==0:
				b.polygon("bottom_%d"%j,[l,l+dz,r+dz,r],Vector3.DOWN,mat,"reveal" if j>0 else "")
			if j==ny-1 or cells[(j+1)*nx+i]==0:
				b.polygon("top_%d"%j,[u,t,t+dz,u+dz],Vector3.UP,mat,"reveal" if j<ny-1 else "")
	return complete([b.part("Wall")],{"width":width,"height":height,"thickness":thick,"opening":opening})

## Closed rectangular wall ring with volume-disjoint corner joints.
## Side walls fit precisely between the front/back inner planes, no duplicate exposed corner volume.
static func walls(width:float,depth:float,height:float,thick:float,front_open:Rect2,front_mat:Material,side_mat:Material,back_mat:Material,uv_m:float=1.0) -> Dictionary:
	if not dims([width,depth,height,thick],uv_m) or depth<=2*thick+.02 or width<=2*thick+.02:return fail("Invalid wall ring")
	var front:=wall_panel(width,height,thick,front_open,front_mat,uv_m)
	var back:=wall_panel(width,height,thick,Rect2(),back_mat,uv_m)
	var side:=wall_panel(depth-2*thick,height,thick,Rect2(),side_mat,uv_m)
	for r in [front,back,side]:
		if not r.ok:return r
	var parts:Array=[]
	parts.append_array(placed(front.parts,Transform3D(Basis.IDENTITY,Vector3(0,0,(depth-thick)*.5)),"Front"))
	parts.append_array(placed(back.parts,Transform3D(Basis(Vector3.UP,PI),Vector3(0,0,-(depth-thick)*.5)),"Back"))
	parts.append_array(placed(side.parts,Transform3D(Basis(Vector3.UP,PI*.5),Vector3((width-thick)*.5,0,0)),"Right"))
	parts.append_array(placed(side.parts,Transform3D(Basis(Vector3.UP,-PI*.5),Vector3(-(width-thick)*.5,0,0)),"Left"))
	return complete(parts,{"width":width,"depth":depth,"height":height,"thickness":thick})

## Extrude a simple polygon in local (z,y) coordinates along x.
## Concavity is triangulated (stairs/roof); every polygon boundary edge has one solid face.
static func _profile(b:MeshBuild,profile:PackedVector2Array,x0:float,x1:float,mat:Material,key:String,edge_tags:Array=[],side_tags:Array=["",""],merged:bool=false) -> void:
	if profile.size()<3 or x1-x0<EPS:
		b.invalid=true;return
	var l:Array=[];var r:Array=[];var area:=0.0
	for i in profile.size():
		var p:=profile[i];var q:=profile[(i+1)%profile.size()]
		area+=p.cross(q)
		l.append(Vector3(x0,p.y,p.x));r.append(Vector3(x1,p.y,p.x))
	if absf(area)<EPS:
		b.invalid=true;return
	b.polygon(key if merged else key+"_left",l,Vector3.LEFT,mat,side_tags[0],true)
	b.polygon(key if merged else key+"_right",r,Vector3.RIGHT,mat,side_tags[1],true)
	var flip:=signf(area)
	for i in profile.size():
		var j:=(i+1)%profile.size()
		var d:=profile[j]-profile[i]
		var n:=Vector3(0,-d.x,d.y)*flip
		var tag:String=edge_tags[i] if i<edge_tags.size() else ""
		b.polygon(key if merged else key+"_edge_%d"%i,[l[i],r[i],r[j],l[j]],n,mat,tag)

## Pitch measured from horizontal, thickness along normal, underside rests on wall_top at wall line.
## Eaves extend down/out, gables fill the triangular wall-top to ridge underside exactly.
## Ridge is a backed segmented cap, not a buried rectangular beam.
static func roof(width:float,depth:float,wall_top:float,pitch_degrees:float,thick:float,eave:float,wall_t:float,roof_mat:Material,gable_mat:Material,ridge_mat:Material,seed:int=1,uv_m:float=1.0) -> Dictionary:
	if not dims([width,depth,wall_top,thick,eave,wall_t],uv_m) or not is_finite(pitch_degrees) or pitch_degrees<10 or pitch_degrees>60 or wall_t>width*.25 or thick>.5 or eave>1 or roof_mat==null or gable_mat==null or ridge_mat==null:
		return fail("Invalid roof dimensions")
	var p:=deg_to_rad(pitch_degrees);var slope:=tan(p);var vt:=thick/cos(p)
	var z:=depth*.5+eave;var x:=width*.5+eave
	var ye:=wall_top-eave*slope;var yr:=wall_top+depth*.5*slope
	if ye<.01:return fail("Eave underside falls below base")
	var prof:=PackedVector2Array([Vector2(-z,ye),Vector2(0,yr),Vector2(z,ye),Vector2(z,ye+vt),Vector2(0,yr+vt),Vector2(-z,ye+vt)])
	var roof_b:=MeshBuild.new(uv_m)
	_profile(roof_b,prof,-x,x,roof_mat,"roof",["","","","roof","roof",""])
	var gable:=PackedVector2Array([Vector2(-depth*.5,wall_top),Vector2(depth*.5,wall_top),Vector2(0,yr)])
	var gl:=MeshBuild.new(uv_m);var gr:=MeshBuild.new(uv_m)
	_profile(gl,gable,-width*.5,-width*.5+wall_t,gable_mat,"gable",[],["gable",""])
	_profile(gr,gable,width*.5-wall_t,width*.5,gable_mat,"gable",[],["","gable"])
	var crown:=yr+vt;var half:=clampf(thick*1.1,.11,.26)
	var rb:=MeshBuild.new(uv_m);var small:=half*.77
	var base_prof:=_ridge_profile(crown,slope,small,.045)
	_profile(rb,base_prof,-x,x,ridge_mat,"ridge_base",[],["",""],true)
	var n:=clampi(ceili(2*x/.48),3,128);var seg:=2*x/n;var seam:=minf(.018,seg*.12)
	for i in n:
		var h:=lerpf(.085,.145,Baker.hash01(i,0,35,seed))
		if i%11==4:h=.065
		var a:=-x+seg*i+(seam*.5 if i>0 else 0.0)
		var c:=-x+seg*(i+1)-(seam*.5 if i<n-1 else 0.0)
		_profile(rb,_ridge_profile(crown,slope,half,h),a,c,ridge_mat,"ridge_caps",[],["",""],true)
	return complete([roof_b.part("PitchedRoof"),gl.part("LeftGable"),gr.part("RightGable"),rb.part("RidgeCaps")],{"wall_top":wall_top,"ridge_under":yr,"ridge_top":crown,"eave_under":ye,"eave_z":z,"wall_z":depth*.5,"pitch":pitch_degrees,"thickness_normal":thick,"ridge_pieces":n})
static func _ridge_profile(crown:float,slope:float,half:float,h:float) -> PackedVector2Array:
	var edge:=crown-slope*half
	return PackedVector2Array([Vector2(-half,edge-.02),Vector2(half,edge-.02),Vector2(half,edge+.025),Vector2(half*.55,crown+h*.72),Vector2(0,crown+h),Vector2(-half*.55,crown+h*.72),Vector2(-half,edge+.025)])

## Closed stair profile at z=0 climbing toward -z. Last tread includes exact landing.
## Riser/tread faces are separate planar patches, bottom and side extrusion is solid.
static func staircase(width:float,run:float,rise:float,steps:int,landing:float,mat:Material,uv_m:float=1.0) -> Dictionary:
	if not dims([width,run,rise,landing],uv_m) or steps<1 or steps>96 or run/steps<.05 or rise/steps<.025 or mat==null:
		return fail("Invalid staircase dimensions")
	var dy:=rise/steps;var dz:=run/steps
	var prof:=PackedVector2Array([Vector2(0,0)]);var tags:Array=[]
	for i in steps:
		var z:=-dz*i;var end:=-dz*(i+1)-(landing if i==steps-1 else 0.0);var y:=dy*(i+1)
		prof.append(Vector2(z,y));tags.append("riser")
		prof.append(Vector2(end,y));tags.append("tread")
	prof.append(Vector2(-run-landing,0));tags.append("");tags.append("")
	var b:=MeshBuild.new(uv_m)
	_profile(b,prof,-width*.5,width*.5,mat,"stair",tags,["wall","wall"])
	return complete([b.part("StairSolid")],{"width":width,"run":run,"rise":rise,"steps":steps,"step_rise":dy,"step_run":dz,"landing":landing,"landing_z":-run-landing})

## Bevel convex front-facing stone. Polygon stays entirely in its source footprint;
## inset corners leave mortar and a chamfer, varied positive depth gives sunken pieces.
static func _stone(b:MeshBuild,poly:Array,n:Vector3,depth:float,mat:Material,key:String,seed:int,serial:int) -> void:
	var centre:=Vector3.ZERO
	for p:Vector3 in poly:centre+=p
	centre/=float(poly.size())
	var rim:Array=[]
	for k in poly.size():
		var p:Vector3=poly[k];var prev:Vector3=poly[(k+poly.size()-1)%poly.size()];var next:Vector3=poly[(k+1)%poly.size()]
		var chip:=lerpf(.025,.09,Baker.hash01(serial,k,12,seed))
		if (serial+k*3)%13==5:chip=.17
		rim.append(p.lerp(prev,chip));rim.append(p.lerp(next,chip))
	var top:Array=[]
	for p:Vector3 in rim:top.append(centre.lerp(p,.90)+n*depth)
	b.polygon(key,rim,-n,mat)
	b.polygon(key,top,n,mat)
	for k in rim.size():
		var j:=(k+1)%rim.size()
		# Tilted bevel quad is coplanar (homothetic top and equal height).
		var a:Vector3=rim[k];var c:Vector3=rim[j]
		var q:Vector3=top[j];var r:Vector3=top[k]
		var face_n:Vector3=(q-a).cross(c-a)
		var face_c:Vector3=(a+c+q+r)*.25
		if face_n.dot(face_c-(centre+n*depth*.5))<0:face_n=-face_n
		b.polygon(key,[a,c,q,r],face_n,mat)

static func _arc_point(radius:float,theta:float,spring:float,z:float) -> Vector3:
	if theta==0.0:return Vector3(radius,spring,z)
	if theta==PI:return Vector3(-radius,spring,z)
	return Vector3(radius*cos(theta),spring+radius*sin(theta),z)

## Continuous arch backing and bonded piers. Front/back chamfered wedge voussoirs
## leave narrow mortar seams; every joint is backed, never a visible sky slot.
static func arch(inner_radius:float,pier_height:float,ring_width:float,depth:float,segments:int,gap:float,stone_mat:Material,mortar_mat:Material,seed:int=1,uv_m:float=1.0) -> Dictionary:
	if not dims([inner_radius,pier_height,ring_width,depth,gap],uv_m) or segments<5 or segments>81 or gap>ring_width*.18 or gap>inner_radius*PI/segments*.2 or stone_mat==null or mortar_mat==null:
		return fail("Invalid arch/wedge dimensions")
	var ro:=inner_radius+ring_width;var zz:=depth*.5
	var b:=MeshBuild.new(uv_m);var stones:=MeshBuild.new(uv_m)
	var angles:Array[float]=[]
	for i in range(segments+1):angles.append(0.0 if i==0 else PI if i==segments else PI*float(i)/segments)
	for j in segments:
		var t0:=angles[j];var t1:=angles[j+1]
		var a:=_arc_point(inner_radius,t0,pier_height,zz)
		var c:=_arc_point(inner_radius,t1,pier_height,zz)
		var d:=_arc_point(ro,t1,pier_height,zz)
		var e:=_arc_point(ro,t0,pier_height,zz)
		var dz:=Vector3(0,0,-depth)
		b.polygon("front",[a,c,d,e],Vector3.BACK,mortar_mat)
		b.polygon("back",[a+dz,e+dz,d+dz,c+dz],Vector3.FORWARD,mortar_mat)
		var mid:=(t0+t1)*.5;var radial:=Vector3(cos(mid),sin(mid),0)
		b.polygon("intrados_%d"%j,[a,a+dz,c+dz,c],-radial,mortar_mat,"reveal")
		b.polygon("extrados_%d"%j,[e,d,d+dz,e+dz],radial,mortar_mat,"wall")
		var dt:=gap/(2.0*(inner_radius+ring_width*.5));var r0:=inner_radius+.003;var r1:=ro-.003
		var front:Array=[_arc_point(r0,t0+dt,pier_height,zz),_arc_point(r0,t1-dt,pier_height,zz),_arc_point(r1,t1-dt,pier_height,zz),_arc_point(r1,t0+dt,pier_height,zz)]
		var back:Array=[]
		for p:Vector3 in front:back.append(p+dz)
		var h:=lerpf(.027,.092,Baker.hash01(j,0,11,seed))
		if j%8==3:h=.014
		_stone(stones,front,Vector3.BACK,h,stone_mat,"voussoirs",seed,j)
		_stone(stones,back,Vector3.FORWARD,h,stone_mat,"voussoirs",seed,j+segments)
	# Piers meet ring spring exactly; no internal top face and no open seam in backing.
	for sg in [-1.0,1.0]:
		var x0:=minf(sg*inner_radius,sg*ro);var x1:=maxf(sg*inner_radius,sg*ro)
		var a:=Vector3(x0,0,zz);var c:=Vector3(x1,0,zz);var d:=Vector3(x1,pier_height,zz);var e:=Vector3(x0,pier_height,zz);var dz:=Vector3(0,0,-depth)
		b.polygon("front",[a,c,d,e],Vector3.BACK,mortar_mat)
		b.polygon("back",[a+dz,e+dz,d+dz,c+dz],Vector3.FORWARD,mortar_mat)
		b.polygon("pier_left_%s"%sg,[a,e,e+dz,a+dz],Vector3.LEFT,mortar_mat,"corner")
		b.polygon("pier_right_%s"%sg,[c,c+dz,d+dz,d],Vector3.RIGHT,mortar_mat,"corner")
		b.polygon("pier_bottom_%s"%sg,[a,a+dz,c+dz,c],Vector3.DOWN,mortar_mat)
		var courses:=clampi(ceili(pier_height/.36),1,64)
		for j in courses:
			var y0:=pier_height*j/courses+gap*.5;var y1:=pier_height*(j+1)/courses-gap*.5
			var poly:Array=[Vector3(x0+.004,y0,zz),Vector3(x1-.004,y0,zz),Vector3(x1-.004,y1,zz),Vector3(x0+.004,y1,zz)]
			var back_poly:Array=[]
			for p:Vector3 in poly:back_poly.append(p+dz)
			var k:=j+int((sg+1)*courses)
			var h:=lerpf(.028,.085,Baker.hash01(k,1,22,seed))
			if k%9==6:h=.013
			_stone(stones,poly,Vector3.BACK,h,stone_mat,"pier_stones",seed,k)
			_stone(stones,back_poly,Vector3.FORWARD,h,stone_mat,"pier_stones",seed,k+courses*2)
	return complete([b.part("ArchPierBacking"),stones.part("BevelledVoussoirs")],{"inner_radius":inner_radius,"spring":pier_height,"outer_radius":ro,"segments":segments,"clear_height":pier_height+inner_radius,"clear_width":2*inner_radius,"gap":gap})

## Physical rectilinear masonry surround, outside the opening. No sky holes:
## overlay sits against the continuous structural wall, gap reveals its backing.
static func door_frame(opening:Rect2,front_z:float,frame_w:float,course_h:float,depth:float,gap:float,mat:Material,seed:int=1,uv_m:float=1.0) -> Dictionary:
	if not dims([opening.size.x,opening.size.y,frame_w,course_h,depth,gap],uv_m) or not opening.position.is_finite() or not is_finite(front_z) or gap>minf(frame_w,course_h)*.25 or depth>.25 or mat==null:return fail("Invalid door frame")
	var b:=MeshBuild.new(uv_m);var n:=clampi(ceili(opening.size.y/course_h),1,64)
	if opening.size.y/n<=gap+.005 or frame_w<=gap+.005:return fail("Door frame joints exceed course size")
	for side in [-1,1]:
		var left:=opening.position.x-frame_w if side<0 else opening.end.x
		for i in n:
			var ya:=opening.position.y+opening.size.y*i/n+gap*.5;var yb:=opening.position.y+opening.size.y*(i+1)/n-gap*.5
			var h:=depth*lerpf(.62,1.15,Baker.hash01(i,side,75,seed))
			if i%7==4:h*=.42
			var poly:Array=[Vector3(left,ya,front_z),Vector3(left+frame_w,ya,front_z),Vector3(left+frame_w,yb,front_z),Vector3(left,yb,front_z)]
			_stone(b,poly,Vector3.BACK,h,mat,"door_frame",seed,i+side*n)
	var x0:=opening.position.x-frame_w;var x1:=opening.end.x+frame_w;var y:=opening.end.y+gap*.5
	var lintel:Array=[Vector3(x0,y,front_z),Vector3(x1,y,front_z),Vector3(x1,y+frame_w-gap*.5,front_z),Vector3(x0,y+frame_w-gap*.5,front_z)]
	_stone(b,lintel,Vector3.BACK,depth*1.12,mat,"door_frame",seed,2*n+1)
	return complete([b.part("DoorFrame")],{"opening":opening})

## L-shaped quoin stones wrap the wall corner, with staggered long legs,
## exact continuous diagonal clipped/chipped outside corner and varied projection.
static func corner_quoins(width:float,depth:float,height:float,course_h:float,projection:float,gap:float,mat:Material,seed:int=1,uv_m:float=1.0) -> Dictionary:
	if not dims([width,depth,height,course_h,projection,gap],uv_m) or projection>.25 or gap>course_h*.25 or minf(width,depth)<.8 or mat==null:return fail("Invalid quoin dimensions")
	var n:=clampi(ceili(height/course_h),1,64);var b:=MeshBuild.new(uv_m)
	for sx in [-1.0,1.0]:
		for sz in [-1.0,1.0]:
			var serial:=int((sx+1)*n*2+(sz+1)*n)
			for i in n:
				var lx:=minf(.46 if i%2==0 else .25,width*.24);var lz:=minf(.25 if i%2==0 else .46,depth*.24)
				var p:=projection*lerpf(.70,1.20,Baker.hash01(i,serial,7,seed))
				if (i+serial)%9==4:p*=.38
				var chip:=p*lerpf(.17,.64,Baker.hash01(i,serial,9,seed))
				var poly:=PackedVector2Array([Vector2(-p+chip,-p),Vector2(lx,-p),Vector2(lx,.012),Vector2(.012,.012),Vector2(.012,lz),Vector2(-p,lz),Vector2(-p,-p+chip)])
				var lo:=height*i/n+gap*.5;var hi:=height*(i+1)/n-gap*.5
				if hi-lo<.005:return fail("Quoin course gap exceeds height")
				var bottom:Array=[];var top:Array=[]
				for q in poly:
					bottom.append(Vector3(sx*(width*.5-q.x),lo,sz*(depth*.5-q.y)))
					top.append(Vector3(sx*(width*.5-q.x),hi,sz*(depth*.5-q.y)))
				b.polygon("quoins",bottom,Vector3.DOWN,mat,"",true)
				b.polygon("quoins",top,Vector3.UP,mat,"",true)
				for j in poly.size():
					var k:=(j+1)%poly.size();var d:=poly[k]-poly[j]
					# Profile has positive area in inward local x/z, outward local right normal.
					var no:=Vector3(-sx*d.y,0,sz*d.x)
					b.polygon("quoins",[bottom[j],bottom[k],top[k],top[j]],no,mat)
	return complete([b.part("CornerQuoins")],{"courses":n})

## Instantiate ordinary meshes, with their opt-in planar charts marked for Baker.
## Runtime contains only ordinary MeshInstance3D nodes (no process callbacks).
static func add_to(parent:Node3D,result:Dictionary,name_s:String="Architecture",transform:=Transform3D.IDENTITY,owner_node:Node=null) -> Node3D:
	if parent==null or not result.get("ok",false) or not result.get("parts") is Array or result.parts.is_empty():return null
	if owner_node!=null and owner_node!=parent and not owner_node.is_ancestor_of(parent):return null
	for p in result.parts:
		if not p is Dictionary or not p.get("mesh") is ArrayMesh or not p.get("transform") is Transform3D or not p.get("patches") is Array or not p.get("name") is String:return null
	var group:=Node3D.new();group.name=name_s
	parent.add_child(group,true);group.transform=transform
	if owner_node!=null:group.owner=owner_node
	for p in result.parts:
		var n:=MeshInstance3D.new();n.name=p.name;n.mesh=p.mesh
		group.add_child(n,true);n.transform=p.transform
		n.set_meta("masonry_planar_patches",p.patches)
		if owner_node!=null:n.owner=owner_node
	return group

## Opt-in explicit relief selection by planar tag. All prepared before install;
## aggregate triangle/estimated payload caps in addition to Baker's per-patch caps.
## Flat backing always remains. Coplanar charts may meet at corners, no claim
## of watertight relief overlays, and fallback is deliberately not used here.
static func bake_relief(group:Node3D,settings_by_tag:Dictionary,triangle_limit:int,memory_limit:int,owner_node:Node=null,normal_only:bool=false) -> Dictionary:
	if group==null or not group.is_inside_tree() or triangle_limit<1 or triangle_limit>250000 or memory_limit<1 or memory_limit>512*1048576:return fail("Invalid relief assembly/budget")
	if owner_node!=null and owner_node!=group and not owner_node.is_ancestor_of(group):return fail("Relief owner must be ancestor")
	var pending:Array=[];var tris:=0;var bytes:=0
	for child in group.get_children():
		if not child is MeshInstance3D or not child.has_meta("masonry_planar_patches"):continue
		var src:MeshInstance3D=child
		for prior in src.get_children():
			if prior.has_meta("mathdot_masonry_bake"):return fail("Remove previous architecture relief before baking again")
		for p:Dictionary in src.get_meta("masonry_planar_patches"):
			var tag:String=p.tag
			if tag.is_empty() or not settings_by_tag.has(tag):continue
			if not settings_by_tag[tag] is Dictionary:return fail("Invalid relief settings")
			var s:Dictionary=settings_by_tag[tag].duplicate()
			if s.has("finish_repair") and not s.finish_repair is bool:return fail("Invalid finish repair")
			for required in ["style","width","height","depth","gap","missing","wear","seed","grain","res"]:
				if not s.has(required) or not (s[required] is float or s[required] is int) or not is_finite(float(s[required])):return fail("Missing/nonfinite relief setting: "+required)
			if not s.style is int or s.style<0 or s.style>6 or not s.seed is int or not s.res is int or s.res<64 or s.res>1024 or s.missing<0 or s.missing>1 or s.wear<0 or s.wear>1:return fail("Invalid relief style/seed/resolution or probabilities")
			if s.has("triangle_limit") and (not s.triangle_limit is int or s.triangle_limit<1):return fail("Invalid relief triangle limit")
			if s.has("memory_limit") and (not s.memory_limit is int or s.memory_limit<1):return fail("Invalid relief memory limit")
			if tris>=triangle_limit or bytes>=memory_limit:return fail("Aggregate relief budget exhausted")
			s.surface=p.surface
			s.triangle_limit=mini(int(s.get("triangle_limit",triangle_limit)),triangle_limit-tris)
			s.memory_limit=mini(int(s.get("memory_limit",memory_limit)),memory_limit-bytes)
			var result:=Baker.generate(src,s)
			if not result.ok:return fail("%s/%s: %s"%[src.name,p.name,result.get("error","relief refused")])
			if normal_only and not result.fallback_supported:return fail("Matched normal control unsupported")
			tris+=int(result.stats.triangles);bytes+=int(result.stats.estimated_bytes)
			if tris>triangle_limit or bytes>memory_limit:return fail("Aggregate relief bound")
			pending.append({"source":src,"result":result,"surface":p.surface})
	if pending.is_empty():return fail("No selected planar charts")
	for row in pending:
		var high:=MeshInstance3D.new();high.name="MasonryDetail_%d"%row.surface
		high.mesh=row.result.flat if normal_only else row.result.detail;high.set_meta("mathdot_masonry_bake",true)
		row.source.add_child(high,true)
		if owner_node!=null:high.owner=owner_node
	return {"ok":true,"patches":pending.size(),"triangles":tris,"estimated_bytes":bytes}
