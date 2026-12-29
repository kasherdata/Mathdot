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
 var bpp:int=3 if fmt==Image.FORMAT_RGB8 else 12
 var bytes:PackedByteArray=mips.get_data()
 var original:PackedByteArray=im.get_data()
 var sums:PackedFloat64Array=PackedFloat64Array()
 sums.resize(n*n*3)
 for y in range(n):
  for x in range(n):
   var v:Vector3=read_at(im,original,0,x,y)
   if packed:v=unpack_xy(v)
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
    var v:Vector3=unit(mean)*.5+Vector3(.5,.5,.5)
    var off:int=mips.get_mipmap_offset(level)+(y*size+x)*bpp
    if fmt==Image.FORMAT_RGB8:
     for c in range(3):bytes[off+c]=clampi(int(round(v[c]*255.0)),0,255)
    else:
     for c in range(3):bytes.encode_float(off+4*c,v[c])
  sums=next;prev=size
 return Image.create_from_data(n,n,true,fmt,bytes)
func _initialize():
 rng=RandomNumberGenerator.new();rng.seed=20492811
 for mode in [false,true]:
  for fmt in [Image.FORMAT_RGB8,Image.FORMAT_RGBF]:
   for pat in range(7):
    var key:String="%s-%d-%d"%[("packed" if mode else "rgb"),fmt,pat]
    var d:Dictionary={"tested":0,"refused":0,"base_deg_sum":0.0,"raw_deg_sum":0.0,"candidate_deg_sum":0.0,"base_deg_max":0.0,"raw_deg_max":0.0,"candidate_deg_max":0.0,"candidate_wins":0,"candidate_loses":0,"lambert_base_sq":0.0,"lambert_candidate_sq":0.0,"lambert_raw_sq":0.0,"lambert_n":0}
    for rep in range(12):
     var n:int=16 if rep%2==0 else 32
     var im:Image=Image.create_empty(n,n,false,fmt)
     for y in range(n):
      for x in range(n):
       im.set_pixel(x,y,enc(sample_normal(pat,x,y,n)))
     var native:Image=im.duplicate();native.generate_mipmaps(true)
     var raw:Image=im.duplicate();raw.generate_mipmaps(false)
     var cand:Image=candidate_image(im,native,mode);var cb:PackedByteArray=cand.get_data()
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
 print(JSON.stringify(stats))
 quit()
