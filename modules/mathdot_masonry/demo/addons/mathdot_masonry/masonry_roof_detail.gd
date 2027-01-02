@tool
extends RefCounted
## Opt-in offline closed clay-tile overlay and matched ordinary normal-map control.
## Authored roof() dimensions in local metres; doesn't modify base or collision.
const Baker = preload("res://addons/mathdot_masonry/masonry_baker.gd")
const EPS := 0.000001
const MAX_TILES := 512
const MAX_TRIANGLES := 20000

class TileChart:
	var positions := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var tangents := PackedFloat32Array()
	var top_faces: Array = []
	var right: Vector3
	var down: Vector3
	var up: Vector3
	var origin: Vector3
	var rect: Rect2
	var invalid := false
	func _init(r: Vector3, d: Vector3, n: Vector3, o: Vector3, bounds: Rect2) -> void:
		right = r
		down = d
		up = n
		origin = o
		rect = bounds
	func world(p: Vector3) -> Vector3:
		return origin + right * p.x + down * p.y + up * p.z
	func tex(p: Vector3) -> Vector2:
		return (Vector2(p.x,p.y)-rect.position)/rect.size
	func triangle(a: Vector3, b: Vector3, c: Vector3, hint: Vector3, tone: float, top: bool) -> void:
		if invalid:
			return
		var cross := (c-a).cross(b-a)
		if not cross.is_finite() or cross.length_squared()<1e-14:
			invalid=true
			return
		if cross.dot(hint)<0:
			var swap := b
			b=c
			c=swap
			cross=-cross
		var normal_local := cross.normalized()
		var normal := right*normal_local.x+down*normal_local.y+up*normal_local.z
		var tangent := (right-normal*normal.dot(right)).normalized()
		if tangent.length_squared()<.25:
			tangent=(down-normal*normal.dot(down)).normalized()
		for p: Vector3 in [a,b,c]:
			if not p.is_finite():
				invalid=true
				return
			positions.append(world(p))
			normals.append(normal)
			uv.append(tex(p))
			tangents.append_array(PackedFloat32Array([tangent.x,tangent.y,tangent.z,1.0]))
		if top:
			top_faces.append({"points":PackedVector3Array([a,b,c]),"normal":normal_local,"tone":tone})
	func quad(a: Vector3,b: Vector3,c: Vector3,d: Vector3,hint: Vector3,tone:float,top:bool) -> void:
		triangle(a,b,c,hint,tone,top)
		triangle(a,c,d,hint,tone,top)
	func tile(x0: float,x1:float,t0:float,t1:float,peak:float,lip:float,chip:float,chip_index:int,tone:float) -> void:
		var upper: Array[Vector3]=[]
		var lower: Array[Vector3]=[]
		var ub: Array[Vector3]=[]
		var lb: Array[Vector3]=[]
		# Half barrel profile, closed underface. The eave row has authored chipped ends.
		var profile: Array[float]=[.12,.73,1.0,.73,.12]
		for j in 5:
			var x:=lerpf(x0,x1,j*.25)
			var tip:=t1-(chip if j==chip_index else chip*.28 if absi(j-chip_index)==1 else 0.0)
			var z:=.014+peak*profile[j]
			upper.append(Vector3(x,t0,z))
			lower.append(Vector3(x,tip,z+lip))
			ub.append(Vector3(x,t0,-.003))
			lb.append(Vector3(x,tip,-.003))
		for j in 4:
			var k:=j+1
			quad(upper[j],upper[k],lower[k],lower[j],Vector3.BACK,tone,true)
			quad(ub[j],lb[j],lb[k],ub[k],Vector3.FORWARD,tone,false)
			quad(upper[j],ub[j],ub[k],upper[k],Vector3.DOWN,tone,false)
			quad(lower[j],lower[k],lb[k],lb[j],Vector3.UP,tone,false)
		quad(upper[0],lower[0],lb[0],ub[0],Vector3.LEFT,tone,false)
		quad(upper[4],ub[4],lb[4],lower[4],Vector3.RIGHT,tone,false)
	func mesh(mat: Material) -> ArrayMesh:
		var a:=[];a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX]=positions
		a[Mesh.ARRAY_NORMAL]=normals
		a[Mesh.ARRAY_TEX_UV]=uv
		a[Mesh.ARRAY_TANGENT]=tangents
		var m:=ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
		m.surface_set_material(0,mat)
		return m

static func fail(reason:String)->Dictionary:
	return {"ok":false,"error":reason}

static func _material_supported(mat:StandardMaterial3D)->bool:
	# An atlas must not silently discard another normal, roughness, or detail lobe.
	return mat!=null and Baker.fallback_supported(mat) and mat.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED

static func _atlas(chart:TileChart,mat:StandardMaterial3D,res:int,uv_m:float)->Dictionary:
	var albedo:=Image.create_empty(res,res,false,Image.FORMAT_RGBA8)
	var normal:=Image.create_empty(res,res,false,Image.FORMAT_RGBA8)
	normal.fill(Color(.5,.5,1,1))
	var src:Image=mat.albedo_texture.get_image() if mat.albedo_texture else null
	if src!=null and src.is_compressed():
		if src.decompress()!=OK:return fail("Cannot decode tile texture")
	var base:=PackedColorArray()
	base.resize(res*res)
	for y in res:
		for x in res:
			var p:=chart.rect.position+Vector2(x+.5,y+.5)/res*chart.rect.size
			var color:=mat.albedo_color
			if src!=null:
				var q:=p/uv_m*Vector2(mat.uv1_scale.x,mat.uv1_scale.y)+Vector2(mat.uv1_offset.x,mat.uv1_offset.y)
				q=Vector2(fposmod(q.x,1.0),fposmod(q.y,1.0))
				color*=src.get_pixel(mini(int(q.x*src.get_width()),src.get_width()-1),mini(int(q.y*src.get_height()),src.get_height()-1))
			base[y*res+x]=color
			# Matched exposed mortar/backing color in the normal variant.
			albedo.set_pixel(x,y,color)
	var heights:=PackedFloat32Array()
	heights.resize(res*res)
	heights.fill(-INF)
	for face:Dictionary in chart.top_faces:
		var p:PackedVector3Array=face.points
		var tr:=PackedVector2Array([Vector2(p[0].x,p[0].y),Vector2(p[1].x,p[1].y),Vector2(p[2].x,p[2].y)])
		var area:=Baker.signed_area(tr[0],tr[1],tr[2])
		if absf(area)<EPS:continue
		var rect:=Baker.pixel_rect(tr,chart.rect.position,chart.rect.size,res)
		for iy in range(rect.position.y,rect.end.y):
			for ix in range(rect.position.x,rect.end.x):
				var target:=chart.rect.position+Vector2(ix+.5,iy+.5)/res*chart.rect.size
				var lam:=Baker.bary(target,tr)
				if minf(lam.x,minf(lam.y,lam.z))<-EPS:continue
				var z:=p[0].z*lam.x+p[1].z*lam.y+p[2].z*lam.z
				var id:=iy*res+ix
				if z<=heights[id]:continue
				heights[id]=z
				var nn:Vector3=face.normal
				var color:=base[id]
				var k:float=face.tone
				albedo.set_pixel(ix,iy,Color(color.r*k,color.g*k,color.b*k,color.a))
				normal.set_pixel(ix,iy,Color(nn.x*.5+.5,nn.y*.5+.5,nn.z*.5+.5,1))
	var covered:=0
	for h:float in heights:
		if is_finite(h):covered+=1
	albedo.generate_mipmaps()
	normal.generate_mipmaps(true)
	var detail:=mat.duplicate() as StandardMaterial3D
	detail.albedo_color=Color.WHITE
	detail.albedo_texture=ImageTexture.create_from_image(albedo)
	detail.uv1_scale=Vector3.ONE
	detail.uv1_offset=Vector3.ZERO
	var flat:=detail.duplicate() as StandardMaterial3D
	flat.normal_enabled=true
	flat.normal_texture=ImageTexture.create_from_image(normal)
	flat.normal_scale=1.0
	return {"ok":true,"detail":detail,"flat":flat,"covered":covered,"atlas_pixels":res*res,
		"atlas_bytes":albedo.get_data().size()+normal.get_data().size()}

static func _flat(chart:TileChart,mat:Material,extent:Rect2)->ArrayMesh:
	var a:=TileChart.new(chart.right,chart.down,chart.up,chart.origin,chart.rect)
	var r:=extent
	var z:=.003
	a.quad(Vector3(r.position.x,r.position.y,z),Vector3(r.end.x,r.position.y,z),
		Vector3(r.end.x,r.end.y,z),Vector3(r.position.x,r.end.y,z),Vector3.BACK,1.0,false)
	return a.mesh(mat)

## Return two arrays of identical-scale roof charts; no installation/no source mutation.
## Nominal flat control extends to the same authored average 7cm tile overhang;
## shape/silhouette variation remains real geometry only. Ridge cap remains original.
static func build(width:float,depth:float,wall_top:float,pitch_degrees:float,thick:float,eave:float,mat:StandardMaterial3D,
	seed:int=1,tile_width:float=.48,tile_length:float=.44,peak:float=.075,gap:float=.018,uv_m:float=1.0,res:int=512)->Dictionary:
	var v:=[width,depth,wall_top,pitch_degrees,thick,eave,tile_width,tile_length,peak,gap,uv_m]
	for q:float in v:
		if not is_finite(q):return fail("Nonfinite roof")
	if width<.8 or width>30 or depth<.8 or depth>30 or wall_top<.1 or pitch_degrees<10 or pitch_degrees>60 or thick<.02 or thick>.5 or eave<.01 or eave>1 or tile_width<.25 or tile_width>1.2 or tile_length<.25 or tile_length>1.2 or peak<.025 or peak>.14 or gap<.008 or gap>.06 or gap>minf(tile_width,tile_length)*.2 or uv_m<.05 or uv_m>20 or res<128 or res>1024 or not _material_supported(mat):
		return fail("Invalid roof detail dimensions or unsupported material")
	var pitch:=deg_to_rad(pitch_degrees)
	var x:=width*.5+eave
	var len:=(depth*.5+eave)/cos(pitch)
	var ridge:=wall_top+depth*.5*tan(pitch)+thick/cos(pitch)
	var cols:=ceili(2*x/tile_width)
	var rows:=ceili((len-.06)/tile_length)
	if cols<2 or rows<2 or 2*cols*rows>MAX_TILES:return fail("Roof tile budget")
	var dx:=2*x/cols
	var dy:=(len-.06)/rows
	if dx<=gap+.03 or dy<=gap+.03:return fail("Roof seam exceeds tile size")
	# Atlas bounds encompass every explicit tip and gable extension, not just the base slope.
	var bounds:=Rect2(-x-.095,.06,2*x+.190,len-.06+.12)
	var detail_parts:Array=[]
	var flat_parts:Array=[]
	var tri:=0
	var atlas_bytes:=0
	var tile_count:=0
	var chipped:=0
	var sunk:=0
	var eave_min:=INF
	var eave_max:=-INF
	var gable_max:=0.0
	var covered:=0
	var atlas_pixels:=0
	for sign:float in [-1.0,1.0]:
		var u:=Vector3(-sign,0,0)
		var d:=Vector3(0,-sin(pitch),sign*cos(pitch))
		var n:=u.cross(d)
		var chart:=TileChart.new(u,d,n,Vector3(0,ridge,0),bounds)
		for j in rows:
			for i in cols:
				var x0:=-x+i*dx+(gap*.5 if i>0 else 0.0)
				var x1:=-x+(i+1)*dx-(gap*.5 if i<cols-1 else 0.0)
				var t0:=.06+j*dy
				var t1:=.06+(j+1)*dy-(gap if j<rows-1 else 0.0)
				var side_id:=1 if sign>0 else 0
				if i==0:
					var protrusion:=lerpf(.025,.09,Baker.hash01(i,j,40+side_id,seed))
					x0-=protrusion;gable_max=maxf(gable_max,protrusion)
				if i==cols-1:
					var protrusion:=lerpf(.025,.09,Baker.hash01(i,j,41+side_id,seed))
					x1+=protrusion;gable_max=maxf(gable_max,protrusion)
				var chip:=0.0
				var chip_index:=int(Baker.hash01(i,j,49+side_id,seed)*5.0)%5
				if j==rows-1:
					var extension:=lerpf(.038,.112,Baker.hash01(i,j,42+side_id,seed))
					t1+=extension
					# Force deterministic occasional chipped eave tile; no hole in backed slope.
					if (i+side_id*3)%7==3:
						chip=extension*lerpf(.58,.92,Baker.hash01(i,j,43+side_id,seed));chipped+=1
					eave_min=minf(eave_min,extension-chip)
					eave_max=maxf(eave_max,extension)
				var h:=peak*lerpf(.78,1.16,Baker.hash01(i,j,44+side_id,seed))
				if Baker.hash01(i,j,45+side_id,seed)<.13:
					h*=.34;sunk+=1
				var tone:=lerpf(.84,1.10,Baker.hash01(i,j,46+side_id,seed))
				chart.tile(x0,x1,t0,t1,h,.026,chip,chip_index,tone)
				tile_count+=1
		if chart.invalid:return fail("Invalid closed tile geometry")
		var atlas:=_atlas(chart,mat,res,uv_m)
		if not atlas.ok:return atlas
		var mesh:=chart.mesh(atlas.detail)
		# Preserve identical nominal footprint in the normal-only control, except
		# uniform nominal +7cm eave/gable extension; no pitched geometry displacement.
		var flat:=_flat(chart,atlas.flat,Rect2(-x-.06,.06,2*x+.12,len-.06+.07))
		var side_name:="Front" if sign>0 else "Back"
		detail_parts.append({"name":side_name+"ClayTiles","mesh":mesh,"transform":Transform3D.IDENTITY,"patches":[],"triangles":chart.positions.size()/3})
		flat_parts.append({"name":side_name+"NormalTiles","mesh":flat,"transform":Transform3D.IDENTITY,"patches":[],"triangles":2})
		tri+=chart.positions.size()/3
		atlas_bytes+=atlas.atlas_bytes
		covered+=atlas.covered
		atlas_pixels+=atlas.atlas_pixels
	if tri>MAX_TRIANGLES:return fail("Roof detail triangle budget")
	var meta:={"tile_count":tile_count,"chipped_eave_tiles":chipped,"sunken_tiles":sunk,"eave_overhang_min":eave_min,
		"eave_overhang_max":eave_max,"gable_overhang_max":gable_max,"nominal_slope_length":len,"atlas_bytes":atlas_bytes,
		"atlas_covered_pixels":covered,"atlas_pixels":atlas_pixels,"roof_tile_triangles":tri}
	return {"ok":true,"detail":{"ok":true,"parts":detail_parts,"triangles":tri,"meta":meta},
		"flat":{"ok":true,"parts":flat_parts,"triangles":4,"meta":meta},"meta":meta}
