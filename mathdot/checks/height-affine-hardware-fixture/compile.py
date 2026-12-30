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
        if op in (180,181,129,79,87,88,95,169,128,170,171,250,133,131,136,148):
            key=str(op);o=out.setdefault(key,[0,0]);o[0]+=1;o[1]+=widths.get(a[0],1)
        i+=count
    return out



def reflect(blob):
 w=struct.unpack('<%dI'%(len(blob)//4),blob);i=5;b={};s={};ops={}
 while i<len(w):
  c,op=w[i]>>16,w[i]&65535;assert c>0;a=w[i+1:i+c];ops[str(op)]=ops.get(str(op),0)+1
  if op==71 and len(a)>=3:
   if a[1]==33:b[a[0]]=a[2]
   if a[1]==34:s[a[0]]=a[2]
  i+=c
 return sorted(v for k,v in b.items() if s.get(k)==0),{k:ops.get(k,0) for k in ['61','65','87','88','95','128','129','131','133','136','246','250']}
c=init();rows=[];root=Path(__file__).resolve().parent
cases=[('probe',root.joinpath('probe.comp.txt').read_text(),o) for o in [0,2]]
src=root.joinpath('time.comp.txt').read_text()
for m in [0,1,3,4,5,6]:
 for op in range(4):
  cases.append((f'm{m}-op{op}',src.replace('#version 450','#version 450\n#define MODE '+str(m)+'\n#define OP '+str(op)),2))
for label,s,opt in cases:
 src=s.encode();o=optinit();setopt(o,opt)
 r=comp(c,src,len(src),2,b'height.comp',b'main',o);assert status(r)==0,(label,err(r).decode())
 b=C.string_at(data(r),length(r));bind,ops=reflect(b);rows.append(dict(label=label,opt=opt,bytes=len(b),bindings=bind,static_ops=ops,sha1=sha1(b).hexdigest()))
 release(r);optdestroy(o)
destroy(c);print(json.dumps(rows,indent=2))
