from pathlib import Path
import ctypes as C, struct, json
from hashlib import sha1
lib=C.CDLL('libshaderc.so.1')
def fun(n,r,*a):
    f=getattr(lib,n);f.restype=r;f.argtypes=a;return f
P=C.c_void_p; S=C.c_char_p; I=C.c_int; Z=C.c_size_t
init=fun('shaderc_compiler_initialize',P)
optinit=fun('shaderc_compile_options_initialize',P)
setopt=fun('shaderc_compile_options_set_optimization_level',None,P,I)
comp=fun('shaderc_compile_into_spv',P,P,S,Z,I,S,S,P)
status=fun('shaderc_result_get_compilation_status',I,P)
err=fun('shaderc_result_get_error_message',S,P)
length=fun('shaderc_result_get_length',Z,P)
data=fun('shaderc_result_get_bytes',P,P)
release=fun('shaderc_result_release',None,P)
optdestroy=fun('shaderc_compile_options_release',None,P)
destroy=fun('shaderc_compiler_release',None,P)
def instructions(blob):
    w=struct.unpack('<%dI'%(len(blob)//4),blob); i=5; out={}; widths={}
    while i<len(w):
        count,op=w[i]>>16,w[i]&65535
        assert count>0
        a=w[i+1:i+count]
        if op==23: widths[a[0]]=a[2]
        if op==12 and len(a)>=4:
            key='ext_'+str(a[3]);o=out.setdefault(key,[0,0]);o[0]+=1;o[1]+=widths.get(a[0],1)
        if op in (180,181,129,79,87,88,95,96,97,169,128,170,171,250,133,131,136,148):
            key=str(op);o=out.setdefault(key,[0,0]);o[0]+=1;o[1]+=widths.get(a[0],1)
        i+=count
    return out





s=Path(__file__).with_name('physical_height.frag').read_text();c=init();rows=[]
for mode in ['RANK1']:
 for fade in [False,True]:
  for opt in [0,2]:
   src=s.replace('#version 450','#version 450\n#define '+mode+('\n#define FADE_WIDE' if fade else '')).encode();o=optinit();setopt(o,opt)
   r=comp(c,src,len(src),1,b'microtile.frag',b'main',o);assert status(r)==0,err(r).decode()
   b=C.string_at(data(r),length(r));rows.append(dict(mode=mode,fade=fade,opt=opt,bytes=len(b),instructions=instructions(b)))
   release(r);optdestroy(o)
destroy(c);print(json.dumps(rows,indent=2))
