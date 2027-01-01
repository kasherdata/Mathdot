"""Optional original English text fixture; uses locally installed CMU Flite, no voice/model distributed."""
import ctypes as C, json, pathlib
P=pathlib.Path(__file__).parent
f=C.CDLL("libflite.so.1",mode=C.RTLD_GLOBAL)
v=C.CDLL("libflite_cmu_us_kal.so.1")
def fn(lib,name,args,ret):
 x=getattr(lib,name);x.argtypes=args;x.restype=ret;return x
ptr=C.c_void_p;string=C.c_char_p
fn(f,"flite_init",[],C.c_int)()
voice=fn(v,"register_cmu_us_kal",[string],ptr)(None)
u=fn(f,"flite_synth_text",[string,ptr],ptr)(b"Please bring my blue map.",voice)
relation=fn(f,"utt_relation",[ptr,string],ptr)(u,b"Segment")
it=fn(f,"relation_head",[ptr],ptr)(relation)
name=fn(f,"item_feat_string",[ptr,string],string)
end=fn(f,"item_feat_float",[ptr,string],C.c_float)
nxt=fn(f,"item_next",[ptr],ptr)
groups={"pau":0,"p":1,"b":1,"m":1,"f":2,"v":2,"th":3,"dh":3,"t":4,"d":4,"k":5,"g":5,"ng":5,"sh":6,"zh":6,"ch":6,"jh":6,"s":7,"z":7,"n":8,"l":8,"r":9,"er":9,"aa":10,"ae":10,"ah":10,"ax":10,"ay":10,"eh":11,"ey":11,"ih":12,"iy":12,"ao":13,"ow":13,"oy":13,"uh":14,"uw":14,"w":14,"y":12,"hh":10}
rows=[];details=[];start=0.
while it:
 phone=name(it,b"name").decode();stop=float(end(it,b"end"))
 if stop>start:
  if phone not in groups:raise ValueError(phone)
  rows.append([start,stop,groups[phone],.7 if groups[phone]>=10 else .35])
  details.append([phone,start,stop])
 start=stop;it=nxt(it)
wave=fn(f,"utt_wave",[ptr],ptr)(u)
fn(f,"cst_wave_save_riff",[ptr,string],C.c_int)(wave,str(P/"synthetic_voice.wav").encode())
fn(f,"delete_utterance",[ptr],None)(u)
(P/"synthetic_cues.json").write_text(json.dumps({"sentence":"Please bring my blue map.","cues":rows,"phones":details},indent=2)+"\n")
print(len(rows),"phones",start,"seconds",details)
