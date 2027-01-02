extends RefCounted
## Fixture-only physical height reconstruction of existing licensed texture.
## Texture coordinates and shaded normals remain at original flat world phase.
const SHADER = preload("res://source_phase_pbr.gdshader")
const EPS := .002
const BELOW := -.003
const MAX_CELLS := 14000

static func fail(s:String)->Dictionary:
	return {"ok":false,"error":s}

static func supported(m:StandardMaterial3D)->bool:
	return m!=null and m.uv1_triplanar and m.uv1_world_triplanar and m.albedo_texture!=null and m.normal_enabled and m.normal_texture!=null and m.roughness_texture!=null and m.ao_enabled and m.ao_texture!=null and m.roughness_texture_channel==BaseMaterial3D.TEXTURE_CHANNEL_RED and m.ao_texture_channel==BaseMaterial3D.TEXTURE_CHANNEL_RED and m.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED and m.metallic_texture==null and m.uv1_scale.x>0 and m.uv1_scale.is_equal_approx(Vector3.ONE*m.uv1_scale.x)

# Periodic lowpass box to geometry-addressable frequency. Both maps use the same
# bins; no independent spatial registration or arbitrary phase shift.
static func reduce(im:Image,size:int,normal:bool)->Image:
	if im==null or im.is_empty():return null
	var src:=im.duplicate() as Image
	if src.is_compressed() and src.decompress()!=OK:return null
	if src.get_width()<size or src.get_height()<size:return null
	var dst:=Image.create_empty(size,size,false,Image.FORMAT_RGBAF)
	for y in size:
		var y0:=int(float(y)*src.get_height()/size)
		var y1:=int(float(y+1)*src.get_height()/size)
		for x in size:
			var x0:=int(float(x)*src.get_width()/size)
			var x1:=int(float(x+1)*src.get_width()/size)
			var total:=Color(0,0,0,0)
			for iy in range(y0,y1):
				for ix in range(x0,x1):
					var c:=src.get_pixel(ix,iy)
					if normal:
						var n:=Vector2(c.r*2.0-1.0,c.g*2.0-1.0)
						# Reconstruct positive Z like actual Forward+ shader.
						var z:=sqrt(maxf(1.0-n.length_squared(),1e-6))
						if z>.20:total+=Color(-n.x/z,n.y/z,0,1)
					else:total+=Color(c.r,0,0,1)
			if total.a<1.0:return null
			dst.set_pixel(x,y,Color(total.r/total.a,total.g/total.a,0,1))
	return dst

# Positive physical scale from ordinary +Y/OpenGL normal and original
# height derivatives. Fit in slope units: du/m, dv/m; reject weak/sign-wrong fit.
# Native red displacement has no declared meter scale. Cap limits a *candidate*
# to the available architectural clearance (a reduced fit is explicitly logged).
static func calibrate(height:Image,normal:Image,metres:float,spacing:float,cap:float)->Dictionary:
	if metres<=0 or spacing<=0 or cap<=0:return fail("Invalid calibration units")
	# Nyquist conservative, at least 12 samples per repeat.
	var size:=clampi(int(floor(metres/spacing)),12,48)
	var h:=reduce(height,size,false)
	var n:=reduce(normal,size,true)
	if h==null or n==null:return fail("Height/normal decode")
	var gg:=0.0
	var gn:=0.0
	var nn:=0.0
	var lo:=INF
	var hi:=-INF
	for y in size:
		for x in size:
			var c:=h.get_pixel(x,y).r
			lo=minf(lo,c);hi=maxf(hi,c)
			var d:=Vector2(h.get_pixel((x+1)%size,y).r-h.get_pixel(posmod(x-1,size),y).r,h.get_pixel(x,(y+1)%size).r-h.get_pixel(x,posmod(y-1,size)).r)*float(size)/(2.0*metres)
			var nc:=n.get_pixel(x,y)
			var target:=Vector2(nc.r,nc.g)
			gg+=d.length_squared();gn+=d.dot(target);nn+=target.length_squared()
	if gg<1e-6 or nn<1e-6 or hi-lo<.01:return fail("Insufficient height/normal variation")
	var scale:=gn/gg
	var score:=clampf(gn/sqrt(gg*nn),-1.0,1.0)
	if scale<=0 or not is_finite(scale) or score<.40:return fail("Height/normal slope agreement too weak: %.4f"%score)
	var applied:=minf(scale,cap/(hi-lo))
	return {"ok":true,"source":h,"size":size,"slope_correlation":score,"fitted_m_per_unit":scale,"applied_m_per_unit":applied,"minimum":lo,"maximum":hi,"fitted_relief_m":scale*(hi-lo),"applied_relief_m":applied*(hi-lo),"cap_limited":applied<scale}

static func sample(h:Image,uv:Vector2)->float:
	var size:=h.get_width()
	var p:=Vector2(fposmod(uv.x,1.0),fposmod(uv.y,1.0))*size-Vector2(.5,.5)
	var x:=floori(p.x);var y:=floori(p.y);var tx:=p.x-x;var ty:=p.y-y
	return lerpf(lerpf(h.get_pixel(posmod(x,size),posmod(y,size)).r,h.get_pixel(posmod(x+1,size),posmod(y,size)).r,tx),lerpf(h.get_pixel(posmod(x,size),posmod(y+1,size)).r,h.get_pixel(posmod(x+1,size),posmod(y+1,size)).r,tx),ty)

static func world_height(cal:Dictionary,p:Vector3,n:Vector3,m:StandardMaterial3D)->float:
	var w:=Vector3(pow(absf(n.x),m.uv1_triplanar_sharpness),pow(absf(n.y),m.uv1_triplanar_sharpness),pow(absf(n.z),m.uv1_triplanar_sharpness))
	w/=w.x+w.y+w.z
	var q:=(p*m.uv1_scale+m.uv1_offset)*Vector3(1,-1,1)
	var h:Image=cal.source
	var value:=sample(h,Vector2(q.x,q.y))*w.z+sample(h,Vector2(q.x,q.z))*w.y+sample(h,Vector2(-q.z,q.y))*w.x
	return (value-float(cal.minimum))*float(cal.applied_m_per_unit)

static func phase_material(m:StandardMaterial3D,n:Vector3)->ShaderMaterial:
	var sh:=ShaderMaterial.new()
	sh.shader=SHADER
	var params:Dictionary={"base_color":m.albedo_texture,"source_normal":m.normal_texture,"source_rough":m.roughness_texture,"source_ao":m.ao_texture,"tint":m.albedo_color,"plane_normal":n,"tex_scale":m.uv1_scale,"tex_offset":m.uv1_offset,"blend_sharp":m.uv1_triplanar_sharpness,"rough_factor":m.roughness,"metallic_value":m.metallic,"specular_value":m.metallic_specular,"normal_strength":m.normal_scale,"ao_light":m.ao_light_affect}
	for k in params:sh.set_shader_parameter(k,params[k])
	return sh

static func triangle(st:SurfaceTool,a:Vector3,b:Vector3,c:Vector3,ha:float,hb:float,hc:float,hint:Vector3)->void:
	var n:=(c-a).cross(b-a).normalized()
	if n.dot(hint)<0:
		var v:=b;b=c;c=v
		var h:=hb;hb=hc;hc=h
		n=-n
	for pair in [[a,ha],[b,hb],[c,hc]]:
		st.set_normal(n);st.set_uv2(Vector2(pair[1],0))
		st.add_vertex(pair[0])

# Closed positive relief shell backed by original roof or wall; flat control
# gets identical patch boundaries and base phase. keep_edges allows silhouette
# on roof eave/gable; walls taper to zero at all trim/door boundaries.
static func patch(cal:Dictionary,m:StandardMaterial3D,origin:Vector3,u:Vector3,v:Vector3,size:Vector2,spacing:float,detail:bool,keep_edges:bool)->Dictionary:
	if not cal.get("ok",false) or not supported(m) or size.x<=.10 or size.y<=.10 or spacing<=.0 or absf(u.length()-1)>.00001 or absf(v.length()-1)>.00001 or absf(u.dot(v))>.00001:return fail("Unsupported chart")
	var n:=u.cross(v).normalized()
	var nx:=ceili(size.x/spacing);var ny:=ceili(size.y/spacing)
	if nx*ny>MAX_CELLS:return fail("Chart budget")
	var positions:=PackedVector3Array();var offsets:=PackedFloat32Array()
	var peak:=0.0
	for j in ny+1:
		for i in nx+1:
			var uv:=Vector2(float(i)/nx,float(j)/ny)*size
			var p:=origin+u*uv.x+v*uv.y
			var taper:=smoothstep(0.0,.12,uv.y) if keep_edges else smoothstep(0.0,.12,minf(minf(uv.x,size.x-uv.x),minf(uv.y,size.y-uv.y)))
			var h:=maxf(0.0,world_height(cal,p,n,m))*taper if detail else 0.0
			peak=maxf(peak,h)
			positions.append(p+n*(EPS+h));offsets.append(EPS+h)
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in ny:
		for i in nx:
			var a:=j*(nx+1)+i;var b:=a+1;var c:=a+nx+1;var d:=c+1
			triangle(st,positions[a],positions[b],positions[d],offsets[a],offsets[b],offsets[d],n)
			triangle(st,positions[a],positions[d],positions[c],offsets[a],offsets[d],offsets[c],n)
	st.set_material(phase_material(m,n));var mesh:=st.commit()
	# Closed side/back skin (native unmodified source material, no shader normal
	# substitution on edge faces). These small surfaces are physical depth.
	var rim:=SurfaceTool.new();rim.begin(Mesh.PRIMITIVE_TRIANGLES)
	var boundary:Array[int]=[]
	for i in range(nx+1):boundary.append(i)
	for j in range(1,ny+1):boundary.append(j*(nx+1)+nx)
	for i in range(nx-1,-1,-1):boundary.append(ny*(nx+1)+i)
	for j in range(ny-1,0,-1):boundary.append(j*(nx+1))
	for k in boundary.size():
		var a:int=boundary[k];var b:int=boundary[(k+1)%boundary.size()]
		var pa:=positions[a];var pb:=positions[b]
		var ba:=pa+n*(BELOW-offsets[a]);var bb:=pb+n*(BELOW-offsets[b])
		var side:=(pb-pa).cross(n).normalized()
		triangle(rim,pa,pb,bb,0,0,0,side);triangle(rim,pa,bb,ba,0,0,0,side)
	# Fully subdivide bottom fan along boundary so triangles join side edges.
	var mid:=origin+u*size.x*.5+v*size.y*.5+n*BELOW
	for k in boundary.size():
		var a:int=boundary[k];var b:int=boundary[(k+1)%boundary.size()]
		triangle(rim,mid,positions[a]+n*(BELOW-offsets[a]),positions[b]+n*(BELOW-offsets[b]),0,0,0,-n)
	rim.set_material(m);rim.commit(mesh)
	return {"ok":true,"mesh":mesh,"triangles":nx*ny*2+boundary.size()*3,"peak_m":peak,"cells":nx*ny,"normal":n}
