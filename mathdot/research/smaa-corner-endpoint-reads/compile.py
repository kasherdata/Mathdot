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
        if op in (180,181,129,79,87,88,95,169,128,170,171,250,133,131):
            key=str(op);o=out.setdefault(key,[0,0]);o[0]+=1;o[1]+=widths.get(a[0],1)
        i+=count
    return out
here=Path(__file__).resolve().parent
source=(here.parents[2]/'servers/rendering/renderer_rd/shaders/effects/smaa_weight_calculation.glsl').read_text()
assert sha1(('blob '+str(len(source.encode()))+'\0').encode()+source.encode()).hexdigest()=='b92ea29402c3fb2524ebf0dee268e32d76772d2c'
source=source.split('#[fragment]',1)[1]
a=source.index('void SMAADetectHorizontalCornerPattern')
z=source.index('\nvoid main()',a)
candidate=source[:a]+(here/'candidate.glsl.txt').read_text()+source[z:]
c=init();ret=[]
for name,src in [('native',source),('candidate',candidate)]:
    for opt in (0,2):
        s=src.encode();o=optinit();setopt(o,opt)
        res=comp(c,s,len(s),1,name.encode(),b'main',o)
        assert status(res)==0,err(res).decode()
        blob=C.string_at(data(res),length(res))
        ret.append(dict(mode=name,opt=opt,bytes=len(blob),instructions=instructions(blob)))
        release(res);optdestroy(o)
destroy(c);print(json.dumps(ret,indent=2))
