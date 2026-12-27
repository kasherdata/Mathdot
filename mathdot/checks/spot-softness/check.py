#!/usr/bin/env python3
"""Check the actual spot PCSS source's projection algebra and compile both snippets.

Run from any directory with Python 3 and (for --compile) libshaderc.so.1.
This is a math/isolated shader check, not a full renderer image test.
"""
import argparse
import ctypes as C
import math
from pathlib import Path
import random
import re

ROOT = Path(__file__).resolve().parents[3]
SHADER = ROOT / "servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl"


def math_check():
    rng = random.Random(141)
    worst = 0.0
    for _ in range(10000):
        receiver = rng.uniform(0.026, 11.99)
        blocker = rng.uniform(0.025, receiver)
        light_size = rng.uniform(0.001, 0.5)
        half_angle = rng.uniform(0.1, 1.3)
        atlas_width = rng.uniform(0.01, 1)
        scale = rng.uniform(0.1, 3)
        expected = light_size * 0.5 / (receiver * math.tan(half_angle)) * atlas_width * scale * (receiver - blocker) / blocker
        vals = []
        for radius in (12, 30):
            near = min(0.025, radius)
            depth = near * (radius - blocker) / (blocker * (radius - near))
            k = max(40.0 * radius, 1.0)
            z = receiver / radius
            uv_size = light_size * 0.5 / radius / math.tan(half_angle) * atlas_width / max(z, 1.0 / k) * scale
            penumbra = max(depth * z * (k - 1) - (1-z), 0)
            candidate = uv_size * penumbra
            worst = max(worst, abs(candidate - expected))
            assert math.isclose(candidate, expected, abs_tol=1e-11, rel_tol=1e-11)
            vals.append(candidate)
        assert math.isclose(*vals, abs_tol=1e-11, rel_tol=1e-11)
    # Range sensitivity of today's formula: fixed receiver/blocker, fixed lamp radius.
    old = []
    for radius in (12, 30):
        z = 5 / radius
        d = .025 * (radius - 2) / (2 * (radius - .025))
        old.append((.25 * .5 / radius / math.tan(.5)) * z * ((-z + d)/(1-d)))
    assert not math.isclose(*old)
    # Equal blocker and receiver makes zero penumbra, near to far.
    for radius in (0.0251, 0.1, 1., 12., 30., 10000.):
        k = radius/.025
        for z in (1/k, (1+1/k)/2, 1.0):
            dist = radius*z
            d = .025*(radius-dist)/(dist*(radius-.025))
            assert abs(d*z*(k-1)-(1-z)) < 1e-10
    print(f"Projection: 20,000 range evaluations (12, 30), max absolute error {worst:.3g}; touching blocker cases passed.")
    print(f"Legacy range-dependent example: {old}")


def actual_snippets():
    source = SHADER.read_text()
    spot = source[source.index("void light_process_spot"):source.index("void light_process_area")]
    snippets = re.findall(r"(?ms)^#ifdef MATHDOT_CORRECT_SPOT_SOFTNESS\n.*?^#endif", spot)
    assert len(snippets) == 2, "Expected the two actual opt-in patch locations."
    assert "if (sc_use_light_soft_shadows() && spot_lights.data[idx].soft_shadow_size > 0.0)" in spot
    assert "float uv_size = spot_lights.data[idx].soft_shadow_size * z_norm * spot_lights.data[idx].soft_shadow_scale;" in snippets[0]
    assert "float penumbra = (-z_norm + blocker_average) / (1.0 - blocker_average);" in snippets[1]
    return snippets


def shader_check():
    c = C.CDLL("libshaderc.so.1")
    c.shaderc_compiler_initialize.restype = C.c_void_p
    c.shaderc_compiler_release.argtypes = [C.c_void_p]
    c.shaderc_compile_into_spv.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t, C.c_int, C.c_char_p, C.c_char_p, C.c_void_p]
    c.shaderc_compile_into_spv.restype = C.c_void_p
    c.shaderc_result_get_compilation_status.argtypes = [C.c_void_p]
    c.shaderc_result_get_error_message.argtypes = [C.c_void_p]
    c.shaderc_result_get_error_message.restype = C.c_char_p
    c.shaderc_result_get_length.argtypes = [C.c_void_p]
    c.shaderc_result_get_length.restype = C.c_size_t
    c.shaderc_result_release.argtypes = [C.c_void_p]
    compiler = c.shaderc_compiler_initialize()
    assert compiler
    snippets = actual_snippets()
    for on in (False, True):
        text = "#version 450\n" + ("#define MATHDOT_CORRECT_SPOT_SOFTNESS\n" if on else "") + """
layout(location=0) out vec4 output_color;
struct SpotData { float inv_radius; float soft_shadow_size; float soft_shadow_scale; };
layout(set=0,binding=0,std140) uniform Lights { SpotData data[1]; } spot_lights;
layout(set=0,binding=1,std140) uniform Inputs { float z_norm; float blocker_average; };
void main() {
uint idx = 0;
""" + snippets[0] + "\n" + snippets[1] + """
output_color = vec4(uv_size, penumbra, uv_size*penumbra, 1.0);
}
"""
        src = text.encode()
        result = c.shaderc_compile_into_spv(compiler, src, len(src), 1, b"spot_math.frag", b"main", None)
        assert result
        error = c.shaderc_result_get_error_message(result).decode()
        assert c.shaderc_result_get_compilation_status(result) == 0, error
        print(f"Actual extracted GLSL {'enabled' if on else 'disabled'}: SPIR-V {c.shaderc_result_get_length(result)} bytes")
        c.shaderc_result_release(result)
    c.shaderc_compiler_release(compiler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compile", action="store_true")
    args = parser.parse_args()
    actual_snippets()
    math_check()
    if args.compile:
        shader_check()
