extends RefCounted
# Independent stock-only numeric oracle, actual linked module preferred.
func step_grid(q:PackedFloat32Array,solid:PackedByteArray,target:PackedFloat32Array,wakes:PackedFloat32Array,s:Dictionary)->Dictionary:
 var n:int=s.n;var span:float=s.span;var dt:float=s.dt;var wx:float=s.wind_x;var wz:float=s.wind_z;var diff:float=s.diffusion;var relax:float=s.relax;var sz:=n*n
 if n<8 or n>96 or span<n*.2 or span>200. or dt<=0. or dt>.12 or abs(wx)>2.5 or abs(wz)>2.5 or diff<0. or diff>.6 or relax<0. or relax>3. or q.size()!=sz or solid.size()!=sz or target.size()!=sz or wakes.size()>384 or wakes.size()%6!=0:return {"error":"Invalid parameters"}
 var u:=PackedFloat32Array();var v:=PackedFloat32Array();u.resize(sz);v.resize(sz);u.fill(wx);v.fill(wz)
 for i in range(0,wakes.size(),6):
  var x:=wakes[i];var z:=wakes[i+1];var radius:=wakes[i+2];var amount:=wakes[i+3];var vx:=wakes[i+4];var vz:=wakes[i+5];var h:=span/n
  if not Vector2(x,z).is_finite() or radius<.2 or radius>8. or amount<0. or amount>1. or not Vector2(vx,vz).is_finite() or abs(vx)>30. or abs(vz)>30.:return {"error":"Bad wake"}
  var speed:=Vector2(vx,vz).length();var gain:=amount*minf(2.,.3+.45*speed);var tx:=vx/speed if speed>.001 else 0.;var tz:=vz/speed if speed>.001 else 0.
  for j in range(maxi(0,floori((z-radius)/h)),mini(n-1,floori((z+radius)/h))+1):
   for k in range(maxi(0,floori((x-radius)/h)),mini(n-1,floori((x+radius)/h))+1):
    var at:=j*n+k
    if solid[at]:continue
    var dx:float=(k+.5)*h-x;var dz:float=(j+.5)*h-z;var distance:=Vector2(dx,dz).length()
    if distance>=radius:continue
    var a:=gain*(1.-smoothstep(0.,1.,distance/radius));var inv:=1./maxf(h*.35,distance);u[at]+=a*(dx*inv+.28*tx-.24*dz*inv);v[at]+=a*(dz*inv+.28*tz+.24*dx*inv)
 var max_speed:=0.;var before:=0.
 for at in sz:
  if not is_finite(q[at]) or q[at]<0. or q[at]>1000. or not is_finite(target[at]) or target[at]<0. or target[at]>4. or (solid[at] and q[at]!=0.):return {"error":"Invalid density"}
  var speed:=Vector2(u[at],v[at]).length()
  if speed>2.5:u[at]*=2.5/speed;v[at]*=2.5/speed;speed=2.5
  max_speed=maxf(max_speed,speed);before+=q[at]
 var outgoing:=PackedFloat64Array();outgoing.resize(sz);var delta:=PackedFloat64Array();delta.resize(sz);var edges:Array[Vector3]=[];var cell:=span/n
 for z in n:
  for x in n:
   var at:=z*n+x
   if solid[at]:continue
   for axis in 2:
    if (axis==0 and x+1>=n) or (axis==1 and z+1>=n):continue
    var other:=at+(1 if axis==0 else n)
    if solid[other]:continue
    var vel:float=(u[at]+u[other])*.5 if axis==0 else (v[at]+v[other])*.5
    var flux:=dt*(vel/cell*(q[at] if vel>=0. else q[other])+diff/(cell*cell)*(q[at]-q[other]));outgoing[at if flux>0. else other]+=absf(flux);edges.append(Vector3(at,other,flux))
 var scales:=PackedFloat64Array();scales.resize(sz);scales.fill(1.);var limited:=false
 for k in sz:
  if outgoing[k]>q[k]:scales[k]=.999999*q[k]/outgoing[k];limited=true
 for e in edges:
  var a:=int(e.x);var b:=int(e.y);var m:=e.z*scales[a if e.z>=0. else b];delta[a]-=m;delta[b]+=m
 var density:=PackedFloat32Array();density.resize(sz);var after:=0.;var transported:=0.;var net:=0.;var mx:=0.;var alpha:=1.-exp(-relax*dt)
 for k in sz:
  var d:=maxf(0.,q[k]+delta[k]);transported+=d;var final:=0. if solid[k] else d+(target[k]-d)*alpha;density[k]=final;after+=density[k];net+=final-d;mx=maxf(mx,final)
 return {"density":density,"before":before,"transported":transported,"after":after,"source_net":net,"max_speed":max_speed,"max_density":mx,"limited":limited}
