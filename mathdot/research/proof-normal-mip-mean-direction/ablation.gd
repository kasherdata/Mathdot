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
func candidate_image(im:Image,mips:Image,packed:bool,policy:int)->Image:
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
     if policy!=3:
      for c in range(3):bytes[off+c]=clampi(int(round(v[c]*255.0)),0,255)
     if packed and policy!=0:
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
     if policy!=3:
      for c in range(3):bytes.encode_float(off+4*c,v[c])
    var newdir:Vector3=read_at(mips,bytes,level,x,y)
    newdir=unpack_xy(newdir) if packed else unit(newdir)
    # Explicit directional target only: use candidate only when stored decoded angle improves.
    if policy>=2 and angle(newdir,target)>=angle(olddir,target)-1.e-7:
     for c in range(bpp):bytes[off+c]=oldbytes[c]
  sums=next;prev=size
 return Image.create_from_data(n,n,true,fmt,bytes)

# Precomputed independent base-reference tables: direct per-level footprint scan, no recursive candidate data.
func reference_table(im:Image,lights:Array[Vector3])->Array:
 var out:Array=[];var n:int=im.get_width();var raw:PackedByteArray=im.get_data()
 var level:int=0
 while n>>level:
  var size:int=n>>level;var span:int=1<<level;var row:Array=[];row.resize(size*size)
  for y in range(size):
   for x in range(size):
    var sums:PackedFloat64Array=PackedFloat64Array();sums.resize(3+lights.size())
    for yy in range(span):
     for xx in range(span):
      var v:Vector3=unpack_xy(read_at(im,raw,0,x*span+xx,y*span+yy))
      for c in range(3):sums[c]+=v[c]
      for l in range(lights.size()):sums[3+l]+=maxf(0.,v.dot(lights[l]))
    for c in range(sums.size()):sums[c]/=float(span*span)
    row[y*size+x]=sums
  out.append(row)
  level+=1
 return out
func make_metric()->Dictionary:
 return {"n":0,"base":0.,"angle":0.,"max_reg":0.,"reg_count":0,"win":0,"lambert_base":0.,"lambert":0.,"lambert_max_reg":0.}
func query_metrics(im:Image,imgs:Array[Image],refs:Array,lights:Array[Vector3],seed:int,count:int)->Array:
 var rng2:RandomNumberGenerator=RandomNumberGenerator.new();rng2.seed=seed
 var d:Array=[];var bufs:Array=[]
 for image in imgs:d.append(make_metric());bufs.append(image.get_data())
 var n:int=im.get_width();var maxlev:int=imgs[0].get_mipmap_count()
 for k in range(count):
  var uv:Vector2=Vector2(rng2.randf(),rng2.randf())
  var lod:float=rng2.randf_range(0.,float(maxlev))
  var l0:int=int(floor(lod));var frac:float=lod-l0
  var rs:PackedFloat64Array=PackedFloat64Array();rs.resize(3+lights.size())
  var cs:Array[Vector3]=[];cs.resize(imgs.size());cs.fill(Vector3.ZERO)
  for ll in range(2):
   var lev:int=mini(l0+ll,maxlev);var lw:float=(1.-frac if ll==0 else frac)
   if lw==0.:continue
   var dim:int=n>>lev;var px:Vector2=uv*dim-Vector2(.5,.5);var ix:int=int(floor(px.x));var iy:int=int(floor(px.y));var fx:float=px.x-ix;var fy:float=px.y-iy
   for j in range(2):
    for i in range(2):
     var x:int=clampi(ix+i,0,dim-1);var y:int=clampi(iy+j,0,dim-1)
     var w:float=lw*(fx if i else 1.-fx)*(fy if j else 1.-fy)
     var sam:PackedFloat64Array=refs[lev][y*dim+x]
     for c in range(rs.size()):rs[c]+=sam[c]*w
     for z in range(imgs.size()):cs[z]+=read_at(imgs[z],bufs[z],lev,x,y)*w
  var ref:Vector3=Vector3(rs[0],rs[1],rs[2])
  if ref.length()<=.007:continue
  ref=unit(ref)
  var norms:Array[Vector3]=[]
  for v in cs:norms.append(unpack_xy(v))
  var eb:float=rad_to_deg(angle(norms[0],ref))
  for z in range(imgs.size()):
   var ec:float=rad_to_deg(angle(norms[z],ref))
   var m:Dictionary=d[z];m.n+=1;m.base+=eb;m.angle+=ec
   if ec-eb>.05:m.reg_count+=1
   if eb-ec>1.e-4:m.win+=1
   m.max_reg=maxf(m.max_reg,ec-eb)
   for l in range(lights.size()):
    var truth:float=rs[3+l]
    var db:float=absf(maxf(0.,norms[0].dot(lights[l]))-truth)
    var dc:float=absf(maxf(0.,norms[z].dot(lights[l]))-truth)
    m.lambert_base+=db*db;m.lambert+=dc*dc;m.lambert_max_reg=maxf(m.lambert_max_reg,dc-db)
 return d
func nearest_metrics(im:Image,imgs:Array[Image],refs:Array)->Array:
 var out:Array=[];var bufs:Array=[]
 for img in imgs:out.append({"n":0,"base":0.,"angle":0.,"max":0.,"lose":0});bufs.append(img.get_data())
 for lev in range(1,imgs[0].get_mipmap_count()+1):
  var dim:int=im.get_width()>>lev
  for y in range(dim):
   for x in range(dim):
    var r:PackedFloat64Array=refs[lev][y*dim+x]
    var target:Vector3=Vector3(r[0],r[1],r[2])
    var cut:float=sqrt(3.)/255. if im.get_format()==Image.FORMAT_RGB8 else 1.e-5
    if target.length()<=cut:continue
    target=unit(target)
    var eb:float=rad_to_deg(angle(unpack_xy(read_at(imgs[0],bufs[0],lev,x,y)),target))
    for z in range(imgs.size()):
     var ec:float=rad_to_deg(angle(unpack_xy(read_at(imgs[z],bufs[z],lev,x,y)),target));var m:Dictionary=out[z];m.n+=1;m.base+=eb;m.angle+=ec;m.max=maxf(m.max,ec)
     if ec>eb+1.e-5:m.lose+=1
 return out
func accept(m:Dictionary,strict_lighting:bool)->bool:
 # A finite screen, not continuum guarantee: max train directional regression <=0.05°;
 # average direction improvement at least 2% and 0.01°. Stricter variant also compares train lighting.
 if m.n==0 or m.max_reg>.05 or m.base-m.angle<maxf(.02*m.base,.01*m.n):return false
 if strict_lighting and (m.lambert_max_reg>.02 or m.lambert>m.lambert_base+1.e-8):return false
 return true
func pick(ms:Array,strict_lighting:bool)->int:
 var best:int=0
 for i in range(1,ms.size()):
  if accept(ms[i],strict_lighting) and ms[i].angle<ms[best].angle:best=i
 return best
func _initialize():
 rng=RandomNumberGenerator.new();rng.seed=20492811
 var trainlights:Array[Vector3]=[Vector3(1,0,0),Vector3(0,1,0),Vector3(0,0,1),Vector3(.8,-.3,.4).normalized(),Vector3(-.4,.1,.9).normalized()]
 var holdlights:Array[Vector3]=[Vector3(-1,0,0),Vector3(0,-1,0),Vector3(.707,.707,0).normalized(),Vector3(-.3,.8,.2).normalized(),Vector3(.2,.2,1.).normalized()]
 var records:Array=[]
 for fmt in [Image.FORMAT_RGB8,Image.FORMAT_RGBF]:
  for pat in range(7):
   for rep in range(12):
    var n:int=16 if rep%2==0 else 32
    var im:Image=Image.create_empty(n,n,false,fmt)
    for y in range(n):
     for x in range(n):im.set_pixel(x,y,enc(sample_normal(pat,x,y,n)))
    var native:Image=im.duplicate();native.generate_mipmaps(true)
    var rawnative:Image=im.duplicate();rawnative.generate_mipmaps(false)
    var imgs:Array[Image]=[native,candidate_image(im,native,true,0),candidate_image(im,native,true,1),candidate_image(im,native,true,2),candidate_image(im,native,true,3),rawnative]
    var trainrefs:Array=reference_table(im,trainlights)
    var holdrefs:Array=reference_table(im,holdlights)
    var train:Array=query_metrics(im,imgs,trainrefs,trainlights,9137+rep+pat*121+fmt*1997,96)
    var hold:Array=query_metrics(im,imgs,holdrefs,holdlights,780112+rep+pat*283+fmt*1391,192)
    var near:Array=nearest_metrics(im,imgs,trainrefs)
    # Policy choices 1..4; unnormalized native baseline is diagnostic only, not a proposed unit-normal chain.
    var choice:int=pick(train.slice(0,5),false);var strict:int=pick(train.slice(0,5),true)
    records.append({"fmt":fmt,"pattern":pat,"rep":rep,"train":train,"hold":hold,"near":near,"direction_choice":choice,"strict_choice":strict})
 print(JSON.stringify(records))
 quit()
