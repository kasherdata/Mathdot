#!/usr/bin/env python3
'''Shader variants via system shaderc, original vs candidate legacy SPIR-V bytes.
No actual engine or GPU execution. Uses the same pseudo filename and defines.
'''
import ctypes as C, pathlib, re, json, hashlib, sys
lib=C.CDLL('libshaderc.so.1')
def f(n,r,*args):
 a=getattr(lib,n);a.restype=r;a.argtypes=args;return a
ptr=C.c_void_p;sz=C.c_size_t;u=C.c_int;strp=C.c_char_p
init=f('shaderc_compiler_initialize',ptr);release=f('shaderc_compiler_release',None,ptr);opt=f('shaderc_compile_options_initialize',ptr);optfree=f('shaderc_compile_options_release',None,ptr)
compile=f('shaderc_compile_into_spv',ptr,ptr,strp,sz,u,strp,strp,ptr);status=f('shaderc_result_get_compilation_status',u,ptr);err=f('shaderc_result_get_error_message',strp,ptr);length=f('shaderc_result_get_length',sz,ptr);buf=f('shaderc_result_get_bytes',ptr,ptr);rfree=f('shaderc_result_release',None,ptr)
def variants(path):
 s=pathlib.Path(path).read_text();vs,src=s.split('#[compute]',1);defs={k:bytes(v,'utf8').decode('unicode_escape') for k,v in re.findall(r'^(\w+)\s*=\s*"([^"\n]*)";',vs,re.M)};return {k:src.replace('#VERSION_DEFINES',v) for k,v in defs.items()}
def run(path):
 out={};c=init();o=opt();assert c and o
 try:
  for name,s in variants(path).items():
   code=s.encode();r=compile(c,code,len(code),2,b'mathdot_flesh.glsl',b'main',o);assert r
   try:
    if status(r)!=0:raise RuntimeError(name+': '+err(r).decode())
    b=C.string_at(buf(r),length(r));out[name]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
   finally:rfree(r)
 finally:optfree(o);release(c)
 return out
if __name__=='__main__':
 a=run(sys.argv[1]);b=run(sys.argv[2]);same={k:a[k]==b.get(k) for k in a};print(json.dumps({'scope':'system shaderc compiler, no GPU runtime','legacy':a,'candidate':b,'legacy_byte_identical':same},indent=2));assert all(same.values())
