extends RefCounted
# Read only original synthetic fixture packets and exact native module output.
static func digest(data: PackedByteArray) -> String:
 var h:=HashingContext.new()
 var start_err:=h.start(HashingContext.HASH_SHA256)
 var update_err:=h.update(data)
 assert(start_err==OK and update_err==OK)
 return h.finish().hex_encode()
static func packet(v: Dictionary) -> PackedByteArray:
 var raw:=Marshalls.base64_to_raw(str(v.gzip_base64)).decompress(int(v.bytes),FileAccess.COMPRESSION_GZIP)
 assert(raw.size()==int(v.bytes),"gzip payload rejected")
 assert(digest(raw)==str(v.sha256),"mask SHA mismatch")
 return raw
static func info(kind: String) -> Dictionary:
 var allowed:=["wire","wire_shift","twigs","leaf","leaf_03"]
 assert(kind in allowed,"unknown fixture")
 var d=JSON.parse_string(FileAccess.get_file_as_string("res://data/"+kind+".json"))
 assert(d is Dictionary and int(d.width)==256 and int(d.height)==256)
 return d
static func alpha_image(d: Dictionary, mode: String, bc3: bool=false) -> Image:
 assert(mode in ["reference","plain","native","area"])
 var alpha:=packet(d.alpha)
 var rgba:=PackedByteArray()
 rgba.resize(alpha.size()*4)
 for i in alpha.size():
  rgba[4*i]=255
  rgba[4*i+1]=255
  rgba[4*i+2]=255
  rgba[4*i+3]=alpha[i]
 var im:=Image.create_from_data(int(d.width),int(d.height),false,Image.FORMAT_RGBA8,rgba)
 if mode!="reference":
  ProjectSettings.set_setting("rendering/mathdot/correct_cutout_coverage",false)
  ProjectSettings.set_setting("rendering/mathdot/match_filtered_cutout_area",mode=="area")
  # Dynamic call permits static parse on official Godot; actual Mathdot extension required.
  var mip_err=im.call("generate_mipmaps",false,mode!="plain",float(d.threshold))
  assert(mip_err==OK)
 if bc3:
  var bc_err:=im.compress(Image.COMPRESS_S3TC)
  assert(bc_err==OK)
  assert(im.get_format()==Image.FORMAT_DXT5,"native BC3 result unavailable; do not silently decode")
 print("alpha ",d.kind," ",mode," bc3=",bc3," bytes=",im.get_data().size()," SHA=",digest(im.get_data()))
 return im
static func coverage_image(d: Dictionary) -> Image:
 assert(ClassDB.class_exists("MathdotCoverageMask"),"requires current Mathdot native module")
 var scalar:=packet(d.coverage)
 var im=ClassDB.class_call_static("MathdotCoverageMask","prepare_linear",scalar,int(d.width),int(d.height))
 assert(im is Image and im.get_format()==Image.FORMAT_RH and im.has_mipmaps())
 var raw:PackedByteArray=im.get_data()
 assert(raw.size()==int(d.rh_model_bytes))
 var got:=digest(raw)
 print("coverage ",d.kind," scalar_SHA=",digest(scalar)," native_RH_SHA=",got," model_match=",got==str(d.rh_model_sha256))
 # A mismatch is a deliberate stopper until native-vs-model RNE discrepancy is reviewed.
 assert(got==str(d.rh_model_sha256),"native RH bytes differ from archived CPU model")
 return im
static func bc3_supported(rd: RenderingDevice) -> bool:
 if rd==null:return false
 return rd.texture_is_format_supported_for_usage(RenderingDevice.DATA_FORMAT_BC3_UNORM_BLOCK,RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT) and rd.texture_is_format_supported_for_usage(RenderingDevice.DATA_FORMAT_BC3_SRGB_BLOCK,RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT)
