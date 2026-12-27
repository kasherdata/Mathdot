"""Compile full SDFGI integration/store/scroll plus deferred GI shader variants."""
import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location("compile_helpers",Path(__file__).resolve().parents[1]/"picture-quality-136/shader_check.py")
h=importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
count=0
for mode in ("MODE_PROCESS","MODE_STORE","MODE_SCROLL","MODE_SCROLL_STORE"):
    for array in (False,True):
        defines=["OCT_SIZE 6","SH_SIZE 16",mode]+(["USE_RADIANCE_OCTMAP_ARRAY"] if array else [])
        spirv=h.compile_spirv(h.shader_source(h.SHADERS/"environment/sdfgi_integrate.glsl",defines))
        print(mode, "array" if array else "single",len(spirv))
        count+=1
variants=[["USE_VOXEL_GI_INSTANCES"],["USE_VOXEL_GI_INSTANCES","SAMPLE_VOXEL_GI_NEAREST"],["USE_SDFGI"],["USE_SDFGI","USE_VOXEL_GI_INSTANCES"],["USE_SDFGI","USE_VOXEL_GI_INSTANCES","SAMPLE_VOXEL_GI_NEAREST"]]
for vrs in (False,True):
    for opt in variants:
        defines=["SDFGI_OCT_SIZE 6"]+opt+(["USE_VRS"] if vrs else [])
        spirv=h.compile_spirv(h.shader_source(h.SHADERS/"environment/gi.glsl",defines))
        print("GI", " ".join(defines),len(spirv))
        count+=1
print("PASS",count,"complete compute shader compilations (the SDFGI option is a runtime uniform)")
