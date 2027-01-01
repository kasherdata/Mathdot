@tool
extends RefCounted
## Small closed-grid decorative terrain authoring model. Not real-world hydrology.
const OFFSETS:=[Vector2i(-1,0),Vector2i(1,0),Vector2i(0,-1),Vector2i(0,1)]
static func make_heights(n:int,extent:float,seed_value:int,heightmap:Image=null)->PackedFloat64Array:
	var h:=PackedFloat64Array();h.resize(n*n)
	var noise:=FastNoiseLite.new();noise.seed=seed_value;noise.frequency=.30;noise.fractal_octaves=4
	for y in n:
		for x in n:
			var p:=Vector2(x,y)/(n-1)*extent-Vector2.ONE*extent*.5
			if heightmap:
				var px:=roundi(float(x)/(n-1)*(heightmap.get_width()-1))
				var py:=roundi(float(y)/(n-1)*(heightmap.get_height()-1))
				h[y*n+x]=float(heightmap.get_pixel(px,py).r)*3.0
			else:
				h[y*n+x]=1.55*exp(-(p.x*p.x+p.y*p.y)*.029)+.55*noise.get_noise_2d(p.x,p.y)+.15*sin(p.y*.9)
	return h

static func erosion(original:PackedFloat64Array,n:int,iterations:int,rain:float=.014)->Dictionary:
	if n<3 or n>257 or original.size()!=n*n or iterations<0 or iterations>200 or rain<0:return {"ok":false}
	var h:=original.duplicate()
	var water:=PackedFloat64Array();water.resize(n*n)
	var sediment:=PackedFloat64Array();sediment.resize(n*n)
	var flow:=PackedFloat64Array();flow.resize(n*n)
	var total_rain:=0.0
	var evaporated:=0.0
	var min_water:=0.0
	var initial:=0.0
	for v in h:
		if not is_finite(v):return {"ok":false}
		initial+=v
	for _iter in iterations:
		var dw:=PackedFloat64Array();dw.resize(n*n)
		var ds:=PackedFloat64Array();ds.resize(n*n)
		var local_out:=PackedFloat64Array();local_out.resize(n*n)
		var local_slope:=PackedFloat64Array();local_slope.resize(n*n)
		for k in n*n:
			water[k]+=rain;total_rain+=rain
		for y in n:
			for x in n:
				var k:=y*n+x
				var neighbors:=PackedInt32Array();var drops:=PackedFloat64Array()
				var sum_drop:=0.0
				for off:Vector2i in OFFSETS:
					var q:=Vector2i(x,y)+off
					if q.x<0 or q.x>=n or q.y<0 or q.y>=n:continue
					var j:=q.y*n+q.x
					var drop:=maxf(0,h[k]+water[k]-h[j]-water[j])
					if drop>0:
						neighbors.append(j);drops.append(drop);sum_drop+=drop
				if sum_drop<=1e-12 or water[k]<=1e-12:continue
				var out:=minf(.45*water[k],.35*sum_drop)
				local_out[k]=out;local_slope[k]=sum_drop/float(neighbors.size())
				flow[k]+=out
				for i in neighbors.size():
					var w:=out*drops[i]/sum_drop
					var s:=sediment[k]*w/water[k]
					dw[k]-=w;dw[neighbors[i]]+=w
					ds[k]-=s;ds[neighbors[i]]+=s
		for k in n*n:
			water[k]=maxf(0,water[k]+dw[k]);sediment[k]=maxf(0,sediment[k]+ds[k])
			# Bounded illustrative carrying capacity; conserve solid material pairwise.
			var capacity:=2.4*local_out[k]*local_slope[k]
			var amount:=clampf((capacity-sediment[k])*.45,-sediment[k],minf(.012,maxf(0,h[k]-(original[k]-.25))))
			h[k]-=amount;sediment[k]+=amount
			var evap:=water[k]*.12
			water[k]-=evap;evaporated+=evap
			min_water=minf(min_water,water[k])
	var final_solid:=0.0;var final_water:=0.0;var max_change:=0.0
	for k in n*n:
		h[k]+=sediment[k]
		final_solid+=h[k];final_water+=water[k]
		max_change=maxf(max_change,absf(h[k]-original[k]))
	return {"ok":true,"height":h,"flow":flow,"solid_error":final_solid-initial,"water_error":final_water+evaporated-total_rain,"min_water":min_water,"max_change":max_change}

static func sample(h:PackedFloat64Array,n:int,extent:float,p:Vector2)->float:
	var q:Vector2=(p/extent+Vector2.ONE*.5)*(n-1)
	q=q.clamp(Vector2.ZERO,Vector2.ONE*(n-1))
	var x:=mini(floori(q.x),n-2);var y:=mini(floori(q.y),n-2)
	var dx:=q.x-x;var dy:=q.y-y
	var a:=h[y*n+x];var b:=h[y*n+x+1];var c:=h[(y+1)*n+x];var d:=h[(y+1)*n+x+1]
	if dx+dy<=1:return a+(b-a)*dx+(c-a)*dy
	return d+(c-d)*(1-dx)+(b-d)*(1-dy)

static func make_masks(h:PackedFloat64Array,flow:PackedFloat64Array,n:int,extent:float,contact_rects:Array[Rect2],blend:bool,seed_value:int)->Dictionary:
	var image:=Image.create_empty(n,n,false,Image.FORMAT_RGBA8)
	var weights:=PackedVector3Array();weights.resize(n*n)
	var max_flow:=0.0
	for f in flow:max_flow=maxf(max_flow,f)
	var dx:=extent/(n-1)
	var noise:=FastNoiseLite.new();noise.seed=seed_value+81;noise.frequency=.48
	for y in n:
		for x in n:
			var i:=y*n+x
			var p:=Vector2(x,y)*dx-Vector2.ONE*extent*.5
			var slope:=Vector2(h[y*n+mini(n-1,x+1)]-h[y*n+maxi(0,x-1)],h[mini(n-1,y+1)*n+x]-h[maxi(0,y-1)*n+x]).length()/(2*dx)
			var contact:=0.0
			if blend:
				for r in contact_rects:
					var closest:=p.clamp(r.position,r.end)
					contact=maxf(contact,1.0-smoothstep(.12,1.25,p.distance_to(closest)))
			var drainage:=flow[i]/maxf(1e-12,max_flow) if flow.size()==h.size() else 0.0
			var variegation:=noise.get_noise_2d(p.x,p.y)*.5+.5
			var gravel:=clampf(slope*.67+drainage*.22+contact*.29,0,1)
			var soil:=clampf(.16+.2*variegation+.35*drainage+.48*contact,0,1)*(1-gravel)
			var grass:=maxf(0,1-gravel-soil)
			weights[i]=Vector3(soil,gravel,grass)
			image.set_pixel(x,y,Color(soil,gravel,grass,drainage))
	return {"image":image,"weights":weights}

static func surface(h:PackedFloat64Array,n:int,extent:float,masks:PackedVector3Array)->ArrayMesh:
	var verts:=PackedVector3Array();var cols:=PackedColorArray();var uv:=PackedVector2Array();var indices:=PackedInt32Array()
	for y in n:
		for x in n:
			var i:=y*n+x;var p:=Vector2(x,y)/(n-1)
			verts.append(Vector3((p.x-.5)*extent,h[i],(p.y-.5)*extent))
			uv.append(p)
			var w:=masks[i]
			cols.append(Color(.29,.20,.12)*w.x+Color(.36,.34,.31)*w.y+Color(.19,.33,.115)*w.z)
	for y in range(n-1):
		for x in range(n-1):
			var a:=y*n+x;var b:=a+1;var c:=a+n;var d:=c+1
			indices.append_array(PackedInt32Array([a,b,c,b,d,c]))
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in indices:
		st.set_smooth_group(0);st.set_uv(uv[k]);st.set_color(cols[k]);st.add_vertex(verts[k])
	st.generate_normals();st.generate_tangents();st.index()
	var mesh:=st.commit()
	var mat:=StandardMaterial3D.new();mat.vertex_color_use_as_albedo=true;mat.roughness=.93
	mesh.surface_set_material(0,mat)
	return mesh
