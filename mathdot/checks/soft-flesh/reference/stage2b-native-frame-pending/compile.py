import ctypes as c,hashlib,struct,sys
from pathlib import Path
l=c.CDLL('/usr/lib/x86_64-linux-gnu/libshaderc.so.1')
def api(n,r,a):
 f=getattr(l,n);f.restype=r;f.argtypes=a;return f
ptr=c.c_void_p; sz=c.c_size_t; st=c.c_char_p; ui=c.c_int
init=api('shaderc_compiler_initialize',ptr,[]); rel=api('shaderc_compiler_release',None,[ptr])
opt=api('shaderc_compile_options_initialize',ptr,[])
optrel=api('shaderc_compile_options_release',None,[ptr])
compile=api('shaderc_compile_into_spv',ptr,[ptr,st,sz,ui,st,st,ptr])
status=api('shaderc_result_get_compilation_status',ui,[ptr]);error=api('shaderc_result_get_error_message',st,[ptr])
length=api('shaderc_result_get_length',sz,[ptr]);data=api('shaderc_result_get_bytes',ptr,[ptr])
rrel=api('shaderc_result_release',None,[ptr]);compiler=init();options=opt()
for f in sys.argv[1:]:
 b=Path(f).read_bytes();r=compile(compiler,b,len(b),2,f.encode(),b'main',options)
 assert status(r)==0,error(r)
 output=c.string_at(data(r),length(r));p=Path(f+'.spv');p.write_bytes(output)
 words=struct.unpack('<%dI'%(len(output)//4),output);i=5;arrlength=0
 while i<len(words):
  count=words[i]>>16;opcode=words[i]&0xffff
  assert count>0
  arrlength+=int(opcode==68);i+=count
 assert i==len(words)
 print(f,'srcSHA',hashlib.sha256(b).hexdigest(),'SPV',len(output),'SPVsha',hashlib.sha256(output).hexdigest(),'OpArrayLength',arrlength)
 rrel(r)
optrel(options);rel(compiler)
