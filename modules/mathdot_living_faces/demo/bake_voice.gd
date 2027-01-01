@tool
extends RefCounted
# No speech recognition model: optional externally timed phones; otherwise acoustic-only preview.
# Editor/loading call with decoded 16-bit PCM WAV resource, returns rows and envelope frames.
static func bake(wav:AudioStreamWAV, phone_rows:Array=[])->Dictionary:
 if wav==null or wav.format!=AudioStreamWAV.FORMAT_16_BITS or wav.mix_rate<8000 or wav.mix_rate>192000:
  return {"ok":false,"error":"Expected uncompressed 16-bit WAV, 8..192kHz"}
 var bytes=wav.data
 var channels=2 if wav.stereo else 1
 var frames=bytes.size()/(2*channels)
 if frames<=0 or frames>wav.mix_rate*600:return {"ok":false,"error":"Empty or over 10-minute editor bake"}
 var envelope=[]
 var count=maxi(2,roundi(wav.mix_rate*.02))
 for offset in range(0,frames,count):
  var n=mini(count,frames-offset)
  var p=0.0;var diff=0.0;var previous=0.0
  for i in n:
   var value=0.0
   for ch in channels:value+=bytes.decode_s16((offset+i)*channels*2+ch*2)/32768.0/channels
   p+=value*value
   if i>0:diff+=(value-previous)*(value-previous)
   previous=value
  envelope.append([float(offset)/wav.mix_rate,clampf((sqrt(p/n)-.006)/.12,0,1),clampf(sqrt(diff/maxf(1e-12,p))*.9,0,1)])
 var end=0.0
 for row in phone_rows:
  if not row is Array or row.size()!=4 or row[0]<end or row[1]<=row[0] or row[1]>float(frames)/wav.mix_rate+.02 or row[2]<0 or row[2]>=15 or row[3]<0 or row[3]>1:
   return {"ok":false,"error":"Expected valid sorted phone timings in the audio interval"}
  end=row[1]
 return {"ok":true,"duration":float(frames)/wav.mix_rate,"envelope":envelope,"cues":phone_rows.duplicate(true),"mode":"timed_phones" if not phone_rows.is_empty() else "acoustic_only"}
static func save_bake(path:String,baked:Dictionary)->bool:
 if not baked.get("ok",false) or not path.begins_with("res://") or not path.ends_with(".json") or FileAccess.file_exists(path):return false
 var f=FileAccess.open(path,FileAccess.WRITE)
 if f==null:return false
 f.store_string(JSON.stringify(baked));return true

# Rhubarb's independent editor/CLI output, never execute external commands inside the game.
static func import_rhubarb(value:Dictionary)->Dictionary:
 var map={"A":1,"B":12,"C":11,"D":10,"E":13,"F":14,"G":2,"H":8,"X":0}
 if not value.get("mouthCues",null) is Array:return {"ok":false,"error":"Missing Rhubarb mouthCues."}
 var rows=[];var last=0.0
 for c in value.mouthCues:
  if not c is Dictionary or not c.has("start") or not c.has("end") or not map.has(c.get("value","")):return {"ok":false,"error":"Invalid Rhubarb cue."}
  var a=float(c.start);var b=float(c.end)
  if not is_finite(a) or not is_finite(b) or a<last or b<=a:return {"ok":false,"error":"Unsorted/nonfinite cue."}
  rows.append([a,b,map[c.value],.55]);last=b
 return {"ok":true,"cues":rows}
