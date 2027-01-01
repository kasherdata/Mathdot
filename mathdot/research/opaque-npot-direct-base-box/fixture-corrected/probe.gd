extends SceneTree
const Helper=preload("res://opaque_box.gd")
const DIMS:=[Vector2i(15,17),Vector2i(31,29),Vector2i(63,47),Vector2i(95,73),Vector2i(101,59),Vector2i(17,9),Vector2i(13,17),Vector2i(32,64),Vector2i(16,8),Vector2i(45,1),Vector2i(1,63),Vector2i(24,27),Vector2i(18,14)]
const PATTERNS:=["constant","ramp","thin_diagonal","edge","impulse","checker","sine","random"]
var failures:=0
var checks:=0
var rows:Array=[]
var lut:=PackedFloat64Array()
var all_count:=0
var all_old_sq:=0.0
var all_new_sq:=0.0
var all_worse:=0
var all_changed:=0
var oracle_mismatches:=0
func _initialize():
	call_deferred("run")
func need(ok:bool,label:String,detail:Variant=null):
	checks+=1
	if not ok:
		failures+=1
		push_error("NPOT_NATIVE_FAIL "+label+" "+str(detail))
func channel(w:int,h:int,pat:int)->PackedByteArray:
	var r:=PackedByteArray()
	r.resize(w*h)
	var seed:int=123456789
	for y in range(h):
		for x in range(w):
			var v:=0
			match pat:
				0:v=128
				1:v=roundi(255.0*(float(x)+.5)/float(w))
				2:v=245 if absf(float(x)/float(w)-float(y)/float(h))<.022 else 30
				3:v=240 if float(x)/float(w)+.3*float(y)/float(h)>.61 else 12
				4:v=255 if x==floori(.72*w) and y==floori(.43*h) else 0
				5:v=255 if ((x+y)&1)!=0 else 0
				6:v=roundi(127.5+110.0*sin(float(x)*.61+float(y)*.39))
				7:
					seed=(seed*1664525+1013904223)&0xffffffff
					v=seed>>24
			r[y*w+x]=v
	return r
func make_rgb(w:int,h:int,p:int)->PackedByteArray:
	var a:=channel(w,h,p)
	var b:=channel(w,h,(p+3)%8)
	var c:=channel(w,h,(p+5)%8)
	var data:=PackedByteArray()
	data.resize(w*h*3)
	for i in range(w*h):
		data[i*3]=a[i]
		data[i*3+1]=b[i]
		data[i*3+2]=c[i]
	return data
# Independent direct base integer-overlap oracle, not the candidate SAT.
# Each weight numerator is exact integer; only sRGB LUT and sum are real.
func oracle(base:PackedByteArray,w:int,h:int,W:int,H:int,x:int,y:int,c:int)->float:
	var left:=x*w
	var right:=(x+1)*w
	var top:=y*h
	var bottom:=(y+1)*h
	var weighted:=0.0
	for sy in range(floori(float(top)/H),floori(float(bottom-1)/H)+1):
		var wy:=mini(bottom,(sy+1)*H)-maxi(top,sy*H)
		for sx in range(floori(float(left)/W),floori(float(right-1)/W)+1):
			var wx:=mini(right,(sx+1)*W)-maxi(left,sx*W)
			weighted+=float(wx*wy)*lut[base[(sy*w+sx)*3+c]]
	return weighted/float(w*h)
func oracle_code(light:float)->int:
	var encoded_light:float=Color(light,0.0,0.0,1.0).linear_to_srgb().r
	return int(clampf(floor(encoded_light*255.0+0.5),0.0,255.0))
func label(w:int,h:int,p:int)->String:
	return str(w)+"x"+str(h)+"_"+PATTERNS[p]
func compare_case(w:int,h:int,p:int):
	var name:=label(w,h,p)
	var src_bytes:=make_rgb(w,h,p)
	var src:=Image.create_from_data(w,h,false,Image.FORMAT_RGB8,src_bytes)
	var native:=Image.create_from_data(w,h,false,Image.FORMAT_RGB8,src_bytes)
	need(native.generate_mipmaps(false,false,.5,true,true)==OK,name+" actual native mip generation")
	var prepared:Dictionary=Helper.prepare(src,true)
	var first:int=Helper.first_misaligned(w,h)
	var expected_status:="aligned_native_fallback" if first<0 else "prepared"
	need(prepared.get("status")==expected_status,name+" helper status",prepared.get("status"))
	var image:=prepared.get("image") as Image
	if image==null:
		return
	need(not src.has_mipmaps() and src.get_data()==src_bytes,name+" original untouched")
	var a:=native.get_data()
	var b:=image.get_data()
	need(image.get_format()==Image.FORMAT_RGB8 and image.get_size()==Vector2i(w,h) and image.get_mipmap_count()==native.get_mipmap_count() and b.size()==a.size(),name+" same native format/dimensions/mip count/bytes")
	need(a.slice(0,w*h*3)==src_bytes and b.slice(0,w*h*3)==src_bytes,name+" actual mip0 byte identity")
	if first<0:
		need(a==b,name+" entire aligned raw identity")
	for level in range(1,native.get_mipmap_count()+1):
		var W:=maxi(1,w>>level)
		var H:=maxi(1,h>>level)
		var ofs:=native.get_mipmap_offset(level)
		var bytes:=W*H*3
		var old_level:=a.slice(ofs,ofs+bytes)
		var new_level:=b.slice(ofs,ofs+bytes)
		need(image.get_mipmap_offset(level)==ofs and old_level.size()==bytes and new_level.size()==bytes,name+" level offset "+str(level))
		var must_equal:=first<0 or level<first
		if must_equal:
			need(old_level==new_level,name+" unchanged prefix raw bytes "+str(level))
		var old_sq:=0.0
		var new_sq:=0.0
		var max_old:=0.0
		var max_new:=0.0
		var wrong:=0
		var worse:=0
		var changed:=0
		for y in range(H):
			for x in range(W):
				for c in range(3):
					var idx:=(y*W+x)*3+c
					var exact:=oracle(src_bytes,w,h,W,H,x,y,c)
					var expected:=oracle_code(exact)
					var old_code:=old_level[idx]
					var new_code:=new_level[idx]
					if old_code!=new_code:
						changed+=1
					if not must_equal and new_code!=expected:
						wrong+=1
					var eo:=absf(lut[old_code]-exact)
					var en:=absf(lut[new_code]-exact)
					if en>eo+1e-12:
						worse+=1
					old_sq+=eo*eo
					new_sq+=en*en
					max_old=maxf(max_old,eo)
					max_new=maxf(max_new,en)
		need(wrong==0,name+" modified mip exact independent encoded oracle "+str(level),wrong)
		all_count+=bytes
		all_old_sq+=old_sq
		all_new_sq+=new_sq
		all_worse+=worse
		all_changed+=changed
		oracle_mismatches+=wrong
		rows.append({"case":name,"mip":level,"dim":[W,H],"first_misaligned":first,"components":bytes,"baseline_rmse":sqrt(old_sq/bytes),"candidate_rmse":sqrt(new_sq/bytes),"baseline_max":max_old,"candidate_max":max_new,"changed_codes":changed,"worse_components":worse,"encoded_oracle_mismatches":wrong,"baseline_hex_sha256":old_level.hex_encode().sha256_text(),"candidate_hex_sha256":new_level.hex_encode().sha256_text()})
func impulse_witness():
	var data:=PackedByteArray()
	data.resize(45)
	data.fill(0)
	for c in range(3):
		data[4*3+c]=255
	var src:=Image.create_from_data(15,1,false,Image.FORMAT_RGB8,data)
	var base:=Image.create_from_data(15,1,false,Image.FORMAT_RGB8,data)
	need(base.generate_mipmaps(false,false,.5,true,true)==OK,"native impulse baseline")
	var r:Dictionary=Helper.prepare(src,true)
	var candidate:=r.get("image") as Image
	if candidate==null:
		need(false,"native impulse candidate")
		return
	var a:=base.get_data()
	var b:=candidate.get_data()
	var off:=base.get_mipmap_offset(2)
	var old_codes:=[int(a[off]),int(a[off+3]),int(a[off+6])]
	var new_codes:=[int(b[off]),int(b[off+3]),int(b[off+6])]
	need(old_codes[1]>0,"actual native adjacent impulse leakage positive",old_codes)
	need(new_codes==[oracle_code(.2),0,0],"actual direct footprint impulse no leakage",new_codes)
	rows.append({"impulse_15_7_3":{"baseline_codes":old_codes,"candidate_codes":new_codes,"expected_linear":[.2,0,0]}})
func fractional_corner_witness():
	# Independent hand-built SAT for a constant 2x2 channel. A doubly
	# fractional prefix must include the corner with u*v, not u alone.
	var pixels:=PackedByteArray()
	pixels.resize(12)
	pixels.fill(128)
	var L:=lut[128]
	var sat:=PackedFloat64Array([0,0,0,0,L,2*L,0,2*L,4*L])
	var measured:=Helper.prefix(sat,pixels,lut,2,2,0,1.25,1.5)
	var expected:=L*1.25*1.5
	need(absf(measured-expected)<=1e-12,"native fractional SAT corner analytical oracle",{"actual":measured,"expected":expected})
	var solid:=PackedByteArray()
	solid.resize(31*29*3)
	for i in range(31*29):
		solid[i*3]=64
		solid[i*3+1]=128
		solid[i*3+2]=255
	var src:=Image.create_from_data(31,29,false,Image.FORMAT_RGB8,solid)
	var prepared:Dictionary=Helper.prepare(src,true)
	var im:=prepared.get("image") as Image
	need(prepared.get("status")=="prepared" and im!=null,"actual doubly-fractional solid RGB candidate")
	if im==null:
		return
	var packed:=im.get_data()
	var constant_ok:=true
	for i in range(0,packed.size(),3):
		constant_ok=constant_ok and packed[i]==64 and packed[i+1]==128 and packed[i+2]==255
	need(constant_ok,"actual solid RGB all mip bytes identity")
func refusal_controls():
	var opaque:=Image.create(4,4,false,Image.FORMAT_RGB8)
	var alpha:=Image.create(4,4,false,Image.FORMAT_RGBA8)
	var oversized:=Image.create(2049,1,false,Image.FORMAT_RGB8)
	need(Helper.prepare(null,true).get("status")=="refused_format_or_semantics","null refusal")
	need(Helper.prepare(opaque,false).get("status")=="refused_format_or_semantics","unknown authored semantics refusal")
	need(Helper.prepare(alpha,true).get("status")=="refused_format_or_semantics","alpha refusal")
	need(Helper.prepare(oversized,true).get("status")=="refused_budget","dimension budget refusal")
	need(opaque.generate_mipmaps(false,false,.5,true,true)==OK,"existing authored mip fixture")
	need(Helper.prepare(opaque,true).get("status")=="refused_format_or_semantics","existing mip refusal")
func run():
	lut.resize(256)
	for i in range(256):
		lut[i]=Color(float(i)/255.0,0.0,0.0).srgb_to_linear().r
	refusal_controls()
	fractional_corner_witness()
	for dim in DIMS:
		for p in range(PATTERNS.size()):
			compare_case(dim.x,dim.y,p)
	impulse_witness()
	need(all_count==158544,"all actual RGB mip components",all_count)
	need(all_count>0 and all_new_sq<all_old_sq*.25 and all_changed>0,"native positive aggregate improvement")
	var denom:=maxi(1,all_count)
	print("NATIVE_OPAQUE_NPOT_BOX="+JSON.stringify({"checks":checks,"failures":failures,"components":all_count,"baseline_rmse":sqrt(all_old_sq/denom),"candidate_rmse":sqrt(all_new_sq/denom),"changed_codes":all_changed,"worse_components":all_worse,"encoded_oracle_mismatches":oracle_mismatches,"rows":rows}))
	quit(1 if failures else 0)
