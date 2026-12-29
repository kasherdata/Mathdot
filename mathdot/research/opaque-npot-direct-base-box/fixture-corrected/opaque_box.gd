extends RefCounted
# Isolated research-only authored RGB8 offline helper. No global texture import
# defaults, no arbitrary resource paths, no compressed/alpha/data textures.
const MAX_AXIS:=2048
const MAX_SAT_BYTES:=40*1024*1024
static func first_misaligned(w:int,h:int)->int:
	var W:=w
	var H:=h
	var level:=0
	while W>1 or H>1:
		var nw:=maxi(1,W>>1)
		var nh:=maxi(1,H>>1)
		level+=1
		if level>1 and (W%nw!=0 or H%nh!=0):
			return level
		W=nw
		H=nh
	return -1
static func decode_table()->PackedFloat64Array:
	var lut:=PackedFloat64Array()
	lut.resize(256)
	for i in range(256):
		lut[i]=Color(float(i)/255.0,0,0).srgb_to_linear().r
	return lut
static func encoded(v:float)->int:
	# Godot Color conversion on float input, round encoded code half-up.
	# Do not claim exact C++ float multiply/FMA behavior at half-code ties.
	return clampi(floori(Color(clampf(v,0.0,1.0),0,0).linear_to_srgb().r*255.0+.5),0,255)
static func prefix(sat:PackedFloat64Array,base:PackedByteArray,lut:PackedFloat64Array,w:int,h:int,c:int,X:float,Y:float)->float:
	var x:=floori(X)
	var y:=floori(Y)
	var u:=X-float(x)
	var v:=Y-float(y)
	var stride:=w+1
	var at:=y*stride+x
	var value:=sat[at]
	if u>0.0 and x<w:
		value+=u*(sat[at+1]-sat[at])
	if v>0.0 and y<h:
		value+=v*(sat[at+stride]-sat[at])
	if u>0.0 and v>0.0 and x<w and y<h:
		value+=u*v*lut[base[(y*w+x)*3+c]]
	return value
static func prepare(source:Image,authored_opaque_srgb:bool)->Dictionary:
	if source==null or not authored_opaque_srgb or source.is_empty() or source.get_format()!=Image.FORMAT_RGB8 or source.has_mipmaps() or source.is_compressed():
		return {"status":"refused_format_or_semantics"}
	var w:=source.get_width()
	var h:=source.get_height()
	if w<1 or h<1 or w>MAX_AXIS or h>MAX_AXIS or (w+1)*(h+1)*8>MAX_SAT_BYTES:
		return {"status":"refused_budget"}
	var base:=source.get_data()
	if base.size()!=w*h*3:
		return {"status":"refused_bytes"}
	var legacy:=Image.create_from_data(w,h,false,Image.FORMAT_RGB8,base)
	if legacy==null or legacy.generate_mipmaps(false,false,.5,true,true)!=OK:
		return {"status":"refused_native_baseline"}
	var first:=first_misaligned(w,h)
	if first<0:
		return {"status":"aligned_native_fallback","image":legacy,"first":first}
	var output:=legacy.get_data()
	var lut:=decode_table()
	for c in range(3):
		# One channel SAT at a time. Base + output remain intact.
		var sat:=PackedFloat64Array()
		if sat.resize((w+1)*(h+1))!=OK:
			return {"status":"refused_allocation"}
		sat.fill(0.0)
		for y in range(1,h+1):
			var row:=0.0
			for x in range(1,w+1):
				row+=lut[base[((y-1)*w+x-1)*3+c]]
				sat[y*(w+1)+x]=sat[(y-1)*(w+1)+x]+row
		for level in range(first,legacy.get_mipmap_count()+1):
			var W:=maxi(1,w>>level)
			var H:=maxi(1,h>>level)
			var offset:=legacy.get_mipmap_offset(level)
			for y in range(H):
				for x in range(W):
					var X:=float(x*w)/float(W)
					var Y:=float(y*h)/float(H)
					var X2:=float((x+1)*w)/float(W)
					var Y2:=float((y+1)*h)/float(H)
					var area:float=(prefix(sat,base,lut,w,h,c,X2,Y2)-prefix(sat,base,lut,w,h,c,X,Y2)-prefix(sat,base,lut,w,h,c,X2,Y)+prefix(sat,base,lut,w,h,c,X,Y))*float(W*H)/float(w*h)
					if not is_finite(area) or area < -1e-9 or area > 1.0+1e-9:
						return {"status":"refused_numeric"}
					output[offset+(y*W+x)*3+c]=encoded(area)
	var result:=Image.create_from_data(w,h,true,Image.FORMAT_RGB8,output)
	if result==null or not result.has_mipmaps() or result.get_data()!=output:
		return {"status":"refused_native_pack"}
	return {"status":"prepared","image":result,"first":first}
