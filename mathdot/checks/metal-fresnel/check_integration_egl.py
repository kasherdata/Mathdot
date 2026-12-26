"""Read back the actual engine shared GLSL and generated LTC2 atlas in EGL.

This is not the full Godot renderer; it tests the actual helper source and
texture sampling using an independent software GL implementation.
"""
from contextlib import contextmanager
from pathlib import Path
import ctypes as ct
import sys
import zlib
import numpy as np
from check_egl import E, G, I, U, V, F, S, P, VERTEX, source_shader

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "servers/rendering/storage"))
from make_ltc_lut import make_metal_f82_atlas

W, H = 1024, 10


@contextmanager
def egl_context():
    display = E("eglGetPlatformDisplay", V, U, V, V)(0x31DD, None, None)
    major, minor = I(), I()
    assert display and E("eglInitialize", U, V, P(I), P(I))(display, ct.byref(major), ct.byref(minor))
    assert E("eglBindAPI", U, U)(0x30A0)
    attrs = (I * 11)(0x3033, 1, 0x3040, 0x40, 0x3024, 8, 0x3023, 8, 0x3022, 8, 0x3038)
    conf, found = V(), I()
    assert E("eglChooseConfig", U, V, P(I), P(V), I, P(I))(display, attrs, ct.byref(conf), 1, ct.byref(found)) and found.value
    surface = E("eglCreatePbufferSurface", V, V, V, P(I))(display, conf, (I * 5)(0x3057, 8, 0x3056, 8, 0x3038))
    context = E("eglCreateContext", V, V, V, V, P(I))(display, conf, None, (I * 3)(0x3098, 3, 0x3038))
    assert surface and context and E("eglMakeCurrent", U, V, V, V, V)(display, surface, surface, context)
    try:
        yield
    finally:
        E("eglMakeCurrent", U, V, V, V, V)(display, None, None, None)
        E("eglDestroyContext", U, V, V)(display, context)
        E("eglDestroySurface", U, V, V)(display, surface)
        E("eglTerminate", U, V)(display)


def texture(w, h, pixels=None):
    tex = U()
    G("glGenTextures", None, I, P(U))(1, ct.byref(tex))
    G("glBindTexture", None, U, U)(0x0DE1, tex)
    G("glTexImage2D", None, U, I, I, I, I, I, U, U, V)(0x0DE1, 0, 0x8814, w, h, 0, 0x1908, 0x1406, None if pixels is None else pixels.ctypes.data)
    for param, value in ((0x2801, 0x2601), (0x2800, 0x2601), (0x2802, 0x812F), (0x2803, 0x812F)):
        G("glTexParameteri", None, U, U, I)(0x0DE1, param, value)
    return tex


def run(old, atlas):
    shader = """#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
#define METAL_F82_USED
#define SPECULAR_SCHLICK_GGX
""" + (ROOT / "servers/rendering/storage/metal_f82_inc.glsl").read_text() + """
uniform sampler2D old_tex;
uniform sampler2D atlas_tex;
out vec4 frag;
void main() {
    int i = int(gl_FragCoord.x);
    int row = int(gl_FragCoord.y);
    float c = float(i) / 1023.0;
    float m = 1.0 - c;
    float m5 = m*m*m*m*m;
    vec2 uv = vec2(c * 1.2 - 0.1, float((i * 97) % 1024) / 1023.0 * 1.2 - 0.1);
    vec3 base = vec3(0.529, 0.513, 0.494);
    vec3 edge = vec3(0.572, 0.567, 0.584);
    float f90 = 1.0;
    vec3 legacy = base + (f90-base)*m5;
    vec4 parameters = mathdot_f82_parameters(base, edge, 1.0);
    vec3 value;
    if (row == 0) value = texture(old_tex, uv).rgb;
    else if (row == 1) value = texture(atlas_tex, mathdot_ltc2_uv(uv)).rgb;
    else if (row == 2) value = mathdot_f82_direct(legacy, f90, c, m5, parameters);
    else if (row == 3) value = mathdot_f82_direct(legacy, f90, c, m5, mathdot_f82_parameters(base, edge, 0.0));
    else if (row == 4) value = mathdot_f82_direct(legacy, f90, c, m5, mathdot_f82_parameters(base, vec3(-1.0), 1.0));
    else if (row == 5) {
        vec3 abc = texture(atlas_tex, mathdot_f82_env_uv(c, float((i * 97) % 1024) / 1023.0)).rgb;
        value = mathdot_f82_environment(legacy, base, f90, abc, parameters);
    } else if (row == 6) {
        vec4 coeff = texture(atlas_tex, mathdot_ltc2_uv(uv));
        value = mathdot_f82_area(base * coeff.y + (f90-base) * coeff.z, f90, coeff.yzw, parameters);
    } else if (row == 7) {
        vec3 extreme_f0 = vec3(0.0, 0.001, 0.999);
        vec3 extreme_edge = vec3(1.0, 0.0, 0.0);
        value = mathdot_f82_direct(extreme_f0 + (f90-extreme_f0)*m5, f90, c, m5, mathdot_f82_parameters(extreme_f0, extreme_edge, 1.0));
    } else if (row == 8) {
        vec3 mixed_f0 = mix(vec3(0.04), base, 0.25);
        vec3 mixed_legacy = mixed_f0 + (0.3-mixed_f0)*m5;
        value = mathdot_f82_direct(mixed_legacy, 0.3, c, m5, mathdot_f82_parameters(base, edge, 0.25));
    } else {
        vec3 abc = texture(atlas_tex, mathdot_f82_env_uv(c, float((i * 97) % 1024) / 1023.0)).rgb;
        vec3 mixed_f0 = mix(vec3(0.04), base, 0.25);
        value = mathdot_f82_environment(legacy, mixed_f0, 0.3, abc, mathdot_f82_parameters(base, edge, 0.25));
    }
    frag = vec4(value, 1.0);
}"""
    out = texture(W, H)
    fbo = U()
    G("glGenFramebuffers", None, I, P(U))(1, ct.byref(fbo))
    G("glBindFramebuffer", None, U, U)(0x8D40, fbo)
    G("glFramebufferTexture2D", None, U, U, U, U, I)(0x8D40, 0x8CE0, 0x0DE1, out, 0)
    assert G("glCheckFramebufferStatus", U, U)(0x8D40) == 0x8CD5
    G("glViewport", None, I, I, I, I)(0, 0, W, H)
    program = G("glCreateProgram", U)()
    for kind, source in ((0x8B31, VERTEX), (0x8B30, shader)):
        G("glAttachShader", None, U, U)(program, source_shader(kind, source))
    G("glLinkProgram", None, U)(program)
    status = I()
    G("glGetProgramiv", None, U, U, P(I))(program, 0x8B82, ct.byref(status))
    if not status.value:
        log = ct.create_string_buffer(16384)
        G("glGetProgramInfoLog", None, U, I, P(I), V)(program, len(log), None, log)
        raise RuntimeError(log.value.decode())
    G("glUseProgram", None, U)(program)
    for unit, name, pixels in ((0, b"old_tex", old), (1, b"atlas_tex", atlas)):
        G("glActiveTexture", None, U)(0x84C0 + unit)
        tex = texture(pixels.shape[1], pixels.shape[0], pixels)
        location = G("glGetUniformLocation", I, U, S)(program, name)
        G("glUniform1i", None, I, I)(location, unit)
    G("glDrawArrays", None, U, I, I)(0x0004, 0, 3)
    result = np.empty((H, W, 4), dtype=np.float32)
    G("glReadPixels", None, I, I, I, I, U, U, V)(0, 0, W, H, 0x1908, 0x1406, result.ctypes.data)
    assert G("glGetError", U)() == 0
    return result[:, :, :3]


def sample(tex, u, v):
    h, w = tex.shape[:2]
    x, y = np.clip(u*w-.5, 0, w-1), np.clip(v*h-.5, 0, h-1)
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = (x-ix)[:, None], (y-iy)[:, None]
    jx, jy = np.minimum(ix+1,w-1), np.minimum(iy+1,h-1)
    return (1-fy)*((1-fx)*tex[iy,ix]+fx*tex[iy,jx])+fy*((1-fx)*tex[jy,ix]+fx*tex[jy,jx])


def main():
    directory = ROOT / "servers/rendering/storage/ltc"
    old_bytes = (directory / "ltc_lut2.dds").read_bytes()[148:]
    moments = zlib.decompress((directory / "metal_f82_moments.bin.zlib").read_bytes())
    atlas_bytes = make_metal_f82_atlas(old_bytes, moments)
    old = np.frombuffer(old_bytes, dtype="<f4").reshape(64, 64, 4)
    atlas = np.frombuffer(atlas_bytes, dtype="<f4").reshape(256, 128, 4)
    assert old[:, :, :3].tobytes() == atlas[:64, :64, :3].tobytes()
    print("Original LTC2 RGB bytes preserved exactly:", 64*64*12)
    with egl_context():
        print("Renderer:", G("glGetString", S, U)(0x1F01).decode())
        result = run(old, atlas)
    c = np.linspace(0, 1, W)[:, None]
    m = 1-c
    base = np.array([.529,.513,.494])
    edge = np.array([.572,.567,.584])
    a = 17.651384602194792*(base+(1-base)*0.46266436603796024-edge)
    legacy = base+(1-base)*m**5
    u = c[:,0]*1.2-.1
    v0 = ((np.arange(W)*97)%1024)/1023
    v = v0*1.2-.1
    abc = sample(atlas[128:], (127*np.sqrt(np.clip((c[:,0]-.0001)/.9999,0,1))+.5)/128, (127*np.sqrt(v0)+.5)/128)
    area = sample(atlas[:64,:64],u,v)
    expected = [result[0], legacy-a*c*m**6, legacy, legacy,
                base*abc[:,1:2]+(1-base)*abc[:,0:1]-a*abc[:,2:3],
                base*area[:,1:2]+(1-base)*area[:,2:3]-a*area[:,3:4]]
    for row, value in enumerate(expected,1):
        error = np.max(np.abs(result[row]-value))
        assert error < 2e-5, (row,error)
        print(f"Readback row {row}: max absolute error {error:.9g}")
    assert np.array_equal(result[3], result[4])
    assert np.all((result[7]>=0)&(result[7]<=1))
    mixed_f0 = 0.75*0.04 + 0.25*base
    partial_direct = mixed_f0 + (0.3-mixed_f0)*m**5 + 0.7*0.25*m**5 - 0.25*a*c*m**6
    partial_env = 0.75*legacy + 0.25*(mixed_f0*abc[:,1:2]+(0.3-mixed_f0)*abc[:,0:1]) + 0.7*0.25*abc[:,0:1] - 0.25*a*abc[:,2:3]
    for row, value in ((8, partial_direct), (9, partial_env)):
        error = np.max(np.abs(result[row]-value))
        assert error < 2e-5, (row,error)
        print(f"Readback row {row} partial metalness: max absolute error {error:.9g}")
    print("Zero-metal and sentinel outputs identical; extreme reflectances bounded; 10240 RGBA32F pixels checked.")


if __name__ == "__main__":
    main()
