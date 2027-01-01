@tool
extends Resource
@export var duration:float
@export var sample_rate:float
@export var looping:bool
@export var nominal_speed:float
@export var feet:PackedStringArray
@export var flags:PackedByteArray
func contact_mask(time:float)->int:
 if flags.is_empty() or duration<=0:return 0
 var t:=fposmod(time,duration) if looping else clampf(time,0,duration)
 return flags[mini(flags.size()-1,int(floor(t/duration*flags.size())))]


# Phase for an existing free foot with the opposite planted, if discoverable.
func free_phase(side:int)->float:
 if side<0 or side>1 or flags.is_empty():return -1.0
 var free_bit:=1<<side
 var other_bit:=1<<(1-side)
 for i in flags.size():
  var prev:=flags[posmod(i-1,flags.size())]
  if (flags[i]&free_bit)==0 and (flags[i]&other_bit)!=0 and (prev&free_bit)!=0:return float(i)/flags.size()
 for i in flags.size():
  if (flags[i]&free_bit)==0 and (flags[i]&other_bit)!=0:return float(i)/flags.size()
 return -1.0

func land_phase(side:int)->float:
 if side<0 or side>1 or flags.is_empty():return -1.0
 var bit:=1<<side
 var other:=1<<(1-side)
 for i in flags.size():
  var prev:=flags[posmod(i-1,flags.size())]
  if (flags[i]&bit)!=0 and (flags[i]&other)==0 and (prev&bit)==0:return float(i)/flags.size()
 for i in flags.size():
  if flags[i]&bit:return float(i)/flags.size()
 return -1.0

func remaining_contact(side:int,time:float)->float:
 if side<0 or side>1 or flags.is_empty() or duration<=0:return 0.0
 var t:=fposmod(time,duration) if looping else clampf(time,0,duration)
 var step:=duration/flags.size()
 var index:=mini(flags.size()-1,int(floor(t/step)))
 var bit:=1<<side
 var count:=0
 while count<flags.size():
  var j:=index+count
  if not looping and j>=flags.size():break
  if not flags[j%flags.size()]&bit:break
  count+=1
 return maxf(0,count*step-(t-index*step))
func nearest_phase(mask:int,phase:float)->float:
 var best:=-1.0
 var distance:=INF
 for i in flags.size():
  if flags[i]!=mask:continue
  var p:=float(i)/flags.size()
  var d:=absf(p-phase)
  if looping:d=minf(d,1-d)
  if d<distance:distance=d;best=p
 return best
