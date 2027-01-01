extends RefCounted
# Offline VAT importer. A frame is a palette of mesh-local skin transforms
# (current bone global × inverse bind, expressed in mesh local coordinates).
# External skeleton/game coordinates are NOT guessed, source resources NEVER edited.
static func get_lods(source:ArrayMesh,surface:int)->Dictionary:
	# Godot 4.8 exposes serialized surface metadata read-only even though surface_get_lods is not script-bound.
	var packed=source.get("_surfaces")
	if not packed is Array or surface>=packed.size():return {"ok":false}
	var data:Dictionary=packed[surface]
	var raw:Array=data.get("lods",[])
	if raw.size()%2!=0:return {"ok":false}
	var out:Dictionary={}
	var stride:int=2 if int(data.get("vertex_count",0))<=65536 else 4
	for i in range(0,raw.size(),2):
		var bytes:PackedByteArray=raw[i+1]
		if bytes.size()%stride!=0:return {"ok":false}
		var indices:=PackedInt32Array()
		for offset in range(0,bytes.size(),stride):indices.append(bytes.decode_u16(offset) if stride==2 else bytes.decode_u32(offset))
		out[float(raw[i])]=indices
	return {"ok":true,"lods":out}
static func bake(source:ArrayMesh,palettes:Array)->Dictionary:
	if source==null or palettes.is_empty() or palettes.size()>1024:return {"ok":false,"error":"invalid source/frames"}
	if source.get_blend_shape_count()>0:return {"ok":false,"error":"blend shapes require actual posed vertex captures; palette-only input insufficient"}
	var total:=0
	var arrays:Array=[]
	for s in source.get_surface_count():
		if source.surface_get_primitive_type(s)!=Mesh.PRIMITIVE_TRIANGLES:return {"ok":false,"error":"non-triangle surface"}
		var ar:=source.surface_get_arrays(s)
		if ar[Mesh.ARRAY_CUSTOM3]!=null:return {"ok":false,"error":"CUSTOM3 occupied"}
		if ar[Mesh.ARRAY_NORMAL]==null or ar[Mesh.ARRAY_VERTEX]==null:return {"ok":false,"error":"missing vertex or normal"}
		var count:int=ar[Mesh.ARRAY_VERTEX].size()
		if ar[Mesh.ARRAY_BONES]==null or ar[Mesh.ARRAY_WEIGHTS]==null:return {"ok":false,"error":"missing skin weights"}
		var influences:int=ar[Mesh.ARRAY_BONES].size()/count
		if influences not in [4,8] or ar[Mesh.ARRAY_WEIGHTS].size()!=count*influences:return {"ok":false,"error":"unsupported skin weights"}
		arrays.append(ar)
		total+=count
	if total<1 or total>16384 or total*palettes.size()>8000000:return {"ok":false,"error":"atlas exceeds bounded editor budget"}
	var p:=Image.create_empty(total,palettes.size(),false,Image.FORMAT_RGBAF)
	var n:=Image.create_empty(total,palettes.size(),false,Image.FORMAT_RGBAF)
	var mesh:=ArrayMesh.new()
	var offset:=0
	for s in arrays.size():
		var ar:Array=arrays[s]
		var vertices:PackedVector3Array=ar[Mesh.ARRAY_VERTEX]
		var normals:PackedVector3Array=ar[Mesh.ARRAY_NORMAL]
		var bones:PackedInt32Array=ar[Mesh.ARRAY_BONES]
		var weights:PackedFloat32Array=ar[Mesh.ARRAY_WEIGHTS]
		var influences:int=bones.size()/vertices.size()
		for row in palettes.size():
			var palette:Array=palettes[row]
			var norm_palette:Array[Basis]=[]
			for tr in palette:
				if not tr is Transform3D or not tr.is_finite() or absf(tr.basis.determinant())<1e-8:return {"ok":false,"error":"singular palette"}
				norm_palette.append(tr.basis.inverse().transposed())
			for i in vertices.size():
				var pos:=Vector3.ZERO
				var normal:=Vector3.ZERO
				var sum:=0.0
				for j in influences:
					var b:int=bones[i*influences+j]
					var w:float=weights[i*influences+j]
					if not is_finite(w) or w<0:return {"ok":false,"error":"invalid weight"}
					if w==0:continue
					if b<0 or b>=palette.size():return {"ok":false,"error":"palette bone index"}
					pos+=palette[b]*vertices[i]*w
					normal+=norm_palette[b]*normals[i]*w
					sum+=w
				if absf(sum-1.0)>.001 or not pos.is_finite() or normal.length_squared()<1e-10:return {"ok":false,"error":"invalid normalized weights/normal"}
				normal=normal.normalized()
				p.set_pixel(offset+i,row,Color(pos.x,pos.y,pos.z,1))
				n.set_pixel(offset+i,row,Color(normal.x,normal.y,normal.z,1))
		var custom:=PackedFloat32Array()
		for i in vertices.size():custom.append((offset+i+.5)/total)
		ar[Mesh.ARRAY_CUSTOM3]=custom
		ar[Mesh.ARRAY_BONES]=null;ar[Mesh.ARRAY_WEIGHTS]=null
		var flags:int=source.surface_get_format(s)&(((1<<12)-1)<<Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		flags|=Mesh.ARRAY_CUSTOM_R_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT
		var lod_result:=get_lods(source,s)
		if not lod_result.ok:return {"ok":false,"error":"cannot read pinned ArrayMesh LOD metadata"}
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar,[],lod_result.lods,flags)
		mesh.surface_set_material(s,source.surface_get_material(s))
		mesh.surface_set_name(s,source.surface_get_name(s))
		offset+=vertices.size()
	return {"ok":true,"mesh":mesh,"positions":ImageTexture.create_from_image(p),"normals":ImageTexture.create_from_image(n),"position_image":p,"normal_image":n,"width":total,"rows":palettes.size(),"bytes":total*palettes.size()*32}
