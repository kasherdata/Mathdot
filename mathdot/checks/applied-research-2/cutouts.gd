extends SceneTree
## Prints how far the opaque part of each mipmap is from the full picture, off and on.
##   engine --headless --path . -s res://cutouts.gd
func part(im:Image)->float:
	var o:=0;var n:=4;var W:=im.get_width();var H:=im.get_height()
	for y in H-1: for x in W-1:
		var a:=im.get_pixel(x,y).a;var b:=im.get_pixel(x+1,y).a;var c:=im.get_pixel(x,y+1).a;var d:=im.get_pixel(x+1,y+1).a
		for j in n: for i in n: o+=int(lerpf(lerpf(a,b,(i+.5)/n),lerpf(c,d,(i+.5)/n),(j+.5)/n)>.5)
	return float(o)/((W-1)*(H-1)*n*n)
func mip(im:Image,m:int)->Image:
	var w:=256>>m;var o:=im.get_mipmap_offset(m)
	return Image.create_from_data(w,w,false,im.get_format(),im.get_data().slice(o,o+w*w*4))
func _init():
	for kind in ["grass","leaf","fence"]:
		var src:=Image.create_empty(256,256,false,Image.FORMAT_RGBA8)
		for y in 256: for x in 256:
			var a:=0.0
			if kind=="grass": a=y/20.0-absf(x%32-15.5)+.5
			elif kind=="leaf": var p:=Vector2(fposmod(x+y*.5,64)-32,fposmod(y,48)-24); a=(1.0-(p*p).dot(Vector2(1/900.0,1/150.0)))*8
			else: a=3.0-minf(absf(fposmod(x+y,32)-16),absf(fposmod(x-y,32)-16))
			src.set_pixel(x,y,Color(1,1,1,clampf(a,0,1)))
		var want:=part(src)
		for on in [false,true]:
			ProjectSettings.set_setting("rendering/mathdot/correct_cutout_coverage",on)
			var im:Image=src.duplicate(); im.generate_mipmaps(false,true,.5)
			var out:=[]
			for m in range(1,8): out.append(snappedf(part(mip(im,m))-want,.001))
			print(kind," want ",snappedf(want,.001)," on " if on else " off ",out)
	quit()
