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

