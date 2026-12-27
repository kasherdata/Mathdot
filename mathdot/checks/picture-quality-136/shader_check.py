"""Compile the full TAA resolve compute source via system shaderc.
Can also be imported by the SDFGI review's full compute shader check.
"""
import argparse
import ctypes as C
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
SHADERS = ROOT / "servers/rendering/renderer_rd/shaders"

def shader_source(path, defines):
    text=Path(path).read_text()
    text=re.sub(r'^#\[compute\]\s*$', '', text, flags=re.M)
    text=text.replace('#VERSION_DEFINES', '\n'.join('#define '+d for d in defines))
    def include(m):
        return shader_source(Path(path).parent/m.group(1), ())
    return re.sub(r'^#include "([^"]+)"\s*$', include, text, flags=re.M)

def compile_spirv(text, kind=2):
    c = C.CDLL("libshaderc.so.1")
    c.shaderc_compiler_initialize.restype = C.c_void_p
    c.shaderc_compiler_release.argtypes = [C.c_void_p]
    c.shaderc_compile_into_spv.argtypes = [C.c_void_p,C.c_char_p,C.c_size_t,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p]
    c.shaderc_compile_into_spv.restype = C.c_void_p
    c.shaderc_result_get_compilation_status.argtypes = [C.c_void_p]
    c.shaderc_result_get_error_message.argtypes = [C.c_void_p]
    c.shaderc_result_get_error_message.restype = C.c_char_p
    c.shaderc_result_get_length.argtypes = [C.c_void_p]
    c.shaderc_result_get_length.restype = C.c_size_t
    c.shaderc_result_get_bytes.argtypes = [C.c_void_p]
    c.shaderc_result_get_bytes.restype = C.c_void_p
    c.shaderc_result_release.argtypes = [C.c_void_p]
    compiler = c.shaderc_compiler_initialize()
    assert compiler
    b = text.encode()
    r = c.shaderc_compile_into_spv(compiler,b,len(b),kind,b"mathdot_check.glsl",b"main",None)
    assert r
    try:
        assert c.shaderc_result_get_compilation_status(r)==0,c.shaderc_result_get_error_message(r).decode()
        return C.string_at(c.shaderc_result_get_bytes(r),c.shaderc_result_get_length(r))
    finally:
        c.shaderc_result_release(r)
        c.shaderc_compiler_release(compiler)

if __name__ == "__main__":
    p=SHADERS/"effects/taa_resolve.glsl"
    off=compile_spirv(shader_source(p,["MODE_TAA_RESOLVE"]))
    on=compile_spirv(shader_source(p,["MODE_TAA_RESOLVE","MATHDOT_SHARPER_TAA"]))
    print("Full TAA resolve compute shader SPIR-V bytes: OFF",len(off),"ON",len(on))
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline", help="Git revision of the unmodified TAA shader.")
    args=parser.parse_args()
    if args.baseline:
        old=subprocess.check_output(["git","show",args.baseline+":servers/rendering/renderer_rd/shaders/effects/taa_resolve.glsl"],cwd=ROOT,text=True)
        old=re.sub(r'^#\[compute\]\s*$', '', old, flags=re.M).replace('#VERSION_DEFINES','#define MODE_TAA_RESOLVE')
        assert compile_spirv(old)==off
        print("OFF full shader SPIR-V byte-identical to baseline")
