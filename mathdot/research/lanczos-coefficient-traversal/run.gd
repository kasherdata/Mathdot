extends SceneTree
func _initialize():
 var args=OS.get_cmdline_user_args()
 var src=FileAccess.open(args[0],FileAccess.READ)
 var dst=FileAccess.open(args[1],FileAccess.WRITE)
 var formats=[[Image.FORMAT_R8,Image.FORMAT_RG8,Image.FORMAT_RGB8,Image.FORMAT_RGBA8],[Image.FORMAT_RF,Image.FORMAT_RGF,Image.FORMAT_RGBF,Image.FORMAT_RGBAF],[Image.FORMAT_RH,Image.FORMAT_RGH,Image.FORMAT_RGBH,Image.FORMAT_RGBAH],[Image.FORMAT_R16,Image.FORMAT_RG16,Image.FORMAT_RGB16,Image.FORMAT_RGBA16]]
 var n=0
 var out_size=0
 var start=Time.get_ticks_usec()
 while src.get_position()<src.get_length():
  var k=src.get_32()
  var c=src.get_32()
  var w=src.get_32()
  var h=src.get_32()
  var W=src.get_32()
  var H=src.get_32()
  var bpp=[1,4,2,2][k]*c
  var data=src.get_buffer(w*h*bpp)
  var im=Image.create_from_data(w,h,false,formats[k][c-1],data)
  im.resize(W,H,Image.INTERPOLATE_LANCZOS)
  var out=im.get_data()
  if out.size()!=W*H*bpp:
   print("bad size ",n," ",out.size())
   quit(1)
   return
  dst.store_buffer(out)
  out_size+=out.size()
  n+=1
 print("native cases ",n," output bytes ",out_size," full fixture us ",Time.get_ticks_usec()-start)
 quit()
