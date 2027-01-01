extends RefCounted
# Original deliberately low-poly mesh kit. Units metres, forward -Z. Each triangle carries color.
static func tri(parts:Array,a:Vector3,b:Vector3,c:Vector3,col:Color):
 parts.append([[a.x,a.y,a.z],[b.x,b.y,b.z],[c.x,c.y,c.z],[col.r,col.g,col.b]])
static func oval(parts:Array,p:Vector3,r:Vector3,col:Color):
 # 8-sided two-ring closed ellipsoid, flat shading.
 var n=8
 var top=p+Vector3(0,r.y,0);var bottom=p-Vector3(0,r.y,0)
 var ring1=[];var ring2=[]
 for i in n:
  var t=TAU*i/n
  ring1.append(p+Vector3(r.x*cos(t)*.866,r.y*.5,r.z*sin(t)*.866))
  ring2.append(p+Vector3(r.x*cos(t)*.866,-r.y*.5,r.z*sin(t)*.866))
 for i in n:
  var j=(i+1)%n
  tri(parts,top,ring1[j],ring1[i],col.lightened(.09))
  tri(parts,ring1[i],ring1[j],ring2[j],col)
  tri(parts,ring1[i],ring2[j],ring2[i],col)
  tri(parts,bottom,ring2[i],ring2[j],col.darkened(.10))
static func cone(parts:Array,from:Vector3,to:Vector3,r:float,col:Color):
 var dir=(to-from).normalized()
 var t=dir.cross(Vector3.UP).normalized()
 if t.length()<.1:t=Vector3.RIGHT
 var u=dir.cross(t)
 for j in 5:
  var a=from+(t*cos(TAU*j/5)+u*sin(TAU*j/5))*r
  var b=from+(t*cos(TAU*(j+1)/5)+u*sin(TAU*(j+1)/5))*r
  tri(parts,a,b,to,col);tri(parts,from,b,a,col)
static func wing(parts:Array,side:float,span:float,chord:float,col:Color,tip:Color,kind:int):
 var root=Vector3(side*.01,0,0)
 var leading=Vector3(side*span*.53,.012,-chord*.47)
 var point=Vector3(side*span,0,chord*.04)
 var trail=Vector3(side*span*.50,-.004,chord*.66)
 if kind==7:
  trail=Vector3(side*span*.61,-.015,chord*.92)
  var hook=Vector3(side*span*.35,0,chord*.40)
  tri(parts,root,leading,hook,col);tri(parts,leading,point,trail,tip);tri(parts,leading,trail,hook,col)
 elif kind==4:
  var outer=Vector3(side*span*.89,.004,-chord*.42)
  tri(parts,root,leading,outer,col);tri(parts,root,outer,point,tip);tri(parts,root,point,trail,col)
 else:
  var mid_lead=Vector3(side*span*.76,.004,-chord*.23)
  var mid_trail=Vector3(side*span*.73,-.005,chord*.39)
  var rear=Vector3(side*span*.35,-.008,chord*.69)
  tri(parts,root,leading,rear,col);tri(parts,leading,mid_lead,mid_trail,col);tri(parts,leading,mid_trail,rear,col);tri(parts,mid_lead,point,mid_trail,tip);tri(parts,mid_trail,trail,rear,tip if kind==1 else col)
static func animal(k:int)->Array:
 var b=[];var l=[];var r=[]
 if k==0 or k==1:
  var size=.42 if k==0 else .28
  var body_col=Color("#dedfd5") if k==0 else Color("#8796a2")
  var head_col=Color("#f3eee1") if k==0 else Color("#657f8c")
  oval(b,Vector3(0,size*.24,0),Vector3(size*.22,size*.23,size*.38),body_col)
  oval(b,Vector3(0,size*.43,-size*.29),Vector3(size*.13,size*.14,size*.15),head_col)
  cone(b,Vector3(0,size*.42,-size*.4),Vector3(0,size*.38,-size*.56),size*.044,Color("#d0a73c"))
  tri(b,Vector3(-size*.09,size*.22,size*.25),Vector3(size*.09,size*.22,size*.25),Vector3(0,size*.16,size*.57),body_col.darkened(.2))
  for s in [-1,1]:
   cone(b,Vector3(s*size*.095,size*.16,0),Vector3(s*size*.095,0,-size*.03),size*.017,Color("#ba7356"))
   oval(b,Vector3(s*size*.11,size*.47,-size*.31),Vector3(size*.035,size*.035,size*.035),Color("#262625"))
  wing(l,-1,size*1.35,size*.7,body_col,Color("#53545a"),k);wing(r,1,size*1.35,size*.7,body_col,Color("#53545a"),k)
  # Lift wing root to shoulder.
  for side in [l,r]:
   for tr in side:
    for i in 3:tr[i][1]+=size*.29
 elif k==2 or k==3:
  var size=.24 if k==2 else .47
  var col=Color("#756859") if k==2 else Color("#c28e60")
  var height=size*(.22 if k==2 else .35)
  oval(b,Vector3(0,height,0),Vector3(size*.22,size*.17,size*.42),col)
  oval(b,Vector3(0,height+size*.07,-size*.35),Vector3(size*.19,size*.18,size*.19),col.lightened(.08))
  for side in [-1,1]:
   if k==3:cone(b,Vector3(side*size*.12,height+size*.15,-size*.36),Vector3(side*size*.16,height+size*.34,-size*.35),size*.095,col)
   else:oval(b,Vector3(side*size*.14,height+size*.14,-size*.32),Vector3(size*.07,size*.08,size*.06),Color("#aa8f89"))
   oval(b,Vector3(side*size*.14,height+size*.11,-size*.43),Vector3(size*.027,size*.027,size*.027),Color("#242424"))
   for z in [-size*.24,size*.24]:
    var dst=l if (side<0)==(z<0) else r
    cone(dst,Vector3(side*size*.115,height,z),Vector3(side*size*.145,.006,z),size*.073,col.darkened(.10))
  var tail_a=Vector3(0,height,size*.36);var tail_b=Vector3(size*.11,height+size*(.02 if k==2 else .28),size*.64)
  cone(b,tail_a,tail_b,size*.069,col.darkened(.12))
  cone(b,tail_b,Vector3(size*.18,height+size*(.01 if k==2 else .55),size*(1.05 if k==2 else .83)),size*.033,col.darkened(.12))
 elif k==4:
  oval(b,Vector3.ZERO,Vector3(.008,.008,.027),Color("#20251b"))
  wing(l,-1,.055,.053,Color("#e29d29"),Color("#5b422f"),k);wing(r,1,.055,.053,Color("#e29d29"),Color("#5b422f"),k)
 elif k==5:
  oval(b,Vector3.ZERO,Vector3(.048,.065,.15),Color("#8caeac"))
  oval(b,Vector3(-.035,.02,-.10),Vector3(.012,.012,.012),Color("#262a2a"))
  oval(b,Vector3(.035,.02,-.10),Vector3(.012,.012,.012),Color("#262a2a"))
  tri(l,Vector3(0,0,.105),Vector3(0,.066,.23),Vector3(0,-.06,.225),Color("#508d90"))
  tri(r,Vector3(0,.04,0),Vector3(0,.095,.055),Vector3(0,.03,.085),Color("#508d90"))
 elif k==6:
  oval(b,Vector3.ZERO,Vector3(.006,.006,.01),Color("#242b25"))
  wing(l,-1,.014,.010,Color("#d9e5e0"),Color("#b7c8c1"),k);wing(r,1,.014,.010,Color("#d9e5e0"),Color("#b7c8c1"),k)
 else:
  oval(b,Vector3.ZERO,Vector3(.043,.045,.10),Color("#5b463b"))
  oval(b,Vector3(0,.016,-.07),Vector3(.04,.04,.05),Color("#573f37"))
  for side in [-1,1]:cone(b,Vector3(side*.028,.025,-.065),Vector3(side*.035,.085,-.07),.022,Color("#6c5146"))
  wing(l,-1,.21,.20,Color("#514445"),Color("#342c31"),k);wing(r,1,.21,.20,Color("#514445"),Color("#342c31"),k)
 return [b,l,r]
static func array_mesh(parts:Array)->ArrayMesh:
 var vertices=PackedVector3Array();var colors=PackedColorArray();var normals=PackedVector3Array()
 for t in parts:
  var a=Vector3(t[0][0],t[0][1],t[0][2]);var b=Vector3(t[1][0],t[1][1],t[1][2]);var c=Vector3(t[2][0],t[2][1],t[2][2])
  var n=(c-a).cross(b-a).normalized()
  for p in [a,b,c]:vertices.append(p);colors.append(Color(t[3][0],t[3][1],t[3][2]));normals.append(n)
 var data=[];data.resize(Mesh.ARRAY_MAX);data[Mesh.ARRAY_VERTEX]=vertices;data[Mesh.ARRAY_COLOR]=colors;data[Mesh.ARRAY_NORMAL]=normals
 var m=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
 var mat=StandardMaterial3D.new();mat.vertex_color_use_as_albedo=true;mat.cull_mode=BaseMaterial3D.CULL_DISABLED;mat.roughness=.85
 m.surface_set_material(0,mat);return m
