extends SceneTree
func _initialize():
	var rows=JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	var texels=0
	var checks=0
	for row in rows:
		var i=int(row.id)
		var data=FileAccess.get_file_as_bytes("res://%d.raw"%i)
		var want=FileAccess.get_file_as_bytes("res://%d.rh"%i)
		var img=MathdotCoverageMask.prepare_linear(data,int(row.w),int(row.h))
		if img==null or img.get_format()!=Image.FORMAT_RH or img.get_width()!=int(row.w) or img.get_height()!=int(row.h) or img.has_mipmaps()!=(int(row.w)>1 or int(row.h)>1) or img.get_data()!=want:
			push_error("Fractional fixture failed %d"%i)
			quit(1);return
		texels+=want.size()/2
		checks+=1
	var b=PackedByteArray()
	b.resize(512)
	for i in 512:b[i]=255 if i%7==0 else 0
	var strict=MathdotCoverageMask.prepare(b,32,16)
	var frac=MathdotCoverageMask.prepare_linear(b,32,16)
	if strict==null or frac==null or strict.get_data()!=frac.get_data():
		push_error("Binary parity failed");quit(1);return
	var bad=[MathdotCoverageMask.prepare_linear(PackedByteArray(),0,1),MathdotCoverageMask.prepare_linear(PackedByteArray(),-1,4),MathdotCoverageMask.prepare_linear(PackedByteArray(),8192,1),MathdotCoverageMask.prepare_linear(PackedByteArray([0,0,0]),3,1),MathdotCoverageMask.prepare_linear(PackedByteArray([0]),2,1),MathdotCoverageMask.prepare(PackedByteArray([0,128]),2,1)]
	for z in bad:
		if z!=null:
			push_error("Expected refusal");quit(1);return
	print("FRACTIONAL_NATIVE=",JSON.stringify({"cases":checks,"exact_texels":texels,"binary_parity":true,"expected_invalid":bad.size()}))
	quit()
