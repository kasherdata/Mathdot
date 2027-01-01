"""Compile representative actual engine scene shader variants offline (not rendering)."""
import argparse
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from glsl_builders import RDHeaderStruct, include_file_in_rd_header
from gles3_builders import GLES3HeaderStruct, include_file_in_gles3_header

RD = "servers/rendering/renderer_rd/shaders"
GLES = "drivers/gles3/shaders/scene.glsl"
COMMON = """#define MAX_ROUGHNESS_LOD 7.0
#define MAX_DIRECTIONAL_LIGHT_DATA_STRUCTS 8
#define FRAGMENT_CODE_USED
#define NORMAL_USED
#define samplerExternalOES sampler2D
"""
RD_DEFINES = """#define RENDER_DRIVER_VULKAN
#define MAX_LIGHTMAP_TEXTURES 8
#define MAX_LIGHTMAPS 8
#define MATERIAL_UNIFORM_SET 3
#define SDFGI_OCT_SIZE 8
#define USE_RADIANCE_OCTMAP_ARRAY
"""
GLES_DEFINES = """#define GLOBAL_SHADER_UNIFORM_TEXTURE_WIDTH_SHIFT 10
#define MAX_LIGHT_DATA_STRUCTS 64
#define MAX_FORWARD_LIGHTS 8u
#define MAX_DECALS 32
#define MAX_VIEWS 1
#define ViewIndex uint(0)
#define DISABLE_REFLECTION_PROBE
#define USE_RADIANCE_MAP
#define BASE_PASS
#define APPLY_TONEMAPPING
"""
PRECISION = """precision highp float;
precision highp int;
precision highp sampler2D;
precision highp samplerCube;
precision highp sampler2DArray;
precision highp sampler3D;
"""

def material(stage, enabled, gles):
    suffix = "" if gles else "_highp"
    code = f"albedo{suffix} = vec3(0.52, 0.5, 0.48); metallic{suffix} = 1.0; roughness{suffix} = 0.5;"
    if enabled:
        code += " metal_f82_highp = vec3(0.6, 0.58, 0.62);"
    return code if stage == "FRAGMENT" else ""

def shader(lines, defines, enabled, gles):
    result = []
    for line in lines:
        if line == "#VERSION_DEFINES":
            result += [defines]
        elif line in ("#GLOBALS", "#MATERIAL_UNIFORMS"):
            continue
        elif line.startswith("#CODE :"):
            result.append(material(line.split(":")[1].strip(), enabled, gles))
        else:
            result.append(line)
    return ("#version 300 es\n" + defines + PRECISION if gles else "") + "\n".join(result) + "\n"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("validator", help="Path to glslangValidator")
    args = parser.parse_args()
    os.chdir(ROOT)
    count = 0
    with tempfile.TemporaryDirectory() as directory:
        for renderer, path in (("forward_plus", f"{RD}/forward_clustered/scene_forward_clustered.glsl"),
                               ("mobile", f"{RD}/forward_mobile/scene_forward_mobile.glsl"),
                               ("compatibility", GLES)):
            gles = renderer == "compatibility"
            data = GLES3HeaderStruct() if gles else RDHeaderStruct()
            (include_file_in_gles3_header if gles else include_file_in_rd_header)(path, data, 0)
            configurations = {"off": (False, ""), "on": (True, ""),
                              "clearcoat_fallback": (True, "#define LIGHT_CLEARCOAT_USED\n"),
                              "vertex_fallback": (True, "#define USE_VERTEX_LIGHTING\n"),
                              "toon_fallback": (True, "#define SPECULAR_TOON\n#define DIFFUSE_TOON\n"),
                              "disabled_fallback": (True, "#define SPECULAR_DISABLED\n"),
                              "unshaded_fallback": (True, "#define MODE_UNSHADED\n"),
                              "depth": (True, "#define MODE_RENDER_DEPTH\n")}
            if gles:
                configurations["environment_only"] = True, "#define DISABLE_LIGHT_AREA\n"
                configurations["lightmap"] = True, "#define USE_LIGHTMAP\n#define USE_SH_LIGHTMAP\n#define USE_LIGHTMAP_SPECULAR\n#define USE_ACCURATE_SH_LIGHTMAP\n"
                configurations["motion"] = True, "#define RENDER_MOTION_VECTORS\n"
                configurations["omni_additive"] = True, "#undef BASE_PASS\n#define USE_ADDITIVE_LIGHTING\n#define ADDITIVE_OMNI\n"
                configurations["spot_additive"] = True, "#undef BASE_PASS\n#define USE_ADDITIVE_LIGHTING\n#define ADDITIVE_SPOT\n"
            else:
                configurations["lightmap"] = True, "#define USE_LIGHTMAP\n"
                if renderer == "mobile":
                    configurations["fp16"] = True, "#define EXPLICIT_FP16\n"
                    configurations["fp16_lightmap"] = True, "#define EXPLICIT_FP16\n#define USE_LIGHTMAP\n"
                configurations["depth_material"] = True, "#define MODE_RENDER_DEPTH\n#define MODE_RENDER_MATERIAL\n"
                configurations["motion"] = True, "#define " + ("MOTION_VECTORS" if renderer == "forward_plus" else "MODE_RENDER_MOTION_VECTORS") + "\n"
                if renderer == "forward_plus":
                    configurations["separate_specular"] = True, "#define MODE_SEPARATE_SPECULAR\n"
            for name, (enabled, extra) in configurations.items():
                defines = COMMON + (GLES_DEFINES if gles else RD_DEFINES) + extra
                if enabled:
                    defines += "#define METAL_F82_USED\n"
                paths = []
                for stage, lines in (("vert", data.vertex_lines), ("frag", data.fragment_lines)):
                    output = pathlib.Path(directory) / f"{renderer}_{name}.{stage}"
                    output.write_text(shader(lines, defines, enabled, gles))
                    paths.append(str(output))
                command = [args.validator] + ([] if gles else ["-V", "--target-env", "vulkan1.2", "-o", f"{directory}/shader.spv"]) + ["-l"] + paths
                run = subprocess.run(command, cwd=directory, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                if run.returncode:
                    print(run.stdout)
                    raise SystemExit(f"FAIL {renderer}/{name}")
                print(f"PASS {renderer}/{name}")
                count += 1
    print(f"{count} linked shader variants passed")

if __name__ == "__main__":
    main()
