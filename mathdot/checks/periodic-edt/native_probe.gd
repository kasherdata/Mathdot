extends SceneTree

func transform(mask: PackedByteArray, w: int, h: int, wx: bool, wy: bool) -> PackedInt64Array:
	return ClassDB.class_call_static("MathdotTexture", "distance_squared", mask, w, h, wx, wy)

func brute(mask: PackedByteArray, w: int, h: int, wx: bool, wy: bool) -> PackedInt64Array:
	var sites: Array[Vector2i] = []
	for y in range(h):
		for x in range(w):
			if mask[y*w+x] != 0:
				sites.append(Vector2i(x,y))
	var out := PackedInt64Array()
	for y in range(h):
		for x in range(w):
			var best := -1
			for p in sites:
				var dx := absi(x-p.x)
				var dy := absi(y-p.y)
				if wx: dx = mini(dx, w-dx)
				if wy: dy = mini(dy, h-dy)
				var d := dx*dx + dy*dy
				if best < 0 or d < best: best=d
			out.append(best)
	return out

func _initialize() -> void:
	if not ClassDB.class_exists("MathdotTexture") or not ClassDB.class_has_method("MathdotTexture", "distance_squared"):
		printerr("Missing native MathdotTexture.distance_squared")
		quit(1)
		return
	var comparisons := 0
	var values := 0
	for bits in range(512):
		var mask := PackedByteArray()
		for i in range(9):
			mask.append(37+i if bits & (1<<i) else 0)
		for mode in range(4):
			var found := transform(mask,3,3,bool(mode&1),bool(mode&2))
			if found != brute(mask,3,3,bool(mode&1),bool(mode&2)):
				printerr("Mismatch mask/mode ",bits," ",mode)
				quit(2)
				return
			comparisons += 1
			values += 9
	var rng := RandomNumberGenerator.new()
	rng.seed = 65438
	for dim in [Vector2i(1,21),Vector2i(17,1),Vector2i(11,15),Vector2i(23,31)]:
		for den in [0.0,0.03,0.5,1.0]:
			var mask := PackedByteArray()
			for i in range(dim.x*dim.y): mask.append(255 if rng.randf()<den else 0)
			for mode in range(4):
				var got:=transform(mask,dim.x,dim.y,bool(mode&1),bool(mode&2))
				if got!=brute(mask,dim.x,dim.y,bool(mode&1),bool(mode&2)):
					printerr("Rectangular mismatch ",dim,mode)
					quit(3)
					return
				comparisons+=1
				values+=got.size()
	var wide := PackedByteArray()
	wide.resize(8192)
	wide.fill(0)
	wide[0]=255
	var planar := transform(wide,8192,1,false,false)
	var wrapped := transform(wide,8192,1,true,false)
	for i in range(8192):
		var d:=mini(i,8192-i)
		if planar[i]!=i*i or wrapped[i]!=d*d:
			printerr("Large-axis arithmetic error")
			quit(4)
			return
	var big := PackedByteArray()
	big.resize(2048*2048)
	big.fill(0)
	big[0]=1
	var t:=Time.get_ticks_usec()
	var big_result:=transform(big,2048,2048,true,true)
	var elapsed:=Time.get_ticks_usec()-t
	if big_result.size()!=2048*2048 or big_result[0]!=0 or big_result[1024*2048+1024]!=2*1024*1024 or big_result[-1]!=2:
		printerr("Maximum-size seam error")
		quit(5)
		return
	var default_result:PackedInt64Array=ClassDB.class_call_static("MathdotTexture","distance_squared",PackedByteArray([1,0,0,0,0,0,0,0]),8,1)
	if default_result[7]!=49 or not transform(PackedByteArray([1]),0,1,false,false).is_empty() or not transform(PackedByteArray([1]),8192,8192,true,true).is_empty() or not transform(PackedByteArray([1]),9223372036854775807,1,true,true).is_empty():
		printerr("API default or dimension validation error")
		quit(6)
		return
	print("NATIVE PASS exhaustive/random cases=",comparisons," values=",values,", 16,384 full-axis checks, maximum 2048² periodic ms=",elapsed/1000.0,", default planar seam=49 and corner wrap=2")
	quit(0)
