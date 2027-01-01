"""Compile actual GLSL with installed libshaderc and inspect SPIR-V; Vulkan availability probe only."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import struct

def shader_compile(src):
    lib=C.CDLL('libshaderc.so.1')
    lib.shaderc_compiler_initialize.restype=C.c_void_p
    lib.shaderc_compiler_release.argtypes=[C.c_void_p]
    lib.shaderc_compile_into_spv.argtypes=[C.c_void_p,C.c_char_p,C.c_size_t,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p]
    lib.shaderc_compile_into_spv.restype=C.c_void_p
    lib.shaderc_result_get_compilation_status.argtypes=[C.c_void_p]
    lib.shaderc_result_get_compilation_status.restype=C.c_int
    lib.shaderc_result_get_length.argtypes=[C.c_void_p]
    lib.shaderc_result_get_length.restype=C.c_size_t
    lib.shaderc_result_get_bytes.argtypes=[C.c_void_p]
    lib.shaderc_result_get_bytes.restype=C.c_void_p
    lib.shaderc_result_get_error_message.argtypes=[C.c_void_p]
    lib.shaderc_result_get_error_message.restype=C.c_char_p
    lib.shaderc_result_release.argtypes=[C.c_void_p]
    compiler=lib.shaderc_compiler_initialize()
    assert compiler
    # shaderc_compute_shader=2 in the shaderc C API.
    r=lib.shaderc_compile_into_spv(compiler,src,len(src),2,b'component_active_axis.comp.glsl',b'main',None)
    assert r
    code=lib.shaderc_result_get_compilation_status(r)
    log=lib.shaderc_result_get_error_message(r).decode('utf-8')
    spv=C.string_at(lib.shaderc_result_get_bytes(r),lib.shaderc_result_get_length(r)) if code==0 else b''
    lib.shaderc_result_release(r)
    lib.shaderc_compiler_release(compiler)
    return code,log,spv

def reflect(data):
    assert len(data)%4==0 and len(data)>=20
    words=struct.unpack('<%dI'%(len(data)//4),data)
    assert words[0]==0x07230203
    pos=5
    entries=[]; modes=[]; binding={}; setnum={}; names={}; offsets={}; strides={}
    while pos<len(words):
        count=words[pos]>>16;op=words[pos]&0xffff
        assert count>0 and pos+count<=len(words)
        args=words[pos+1:pos+count]
        if op==5: # OpName
            names[args[0]]=struct.pack('<%dI'%(len(args)-1),*args[1:]).split(b'\x00',1)[0].decode()
        elif op==72 and len(args)>=4 and args[2]==35: # OpMemberDecorate Offset
            offsets.setdefault(args[0],{})[args[1]]=args[3]
        elif op==15: # OpEntryPoint, GLCompute = 5
            entries.append((args[0],args[1]))
        elif op==16 and args[1]==17: # LocalSize
            modes.append((args[0],*args[2:]))
        elif op==71: # OpDecorate
            if args[1]==33: binding[args[0]]=args[2]
            if args[1]==34: setnum[args[0]]=args[2]
            if args[1]==6: strides[args[0]]=args[2]
        pos+=count
    assert pos==len(words)
    assert len(entries)==1 and entries[0][0]==5
    assert modes==[(entries[0][1],1,1,1)]
    assert sorted((setnum[k],v) for k,v in binding.items())==[(0,0),(0,1),(0,2),(0,3)]
    layouts={names.get(k,str(k)):list(v.values()) for k,v in offsets.items()}
    assert layouts['Fixture']==[0,16,32,48,64,80,96]
    assert layouts['NodeInput']==[0,16,32,48,64]
    assert layouts['NodeOutput']==[0,16,32]
    assert {16,48,80}.issubset(set(strides.values()))
    return dict(struct_offsets=layouts,array_strides=sorted(set(strides.values())),words=len(words),version=hex(words[1]),entry_model=entries[0][0],local_size=list(modes[0][1:]),descriptor_bindings=sorted((setnum[k],v) for k,v in binding.items()))

def vulkan_probe():
    class Info(C.Structure):
        _fields_=[('sType',C.c_uint32),('pNext',C.c_void_p),('flags',C.c_uint32),('pApplicationInfo',C.c_void_p),('enabledLayerCount',C.c_uint32),('ppEnabledLayerNames',C.c_void_p),('enabledExtensionCount',C.c_uint32),('ppEnabledExtensionNames',C.c_void_p)]
    lib=C.CDLL('libvulkan.so.1')
    lib.vkCreateInstance.argtypes=[C.POINTER(Info),C.c_void_p,C.POINTER(C.c_void_p)]
    lib.vkCreateInstance.restype=C.c_int32
    instance=C.c_void_p()
    r=lib.vkCreateInstance(C.byref(Info(1,None,0,None,0,None,0,None)),None,C.byref(instance))
    out=dict(vkCreateInstance=int(r),device_count=None)
    if r==0:
        lib.vkEnumeratePhysicalDevices.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.c_void_p]
        lib.vkEnumeratePhysicalDevices.restype=C.c_int32
        count=C.c_uint32()
        out['vkEnumeratePhysicalDevices']=int(lib.vkEnumeratePhysicalDevices(instance,C.byref(count),None))
        out['device_count']=int(count.value)
        lib.vkDestroyInstance.argtypes=[C.c_void_p,C.c_void_p]
        lib.vkDestroyInstance(instance,None)
    return out

def main():
    src=Path(__file__).with_name('component_active_axis.comp.glsl').read_bytes()
    status,log,data=shader_compile(src)
    assert status==0,log
    bad,negative_log,_=shader_compile(b'#version 450\nlayout(local_size_x=1) in;\nvoid main(){ @bad; }')
    assert bad!=0 and negative_log
    result=dict(compiler='installed libshaderc.so.1',compile_status=status,log=log,negative_compile_status=bad,negative_compile_log=negative_log,shader_sha256=hashlib.sha256(src).hexdigest(),spirv_sha256=hashlib.sha256(data).hexdigest(),spirv_bytes=len(data),reflection=reflect(data),vulkan=vulkan_probe(),dispatch_executed=False)
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=='__main__':
    main()
