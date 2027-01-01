extends SceneTree
var rng: RandomNumberGenerator
var stats: Dictionary = {}
func enc(v: Vector3) -> Color:
 return Color(v.x*0.5+0.5,v.y*0.5+0.5,v.z*0.5+0.5,1)
func dec(c: Color) -> Vector3:
 return Vector3(c.r*2.0-1.0,c.g*2.0-1.0,c.b*2.0-1.0)
func unit(v:Vector3)->Vector3:
 return v.normalized() if v.length_squared()>0.0 else Vector3.ZERO
func angle(v:Vector3,w:Vector3)->float:
 if v.length_squared()==0.0 or w.length_squared()==0.0: return PI
 return atan2(v.cross(w).length(),v.dot(w))
func quant(v:Vector3,fmt:int)->Vector3:
 var a:Color=enc(unit(v))
 if fmt==Image.FORMAT_RGB8: return Vector3(round(a.r*255.0)/255.0*2.0-1.0,round(a.g*255.0)/255.0*2.0-1.0,round(a.b*255.0)/255.0*2.0-1.0)
 # RGBF packs floats; official Vector3 uses float real_t. 
 return dec(a)
func sample_normal(pat:int,x:int,y:int,n:int)->Vector3:
 var a:float
 var z:float
 if pat==0:
  return Vector3(0.12,-0.08,1.0).normalized()
 if pat==1:
  return Vector3(rng.randf_range(-.15,.15),rng.randf_range(-.15,.15),1.0).normalized()
 if pat==2:
  # Three incoherent 2x2 quadrants and one coherent +X; all above hemisphere.
  if (x/2+y/2)%4==0:return Vector3(.99,0,.12).normalized()
  return Vector3(0,1 if x%2==0 else -1,.12).normalized()
 if pat==3:
  # Broad random hemisphere.
  a=rng.randf()*TAU
  z=rng.randf_range(.03,1.)
  return Vector3(sqrt(1-z*z)*cos(a),sqrt(1-z*z)*sin(a),z)
 if pat==4:
  # Coherent slope patches of unequal confidence.
  a=(float((x/4+y/4)%4)+rng.randf_range(-.1,.1))*PI*.5
  z=rng.randf_range(.05,.8)
  return Vector3(sqrt(1-z*z)*cos(a),sqrt(1-z*z)*sin(a),z)
 if pat==5:
  # Near-cancellation grazing pairs.
  return Vector3(1 if x%2==0 else -1,0,.0000005).normalized()
 return Vector3(rng.randf_range(-1,1),rng.randf_range(-1,1),1.).normalized()
func read_at(img:Image,buffer:PackedByteArray,level:int,x:int,y:int)->Vector3:
 var width:int=maxi(1,img.get_width()>>level)
 var bpp:int=3 if img.get_format()==Image.FORMAT_RGB8 else 12
 var offset:int=img.get_mipmap_offset(level)+(y*width+x)*bpp
 if bpp==3: return Vector3(buffer[offset]/255.0*2.0-1.0,buffer[offset+1]/255.0*2.0-1.0,buffer[offset+2]/255.0*2.0-1.0)
 return Vector3(buffer.decode_float(offset)*2.0-1.0,buffer.decode_float(offset+4)*2.0-1.0,buffer.decode_float(offset+8)*2.0-1.0)
func unpack_xy(v:Vector3)->Vector3:
 return unit(Vector3(v.x,v.y,sqrt(maxf(0.,1.-v.x*v.x-v.y*v.y))))
func candidate_image(im:Image,mips:Image,packed:bool)->Image:
 var n:int=im.get_width()
 var fmt:int=im.get_format()
 if n!=im.get_height() or n<2 or (n & (n-1))!=0 or not fmt in [Image.FORMAT_RGB8,Image.FORMAT_RGBF]:return mips.duplicate()
 var bpp:int=3 if fmt==Image.FORMAT_RGB8 else 12
 var bytes:PackedByteArray=mips.get_data()
 var original:PackedByteArray=im.get_data()
 var sums:PackedFloat64Array=PackedFloat64Array()
 sums.resize(n*n*3)
 for y in range(n):
  for x in range(n):
   var v:Vector3=read_at(im,original,0,x,y)
   if not v.is_finite() or absf(v.x)>1.0 or absf(v.y)>1.0 or absf(v.z)>1.0:return mips.duplicate()
   if packed:
    # Source shader reconstructs positive Z, allows small quantization overshoot at grazing.
    var tol:float=.02 if fmt==Image.FORMAT_RGB8 else 1.e-5
    if v.x*v.x+v.y*v.y>1.0+tol:return mips.duplicate()
    v=unpack_xy(v)
   else:
    var tol:float=.02 if fmt==Image.FORMAT_RGB8 else 1.e-4
    if absf(v.length()-1.)>tol or v.z < -tol:return mips.duplicate()
   for c in range(3):sums[3*(y*n+x)+c]=v[c]
 var prev:int=n
 for level in range(1,mips.get_mipmap_count()+1):
  var size:int=prev/2
  var next:PackedFloat64Array=PackedFloat64Array();next.resize(size*size*3)
  for y in range(size):
   for x in range(size):
    var dest:int=(y*size+x)*3
    for c in range(3):
     var i:int=(2*y*prev+2*x)*3+c
     next[dest+c]=sums[i]+sums[i+3]+sums[i+3*prev]+sums[i+3*prev+3]
    var mean:Vector3=Vector3(next[dest],next[dest+1],next[dest+2])/float((1<<level)*(1<<level))
    var cutoff:float=sqrt(3.0)/255.0 if fmt==Image.FORMAT_RGB8 else 1.e-5
    # Unsupported/ill-conditioned output retains source bytes, unnormalized sum still propagates to parent.
    if mean.length()<=cutoff:continue
    var target:Vector3=unit(mean)
    var v:Vector3=target*.5+Vector3(.5,.5,.5)
    var off:int=mips.get_mipmap_offset(level)+(y*size+x)*bpp
    var oldbytes:PackedByteArray=bytes.slice(off,off+bpp)
    var olddir:Vector3=read_at(mips,bytes,level,x,y)
    olddir=unpack_xy(olddir) if packed else unit(olddir)
    if fmt==Image.FORMAT_RGB8:
     for c in range(3):bytes[off+c]=clampi(int(round(v[c]*255.0)),0,255)
     if packed:
      var bx:int=bytes[off];var by:int=bytes[off+1]
      var bestx:int=bx;var besty:int=by
      var bestangle:float=angle(unpack_xy(Vector3(bx/255.0*2.0-1.0,by/255.0*2.0-1.0,0)),target)
      for dx in range(-1,2):
       for dy in range(-1,2):
        var qx:int=clampi(bx+dx,0,255);var qy:int=clampi(by+dy,0,255)
        var testdir:Vector3=unpack_xy(Vector3(qx/255.0*2.0-1.0,qy/255.0*2.0-1.0,0))
        var e:float=angle(testdir,target)
        if e<bestangle:bestangle=e;bestx=qx;besty=qy
      bytes[off]=bestx;bytes[off+1]=besty
    else:
     for c in range(3):bytes.encode_float(off+4*c,v[c])
    var newdir:Vector3=read_at(mips,bytes,level,x,y)
    newdir=unpack_xy(newdir) if packed else unit(newdir)
    # Explicit directional target only: use candidate only when stored decoded angle improves.
    if angle(newdir,target)>=angle(olddir,target)-1.e-7:
     for c in range(bpp):bytes[off+c]=oldbytes[c]
  sums=next;prev=size
 return Image.create_from_data(n,n,true,fmt,bytes)
func filtered_direction_test(im:Image,b:Image,c:Image,seed:int)->Dictionary:
 var out:Dictionary={"n":0,"win":0,"lose":0,"base_sum":0.,"cand_sum":0.,"max_regression":0.}
 var r:RandomNumberGenerator=RandomNumberGenerator.new();r.seed=seed
 var bd:PackedByteArray=b.get_data();var cd:PackedByteArray=c.get_data();var raw:PackedByteArray=im.get_data()
 var maxlevel:int=b.get_mipmap_count()
 for k in range(64):
  var lod:float=r.randf_range(1.,float(maxlevel))
  var l0:int=int(floor(lod));var frac:float=lod-l0
  var uv:Vector2=Vector2(r.randf(),r.randf())
  var bs:Vector3=Vector3.ZERO;var cs:Vector3=Vector3.ZERO;var refsum:Vector3=Vector3.ZERO
  for ll in range(2):
   var lev:int=mini(l0+ll,maxlevel);var lw:float=(1.-frac if ll==0 else frac)
   if lw==0.:continue
   var dim:int=im.get_width()>>lev;var span:int=1<<lev
   var px:Vector2=uv*dim-Vector2(.5,.5);var ix:int=int(floor(px.x));var iy:int=int(floor(px.y));var fx:float=px.x-ix;var fy:float=px.y-iy
   for j in range(2):
    for i in range(2):
     var x:int=clampi(ix+i,0,dim-1);var y:int=clampi(iy+j,0,dim-1)
     var weight:float=lw*(fx if i else 1.-fx)*(fy if j else 1.-fy)
     bs+=read_at(b,bd,lev,x,y)*weight;cs+=read_at(c,cd,lev,x,y)*weight
     var ax:float=0.;var ay:float=0.;var az:float=0.
     for yy in range(span):
      for xx in range(span):
       var v:Vector3=unpack_xy(read_at(im,raw,0,x*span+xx,y*span+yy))
       ax+=v.x;ay+=v.y;az+=v.z
     refsum+=Vector3(ax/(span*span),ay/(span*span),az/(span*span))*weight
  if refsum.length()<=.007:continue
  var ref:Vector3=unit(refsum);var eb:float=rad_to_deg(angle(unpack_xy(bs),ref));var ec:float=rad_to_deg(angle(unpack_xy(cs),ref))
  out.n+=1;out.base_sum+=eb;out.cand_sum+=ec
  if eb+1.e-4<ec:out.lose+=1;out.max_regression=maxf(out.max_regression,ec-eb)
  if ec+1.e-4<eb:out.win+=1
 return out
func _initialize():
 rng=RandomNumberGenerator.new();rng.seed=20492811
 for mode in [false,true]:
  for fmt in [Image.FORMAT_RGB8,Image.FORMAT_RGBF]:
   for pat in range(7):
    var key:String="%s-%d-%d"%[("packed" if mode else "rgb"),fmt,pat]
    var d:Dictionary={"tested":0,"refused":0,"base_deg_sum":0.0,"raw_deg_sum":0.0,"candidate_deg_sum":0.0,"base_deg_max":0.0,"raw_deg_max":0.0,"candidate_deg_max":0.0,"candidate_wins":0,"candidate_loses":0,"lambert_base_sq":0.0,"lambert_candidate_sq":0.0,"lambert_raw_sq":0.0,"lambert_n":0,"filter_n":0,"filter_win":0,"filter_lose":0,"filter_base_sum":0.,"filter_cand_sum":0.,"filter_max_regression":0.}
    for rep in range(12):
     var n:int=16 if rep%2==0 else 32
     var im:Image=Image.create_empty(n,n,false,fmt)
     for y in range(n):
      for x in range(n):
       im.set_pixel(x,y,enc(sample_normal(pat,x,y,n)))
     var native:Image=im.duplicate();native.generate_mipmaps(true)
     var raw:Image=im.duplicate();raw.generate_mipmaps(false)
     var cand:Image=candidate_image(im,native,mode);var cb:PackedByteArray=cand.get_data()
     if mode:
      var test:Dictionary=filtered_direction_test(im,native,cand,11223+rep+pat*123+fmt*733)
      d.filter_n+=test.n;d.filter_win+=test.win;d.filter_lose+=test.lose;d.filter_base_sum+=test.base_sum;d.filter_cand_sum+=test.cand_sum;d.filter_max_regression=maxf(d.filter_max_regression,test.max_regression)
     var buf:PackedByteArray=im.get_data();var bb:PackedByteArray=native.get_data();var rb:PackedByteArray=raw.get_data()
     for level in range(1,native.get_mipmap_count()+1):
      var size:int=n>>level
      var span:int=1<<level
      for y in range(size):
       for x in range(size):
        # F64 scalar sums of actual stored decoded components. GDScript float is double;
        # avoid Vector3 float accumulation in the reference.
        var xx:float=0.;var yy:float=0.;var zz:float=0.;var block:Array[Vector3]=[]
        for j in range(span):
         for i in range(span):
          var v:Vector3=read_at(im,buf,0,x*span+i,y*span+j)
          if mode:v=unpack_xy(v)
          xx+=v.x;yy+=v.y;zz+=v.z;block.append(v)
        var mean:Vector3=Vector3(xx/(span*span),yy/(span*span),zz/(span*span))
        var cut:float=sqrt(3.0)/255.0 if fmt==Image.FORMAT_RGB8 else 1.e-5
        if mean.length()<=cut:
         d.refused+=1;continue
        var ref:Vector3=unit(mean)
        var bnorm:Vector3=unit(read_at(native,bb,level,x,y))
        var raw_mean:Vector3=read_at(raw,rb,level,x,y);var rnorm:Vector3=unit(raw_mean)
        var candidate:Vector3=unit(read_at(cand,cb,level,x,y))
        if mode:
         bnorm=unpack_xy(read_at(native,bb,level,x,y));rnorm=unpack_xy(raw_mean);candidate=unpack_xy(read_at(cand,cb,level,x,y))
        var eb:float=rad_to_deg(angle(bnorm,ref));var er:float=rad_to_deg(angle(rnorm,ref));var ec:float=rad_to_deg(angle(candidate,ref))
        d.tested+=1;d.base_deg_sum+=eb;d.raw_deg_sum+=er;d.candidate_deg_sum+=ec
        d.base_deg_max=maxf(d.base_deg_max,eb);d.raw_deg_max=maxf(d.raw_deg_max,er);d.candidate_deg_max=maxf(d.candidate_deg_max,ec)
        if ec+1.e-5<eb:d.candidate_wins+=1
        if eb+1.e-5<ec:d.candidate_loses+=1
        # Actual mean Lambert reference (linear radiance from identical diffuse material, no occlusion).
        for l in [Vector3(1,0,0),Vector3(0,1,0),Vector3(0,0,1),Vector3(.8,-.3,.4).normalized(),Vector3(-.4,.1,.9).normalized()]:
         var truth:float=0.0
         for v in block:truth+=maxf(0.0,unit(v).dot(l))
         truth/=block.size()
         d.lambert_base_sq+=pow(maxf(0.,bnorm.dot(l))-truth,2)
         d.lambert_candidate_sq+=pow(maxf(0.,candidate.dot(l))-truth,2)
         d.lambert_raw_sq+=pow(maxf(0.,mean.dot(l))-truth,2)
         d.lambert_n+=1
    stats[key]=d
 # NPOT negative control: current recursive normal mip branch drops odd border texels.
 var np:Image=Image.create_empty(5,3,false,Image.FORMAT_RGBF)
 var rawmean:Vector3=Vector3.ZERO
 for y in range(3):
  for x in range(5):
   var v:Vector3=Vector3(1,0,0) if x==4 or y==2 else Vector3(0,0,1)
   rawmean+=v
   np.set_pixel(x,y,enc(v))
 var npnative:Image=np.duplicate();npnative.generate_mipmaps(true)
 var nplast:Vector3=read_at(npnative,npnative.get_data(),npnative.get_mipmap_count(),0,0)
 var npref:Vector3=unit(rawmean/15.0)
 var npc:Image=candidate_image(np,npnative,true)
 stats["npot_control"]={"full_mean_angle_difference_deg":rad_to_deg(angle(nplast,npref)),"refused_preserves_bytes":npc.get_data()==npnative.get_data()}
 var invalid_count:int=0
 for fmt in [Image.FORMAT_RG8,Image.FORMAT_RGBF,Image.FORMAT_RGBF,Image.FORMAT_RGBF]:
  var bad:Image=Image.create_empty(4,4,false,fmt);bad.fill(enc(Vector3(0,0,1)))
  if invalid_count==1:bad.set_pixel(0,0,Color(NAN,0.5,1.0))
  if invalid_count==2:bad.set_pixel(0,0,Color(1.5,0.5,1.0))
  if invalid_count==3:bad.set_pixel(0,0,Color(.5,.5,.5))
  var old:Image=bad.duplicate();old.generate_mipmaps(true)
  var proposed:Image=candidate_image(bad,old,false)
  if not proposed.get_data()==old.get_data():push_error("invalid data did not preserve bytes");quit(2);return
  invalid_count+=1
 stats["invalid_preserved"]=invalid_count
 print(JSON.stringify(stats))
 quit()
