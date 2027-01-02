extends SceneTree
const P=preload("res://source_phase_relief.gd")
var checks:=0
var failures:=0
func check(value:bool,msg:String)->void:
	checks+=1
	if not value:failures+=1;push_error(msg)
func _initialize()->void:
	var res:=128
	var metres:=1.5
	var truth:=.075
	var h:=Image.create_empty(res,res,false,Image.FORMAT_RGBAF)
	var n:=Image.create_empty(res,res,false,Image.FORMAT_RGBAF)
	for y in res:
		for x in res:
			var u:=(x+.5)/res;var v:=(y+.5)/res
			var d:=.5+.25*sin(TAU*u)+.20*cos(TAU*v)
			var gu:=.25*cos(TAU*u)*TAU/metres*truth
			var gv:=-.20*sin(TAU*v)*TAU/metres*truth
			var nn:=Vector3(-gu,gv,1).normalized()
			h.set_pixel(x,y,Color(d,d,d,1))
			n.set_pixel(x,y,Color(nn.x*.5+.5,nn.y*.5+.5,nn.z*.5+.5,1))
	var cal:=P.calibrate(h,n,metres,.09,.10)
	check(cal.ok,"sinusoid fit")
	if not cal.ok:quit(2);return
	check(absf(cal.fitted_m_per_unit-truth)<.004,"calibrated physical scale")
	check(cal.slope_correlation>.99,"slope coherence")
	check(not cal.cap_limited,"no cap")
	var cap:=P.calibrate(h,n,metres,.09,.025)
	check(cap.ok and cap.cap_limited and absf(cap.applied_relief_m-.025)<1e-7,"wall cap")
	var bad:=Image.create_empty(res,res,false,Image.FORMAT_RGBAF);bad.fill(Color(.5,.5,1,1))
	check(not P.calibrate(h,bad,metres,.09,.10).ok,"flat normals reject")
	var reverse:=n.duplicate() as Image
	for y in res:
		for x in res:
			var c:=n.get_pixel(x,y);reverse.set_pixel(x,y,Color(1-c.r,1-c.g,c.b,1))
	check(not P.calibrate(h,reverse,metres,.09,.10).ok,"wrong sign reject")
	var material:=StandardMaterial3D.new();material.uv1_triplanar=true;material.uv1_world_triplanar=true;material.uv1_scale=Vector3.ONE/metres
	material.albedo_texture=ImageTexture.create_from_image(h);material.normal_texture=ImageTexture.create_from_image(n);material.normal_enabled=true
	material.roughness_texture=material.albedo_texture;material.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
	material.ao_texture=material.albedo_texture;material.ao_enabled=true;material.ao_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
	check(P.supported(material),"licensed material subset")
	for axis:Vector3 in [Vector3.UP,Vector3.FORWARD,Vector3.BACK,Vector3(0,cos(.5),sin(.5)),Vector3(0,cos(.5),-sin(.5))]:
		var u:=Vector3.RIGHT;var v:=axis.cross(u)
		var pos:=Vector3(-2.2,1.1,4.25)
		var a:=P.patch(cal,material,pos,u,v,Vector2(2.4,1.7),.09,false,true)
		var b:=P.patch(cal,material,pos,u,v,Vector2(2.4,1.7),.09,true,true)
		check(a.ok and b.ok,"patch")
		if not a.ok or not b.ok:continue
		check(a.triangles==b.triangles and b.peak_m>0 and b.peak_m<=cal.applied_relief_m+1e-6,"same topology/physical height")
		var aa:Array=a.mesh.surface_get_arrays(0)
		var bb:Array=b.mesh.surface_get_arrays(0)
		var ap:PackedVector3Array=aa[Mesh.ARRAY_VERTEX];var bp:PackedVector3Array=bb[Mesh.ARRAY_VERTEX]
		var ah:PackedVector2Array=aa[Mesh.ARRAY_TEX_UV2];var bh:PackedVector2Array=bb[Mesh.ARRAY_TEX_UV2]
		check(ap.size()==bp.size(),"same top geometry")
		for i in ap.size():
			check((ap[i]-axis*ah[i].x).distance_to(bp[i]-axis*bh[i].x)<2e-6,"original world phase preserved")
		for k in ["base_color","source_normal","source_rough","source_ao"]:
			check(a.mesh.surface_get_material(0).get_shader_parameter(k)==b.mesh.surface_get_material(0).get_shader_parameter(k),"original texture identity")
		# Count each geometric edge, after welding to sub-mm lattice; each
		# closed shell edge occurs exactly twice.
		var edges:Dictionary={}
		for si in b.mesh.get_surface_count():
			var arr:Array=b.mesh.surface_get_arrays(si)
			var pts:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
			check(pts.size()%3==0,"triangle array")
			for i in range(0,pts.size(),3):
				for j in 3:
					var av:=pts[i+j];var bv:=pts[i+(j+1)%3]
					var x:=Vector3i((av*100000.0).round());var y:=Vector3i((bv*100000.0).round())
					var key:=str(x)+"|"+str(y) if str(x)<str(y) else str(y)+"|"+str(x)
					edges[key]=int(edges.get(key,0))+1
		for k in edges:check(edges[k]==2,"closed welded shell")
	print("SOURCE_PHASE_CAL ",cal.duplicate())
	print("SOURCE_PHASE_TEST checks=",checks," failures=",failures)
	quit(0 if failures==0 else 2)
