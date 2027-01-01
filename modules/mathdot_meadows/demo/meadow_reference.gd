extends RefCounted
# Independent GDScript sampler for stock-engine demonstration; native preferred.
static func _hash(x:int)->int:
 x=(x^(x>>16))&0xffffffff
 x=(x*0x7feb352d)&0xffffffff
 x=(x^(x>>15))&0xffffffff
 x=(x*0x846ca68b)&0xffffffff
 return (x^(x>>16))&0xffffffff
static func rng(x:int,z:int,s:int,k:int)->float:
 return float(_hash(((x*0x9e3779b9)^(z*0x85ebca6b)^s^k)&0xffffffff)>>8)/16777216.0
static func field(x:float,z:float,s:int)->float:
 var a:=floori(x);var b:=floori(z);var u:=smoothstep(0.,1.,x-a);var v:=smoothstep(0.,1.,z-b)
 return lerpf(lerpf(rng(a,b,s,1),rng(a+1,b,s,1),u),lerpf(rng(a,b+1,s,1),rng(a+1,b+1,s,1),u),v)
static func grid(g:PackedFloat32Array,n:int,u:float,v:float,default:float)->float:
 if g.is_empty():return default
 u=clampf(u,0.,1.)*(n-1);v=clampf(v,0.,1.)*(n-1)
 var x:=mini(floori(u),n-2);var z:=mini(floori(v),n-2);u-=x;v-=z
 return lerpf(lerpf(g[z*n+x],g[z*n+x+1],u),lerpf(g[(z+1)*n+x],g[(z+1)*n+x+1],u),v)
func bake_tile(s:Dictionary,den:PackedFloat32Array,hei:PackedFloat32Array,n:int)->Dictionary:
 var cells:int=s.get("cells",80);var spacing:float=s.get("spacing",.2);var seed:int=s.get("seed",1);var gx:int=s.get("gx",0);var gz:int=s.get("gz",0);var density:float=s.get("density",.9);var bh:float=s.get("height",.34);var bw:float=s.get("width",.029);var dryness:float=s.get("dry",.15)
 if cells<1 or cells>256 or spacing<.015 or spacing>4. or abs(gx)>10000000 or abs(gz)>10000000 or density<0. or density>1. or bh<.02 or bh>2. or bw<.002 or bw>.25 or dryness<0. or dryness>1. or n<0 or n>257:return {"error":"Invalid bounded tile settings"}
 for g in [den,hei]:
  if not g.is_empty() and (n<2 or g.size()!=n*n):return {"error":"Grid size mismatch"}
 var a:=PackedFloat32Array();var b:=PackedFloat32Array()
 for j in cells:
  for i in cells:
   var x:float=(i+.10+.80*rng(gx+i,gz+j,seed,2))*spacing;var z:float=(j+.10+.80*rng(gx+i,gz+j,seed,3))*spacing
   var wx:float=gx*spacing+x;var wz:float=gz*spacing+z;var u:float=x/(cells*spacing);var v:float=z/(cells*spacing)
   var cluster:=field(wx*.48,wz*.48,seed+31);var broad:=field(wx*.085,wz*.085,seed+13)
   if rng(gx+i,gz+j,seed,4)>=density*grid(den,n,u,v,1.)*(.48+.52*cluster):continue
   var dry:=smoothstep(0.,1.,(broad+dryness-.65)*2.4);var species:=rng(gx+i,gz+j,seed,5);var kind:=2. if species<.025 else (1. if species<.105 else 0.)
   var h:=bh*(.58+.66*rng(gx+i,gz+j,seed,6))*(.8+.4*cluster)*(1.4 if kind==1. else (.75 if kind==2. else 1.));var w:=bw*(.7+.6*rng(gx+i,gz+j,seed,7));var angle:=rng(gx+i,gz+j,seed,8)*TAU;var rank:=rng(gx+i,gz+j,seed,10)
   var values:=PackedFloat32Array([cos(angle)*w,0.,sin(angle)*w,x,0.,h,0.,grid(hei,n,u,v,0.),-sin(angle)*w,0.,cos(angle)*w,z,kind,dry,rng(gx+i,gz+j,seed,9),rank]);a.append_array(values)
   if rank<.25:b.append_array(values)
 @warning_ignore("integer_division")
 return {"buffer":a,"lod":b,"count":a.size()/16,"lod_count":b.size()/16}
