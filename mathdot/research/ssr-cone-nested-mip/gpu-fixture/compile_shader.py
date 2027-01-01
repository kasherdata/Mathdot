import ctypes as C,struct,sys
from pathlib import Path
lib=C.CDLL('libshaderc.so.1')
def fn(name,restype,argtypes):
 f=getattr(lib,name);f.restype=restype;f.argtypes=argtypes;return f
P=C.c_void_p;I=C.c_int;S=C.c_size_t;B=C.c_char_p
init=fn('shaderc_compiler_initialize',P,[]);opt=fn('shaderc_compile_options_initialize',P,[]);setenv=fn('shaderc_compile_options_set_target_env',None,[P,I,C.c_uint]);compile=fn('shaderc_compile_into_spv',P,[P,B,S,I,B,B,P]);status=fn('shaderc_result_get_compilation_status',I,[P]);msg=fn('shaderc_result_get_error_message',B,[P]);length=fn('shaderc_result_get_length',S,[P]);content=fn('shaderc_result_get_bytes',P,[P]);release=fn('shaderc_result_release',None,[P]);relopt=fn('shaderc_compile_options_release',None,[P]);relcomp=fn('shaderc_compiler_release',None,[P])
name=sys.argv[1] if len(sys.argv)>1 else 'encode.glsl';src=Path(name).read_bytes();c=init();o=opt();setenv(o,0,0x401000);r=compile(c,src,len(src),2,name.encode(),b'main',o);st=status(r);print('status',st,'message',msg(r).decode())
if st==0:
 data=C.string_at(content(r),length(r));Path(name+'.spv').write_bytes(data)
 words=struct.unpack('<%dI'%(len(data)//4),data);i=5;decor=fma=0
 while i<len(words):
  wc,op=words[i]>>16,words[i]&0xffff
  if op==71 and wc>=3 and words[i+2]==42:decor+=1
  if op==12 and wc>=5 and words[i+4]==50:fma+=1
  if wc==0:raise RuntimeError('bad instruction')
  i+=wc
 print('spirv_bytes',len(data),'NoContraction',decor,'Fma',fma)
release(r);relopt(o);relcomp(c);sys.exit(0 if st==0 else 1)
