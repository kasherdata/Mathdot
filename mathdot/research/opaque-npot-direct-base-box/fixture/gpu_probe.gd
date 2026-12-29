extends SceneTree
const Helper=preload("res://opaque_box.gd")
const SHAPES:=[Vector2i(31,29),Vector2i(63,47),Vector2i(95,73),Vector2i(32,64)]
const SIDE:=64
const N:=SIDE*SIDE
const CENTER_QUERIES:=2048
const CENTER_TOL:=.003
const FILTER_TOL:=.007
var failures:=0
var checks:=0
var rows:Array=[]
var lut:=PackedFloat64Array()
var viewport:SubViewport
var mat:ShaderMaterial
var rng_state:int=178234
func _initialize():
	call_deferred("run")
func need(ok:bool,label:String,data:Variant=null):
	checks+=1
	if not ok:
		failures+=1
		push_error("NPOT_GPU_FAIL "+label+" "+str(data))
func rand01()->float:
	rng_state=(rng_state*1664525+1013904223)&0xffffffff
	return float(rng_state)/4294967296.0
func source_bytes(w:int,h:int,index:int)->PackedByteArray:
	var a:=PackedByteArray()
	a.resize(w*h*3)
	for y in range(h):
		for x in range(w):
			var fx:=float(x)/float(w)
			var fy:=float(y)/float(h)
			var r:=240 if fx+.3*fy>.61 else 12
			var g:=245 if absf(fx-fy)<.035 else 30
			var b:=255 if x==floori(.72*w) and y==floori(.43*h) else 0
			if index==1:
				r=roundi(127.5+110.0*sin(x*.61+y*.39))
				g=roundi(rand01()*255.0)
				b=255 if ((x+y)&1)!=0 else 0
			elif index==2:
				b=roundi(rand01()*255.0)
			var i:=(y*w+x)*3
			a[i]=r
			a[i+1]=g
			a[i+2]=b
	return a
func make_queries(w:int,h:int,last:int,first:int)->PackedFloat32Array:
	var q:=PackedFloat32Array()
	q.resize(N*4)
	var start:=maxi(0,first) if first>=0 else 0
	for i in range(N):
		var u:=0.0
		var v:=0.0
		var lod:=0.0
		if i<CENTER_QUERIES:
			var level:=start+i%maxi(1,last-start+1)
			var W:=maxi(1,w>>level)
			var H:=maxi(1,h>>level)
			var x:=mini(W-1,floori(rand01()*W))
			var y:=mini(H-1,floori(rand01()*H))
			u=(float(x)+.5)/W
			v=(float(y)+.5)/H
			lod=float(level)
		else:
			u=-.45+1.9*rand01()
			v=-.45+1.9*rand01()
			lod=-.2+(float(last)+.9)*rand01()
		q[i*4]=u
		q[i*4+1]=v
		q[i*4+2]=lod
		q[i*4+3]=0.0
	return q
func ideal_levels(base:PackedByteArray,w:int,h:int,last:int)->Array:
	var levels:Array=[]
	for l in range(last+1):
		var W:=maxi(1,w>>l)
		var H:=maxi(1,h>>l)
		var values:=PackedFloat64Array()
		values.resize(W*H*3)
		# Independent brute base-cell integer-overlap integral.
		for y in range(H):
			var top:=y*h
			var bottom:=(y+1)*h
			for x in range(W):
				var left:=x*w
				var right:=(x+1)*w
				# Accumulate each channel as double scalar, not Vector3 float.
				var r:=0.0
				var g:=0.0
				var b:=0.0
				for sy in range(floori(float(top)/H),floori(float(bottom-1)/H)+1):
					var wy:=mini(bottom,(sy+1)*H)-maxi(top,sy*H)
					for sx in range(floori(float(left)/W),floori(float(right-1)/W)+1):
						var wx:=mini(right,(sx+1)*W)-maxi(left,sx*W)
						var j:=(sy*w+sx)*3
						var weight:=float(wx*wy)
						r+=weight*lut[base[j]]
						g+=weight*lut[base[j+1]]
						b+=weight*lut[base[j+2]]
				var i:=(y*W+x)*3
				values[i]=r/float(w*h)
				values[i+1]=g/float(w*h)
				values[i+2]=b/float(w*h)
		levels.append(values)
	return levels
func decoded_levels(image:Image,wrong:bool=false)->Array:
	var data:=image.get_data()
	var w:=image.get_width()
	var h:=image.get_height()
	var levels:Array=[]
	for l in range(image.get_mipmap_count()+1):
		var W:=maxi(1,w>>l)
		var H:=maxi(1,h>>l)
		var offset:=image.get_mipmap_offset(l)
		var a:=PackedFloat64Array()
		a.resize(W*H*3)
		for i in range(a.size()):
			a[i]=float(data[offset+i])/255.0 if wrong else lut[data[offset+i]]
		levels.append(a)
	return levels
func bilinear(level:PackedFloat64Array,W:int,H:int,u:float,v:float,c:int,repeat:bool)->float:
	var sx:=u*W-.5
	var sy:=v*H-.5
	var x:=floori(sx)
	var y:=floori(sy)
	var fx:=sx-float(x)
	var fy:=sy-float(y)
	var x0:=posmod(x,W) if repeat else clampi(x,0,W-1)
	var x1:=posmod(x+1,W) if repeat else clampi(x+1,0,W-1)
	var y0:=posmod(y,H) if repeat else clampi(y,0,H-1)
	var y1:=posmod(y+1,H) if repeat else clampi(y+1,0,H-1)
	# posmod integer overload may be Variant; force explicit integer indices.
	var i00:=(int(y0)*W+int(x0))*3+c
	var i10:=(int(y0)*W+int(x1))*3+c
	var i01:=(int(y1)*W+int(x0))*3+c
	var i11:=(int(y1)*W+int(x1))*3+c
	return lerpf(lerpf(level[i00],level[i10],fx),lerpf(level[i01],level[i11],fx),fy)
func sample_tri(levels:Array,w:int,h:int,u:float,v:float,lod:float,c:int,repeat:bool)->float:
	var clamped:=clampf(lod,0.0,float(levels.size()-1))
	var l:=floori(clamped)
	var m:=mini(l+1,levels.size()-1)
	var f:=clamped-float(l)
	return lerpf(bilinear(levels[l],maxi(1,w>>l),maxi(1,h>>l),u,v,c,repeat),bilinear(levels[m],maxi(1,w>>m),maxi(1,h>>m),u,v,c,repeat),f)
func setup()->bool:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_rendering_device()==null or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		need(false,"actual Forward+ Vulkan window required")
		return false
	viewport=SubViewport.new()
	viewport.size=Vector2i(SIDE,SIDE)
	viewport.use_hdr_2d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.transparent_bg=false
	root.add_child(viewport)
	var rect:=ColorRect.new()
	rect.size=Vector2(SIDE,SIDE)
	var s:=Shader.new()
	s.code="""shader_type canvas_item;
render_mode unshaded;
uniform sampler2D query_tex:filter_nearest,repeat_disable;
uniform sampler2D clamp_tex:source_color,filter_linear_mipmap,repeat_disable;
uniform sampler2D repeat_tex:source_color,filter_linear_mipmap,repeat_enable;
uniform sampler2D wrong_tex:filter_linear_mipmap,repeat_disable;
uniform int mode;
void fragment(){
	vec4 q=texelFetch(query_tex,ivec2(FRAGCOORD.xy),0);
	vec2 sz=vec2(textureSize(clamp_tex,0));
	float footprint=exp2(q.z);
	vec2 dx=vec2(footprint/sz.x,0.0);
	vec2 dy=vec2(0.0,footprint/sz.y);
	vec3 value;
	if(mode==0){value=textureLod(clamp_tex,q.xy,q.z).rgb;}
	else if(mode==1){value=textureLod(repeat_tex,q.xy,q.z).rgb;}
	else if(mode==2){value=textureGrad(clamp_tex,q.xy,dx,dy).rgb;}
	else if(mode==3){value=textureGrad(repeat_tex,q.xy,dx,dy).rgb;}
	else{value=textureLod(wrong_tex,q.xy,q.z).rgb;}
	COLOR=vec4(value,1.0);
}"""
	mat=ShaderMaterial.new()
	mat.shader=s
	rect.material=mat
	viewport.add_child(rect)
	return true
func capture(texture:ImageTexture,mode:int)->Image:
	mat.set_shader_parameter("clamp_tex",texture)
	mat.set_shader_parameter("repeat_tex",texture)
	mat.set_shader_parameter("wrong_tex",texture)
	mat.set_shader_parameter("mode",mode)
	for i in range(16):
		await process_frame
		await RenderingServer.frame_post_draw
	var im:=viewport.get_texture().get_image()
	if im==null or im.get_size()!=Vector2i(SIDE,SIDE) or im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
		need(false,"actual HDR native readback")
		return null
	return im
func metrics(im:Image,levels:Array,ideal:Array,q:PackedFloat32Array,w:int,h:int,mode:int,tag:String)->Dictionary:
	if im==null:
		return {}
	var repeat:=mode==1 or mode==3
	var sq:=0.0
	var max_error:=0.0
	var max_center:=0.0
	var max_ideal:=0.0
	var native_sq:=0.0
	var over:=0
	var finite:=true
	for i in range(N):
		var got:=im.get_pixel(i%SIDE,floori(float(i)/SIDE))
		var values:=[got.r,got.g,got.b]
		for c in range(3):
			var actual:float=values[c]
			var prediction:=sample_tri(levels,w,h,q[i*4],q[i*4+1],q[i*4+2],c,repeat)
			var exact:=sample_tri(ideal,w,h,q[i*4],q[i*4+1],q[i*4+2],c,repeat)
			var d:=absf(actual-prediction)
			var e:=absf(actual-exact)
			finite=finite and is_finite(actual)
			max_error=maxf(max_error,d)
			if i<CENTER_QUERIES:
				max_center=maxf(max_center,d)
			if d>FILTER_TOL or (i<CENTER_QUERIES and d>CENTER_TOL):
				over+=1
			max_ideal=maxf(max_ideal,e)
			native_sq+=d*d
			sq+=e*e
	need(finite and over==0,tag+" GPU vs actual uploaded-chain independent oracle",{"max":max_error,"center":max_center,"over":over})
	var r:={"mode":mode,"tag":tag,"queries":N,"native_rmse":sqrt(native_sq/(3*N)),"native_max":max_error,"center_max":max_center,"ideal_rmse":sqrt(sq/(3*N)),"ideal_max":max_ideal,"ideal_sq":sq,"readback_hex_sha256":im.get_data().hex_encode().sha256_text()}
	rows.append(r)
	return r
func max_delta(a:Image,b:Image)->float:
	if a==null or b==null:
		return -1.0
	var maxd:=0.0
	for y in range(SIDE):
		for x in range(SIDE):
			var p:=a.get_pixel(x,y)
			var q:=b.get_pixel(x,y)
			maxd=maxf(maxd,maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b))))
	return maxd
func run():
	if not setup():
		quit(2)
		return
	for i in range(256):
		lut.append(Color(float(i)/255.0,0,0).srgb_to_linear().r)
	var old_sq:=0.0
	var new_sq:=0.0
	var count:=0
	var shape_count:=0
	for k in range(SHAPES.size()):
		var shape:Vector2i=SHAPES[k]
		var w:int=shape.x
		var h:int=shape.y
		var tag:=str(w)+"x"+str(h)
		var bytes:=source_bytes(w,h,k)
		var original:=Image.create_from_data(w,h,false,Image.FORMAT_RGB8,bytes)
		var adjacent:=Image.create_from_data(w,h,false,Image.FORMAT_RGB8,bytes)
		need(adjacent.generate_mipmaps(false,false,.5,true,true)==OK,tag+" native baseline")
		var out:Dictionary=Helper.prepare(original,true)
		var candidate:=out.get("image") as Image
		var first:=Helper.first_misaligned(w,h)
		need(candidate!=null and out.get("status")==("prepared" if first>=0 else "aligned_native_fallback"),tag+" native helper")
		if candidate==null:
			continue
		need(candidate.get_data().size()==adjacent.get_data().size() and candidate.get_format()==Image.FORMAT_RGB8 and candidate.get_mipmap_count()==adjacent.get_mipmap_count(),tag+" actual mip storage unchanged")
		if first<0:
			need(candidate.get_data()==adjacent.get_data(),tag+" aligned actual image byte identity")
		else:
			need(candidate.get_data()!=adjacent.get_data(),tag+" authored mip code change positive")
		var last:=adjacent.get_mipmap_count()
		var q:=make_queries(w,h,last,first)
		var query_image:=Image.create_from_data(SIDE,SIDE,false,Image.FORMAT_RGBAF,q.to_byte_array())
		var query_tex:=ImageTexture.create_from_image(query_image)
		mat.set_shader_parameter("query_tex",query_tex)
		var a:=ImageTexture.create_from_image(adjacent)
		var b:=ImageTexture.create_from_image(candidate)
		var ideal:=ideal_levels(bytes,w,h,last)
		var da:=decoded_levels(adjacent)
		var db:=decoded_levels(candidate)
		var wrong:=decoded_levels(candidate,true)
		var lod_new:Image
		for mode in range(4):
			var old:=await capture(a,mode)
			var newer:=await capture(b,mode)
			if mode==0:
				lod_new=newer
			if old==null or newer==null:
				continue
			var r0:=metrics(old,da,ideal,q,w,h,mode,tag+" adjacent")
			var r1:=metrics(newer,db,ideal,q,w,h,mode,tag+" direct")
			if first<0:
				need(old.get_data()==newer.get_data(),tag+" aligned actual HDR raw identity mode "+str(mode))
			else:
				old_sq+=float(r0.get("ideal_sq",0.0))
				new_sq+=float(r1.get("ideal_sq",0.0))
				count+=N*3
				need(max_delta(old,newer)>.001,tag+" actual GPU mip difference positive mode "+str(mode),max_delta(old,newer))
		var repeat_capture:=await capture(b,0)
		need(lod_new!=null and repeat_capture!=null and lod_new.get_data()==repeat_capture.get_data(),tag+" repeated actual HDR raw identity")
		var bad:=await capture(b,4)
		if bad!=null:
			metrics(bad,wrong,ideal,q,w,h,4,tag+" intentionally non-sRGB wrong-semantic control")
			need(max_delta(lod_new,bad)>.1,tag+" actual sRGB source_color control positive",max_delta(lod_new,bad))
		shape_count+=1
	need(shape_count==4 and count==3*4*N*3,"complete actual GPU comparison",{"shape_count":shape_count,"components":count})
	need(count>0 and new_sq<old_sq*.8,"aggregate GPU authored-box fidelity positive",{"baseline_sq":old_sq,"candidate_sq":new_sq})
	print("NATIVE_OPAQUE_NPOT_GPU="+JSON.stringify({"failures":failures,"checks":checks,"device":RenderingServer.get_video_adapter_name(),"compared_components":count,"baseline_ideal_rmse":sqrt(old_sq/maxi(1,count)),"candidate_ideal_rmse":sqrt(new_sq/maxi(1,count)),"rows":rows}))
	quit(1 if failures else 0)
