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
