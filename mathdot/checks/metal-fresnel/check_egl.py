"""Run the bare Fresnel term in a real GLES fragment shader via EGL pbuffer.

Not a Godot renderer or an integrated GGX/area-light/environment test.
Requires Linux EGL/GLES libraries, a surfaceless EGL implementation and NumPy.
Mesa llvmpipe works without an X11/Wayland display.
"""
import ctypes as ct
import os
import numpy as np
import check as reference

# Keep the probe self-contained: no X11/Wayland sockets and no display server.
os.environ.setdefault("MESA_SHADER_CACHE_DISABLE", "true")
egl = ct.CDLL("libEGL.so.1")
gl = ct.CDLL("libGLESv2.so.2")
I = ct.c_int
U = ct.c_uint
V = ct.c_void_p
F = ct.c_float
S = ct.c_char_p
P = ct.POINTER


def api(lib, name, ret, args):
    f = getattr(lib, name)
    f.restype, f.argtypes = ret, args
    return f


def E(name, ret, *args):
    return api(egl, name, ret, list(args))


def G(name, ret, *args):
    return api(gl, name, ret, list(args))


def source_shader(kind, source):
    shader = G("glCreateShader", U, U)(kind)
    text = S(source.encode())
    G("glShaderSource", None, U, I, P(S), P(I))(shader, 1, ct.byref(text), None)
    G("glCompileShader", None, U)(shader)
    status = I()
    G("glGetShaderiv", None, U, U, P(I))(shader, 0x8B81, ct.byref(status))
    if not status.value:
        log = ct.create_string_buffer(16384)
        G("glGetShaderInfoLog", None, U, I, P(I), V)(shader, len(log), None, log)
        raise RuntimeError(log.value.decode())
    return shader


VERTEX = """#version 300 es
precision highp float;
void main() {
    vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
    gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}"""


def fragment(enabled):
    return """#version 300 es
precision highp float;
uniform vec3 f0[4];
uniform vec3 f82[4];
out vec4 frag;
void main() {
    int metal = int(gl_FragCoord.y);
    float c = clamp(cos((gl_FragCoord.x - 0.5) * (1.5707963267948966 / 1800.0)), 0.0, 1.0);
    float m = 1.0 - c;
    float m2 = m * m;
    float m5 = m2 * m2 * m;
    vec3 result = f0[metal] + (1.0 - f0[metal]) * m5;
""" + ("""    vec3 a = 17.651384602194792 * (f0[metal] + (1.0 - f0[metal]) * 0.46266436603796024 - f82[metal]);
    result = clamp(result - a * c * m5 * m, 0.0, 1.0);
""" if enabled else "") + """    frag = vec4(result, 1.0);
}"""


def render(f0, f82, enabled):
    vert = source_shader(0x8B31, VERTEX)
    frag = source_shader(0x8B30, fragment(enabled))
    program = G("glCreateProgram", U)()
    attach = G("glAttachShader", None, U, U)
    attach(program, vert)
    attach(program, frag)
    G("glLinkProgram", None, U)(program)
    status = I()
    G("glGetProgramiv", None, U, U, P(I))(program, 0x8B82, ct.byref(status))
    if not status.value:
        log = ct.create_string_buffer(16384)
        G("glGetProgramInfoLog", None, U, I, P(I), V)(program, len(log), None, log)
        raise RuntimeError(log.value.decode())
    G("glUseProgram", None, U)(program)
    for name, values in [(b"f0[0]", f0), (b"f82[0]", f82)]:
        location = G("glGetUniformLocation", I, U, S)(program, name)
        if location >= 0:
            G("glUniform3fv", None, I, I, P(F))(location, 4, values.ctypes.data_as(P(F)))
    G("glDrawArrays", None, U, I, I)(0x0004, 0, 3)
    result = np.empty((4, 1801, 4), dtype=np.float32)
    G("glReadPixels", None, I, I, I, I, U, U, V)(0, 0, 1801, 4, 0x1908, 0x1406, result.ctypes.data)
    assert G("glGetError", U)() == 0
    G("glDeleteProgram", None, U)(program)
    G("glDeleteShader", None, U)(vert)
    G("glDeleteShader", None, U)(frag)
    return result[:, :, :3].astype(float)


def main():
    display = E("eglGetPlatformDisplay", V, U, V, V)(0x31DD, None, None)
    major, minor = I(), I()
    assert display and E("eglInitialize", U, V, P(I), P(I))(display, ct.byref(major), ct.byref(minor)), "Surfaceless EGL unavailable"
    assert E("eglBindAPI", U, U)(0x30A0)
    attrs = (I * 11)(0x3033, 1, 0x3040, 0x40, 0x3024, 8, 0x3023, 8, 0x3022, 8, 0x3038)
    conf, found = V(), I()
    assert E("eglChooseConfig", U, V, P(I), P(V), I, P(I))(display, attrs, ct.byref(conf), 1, ct.byref(found)) and found.value
    surface = E("eglCreatePbufferSurface", V, V, V, P(I))(display, conf, (I * 5)(0x3057, 8, 0x3056, 8, 0x3038))
    context = E("eglCreateContext", V, V, V, V, P(I))(display, conf, None, (I * 3)(0x3098, 3, 0x3038))
    assert surface and context and E("eglMakeCurrent", U, V, V, V, V)(display, surface, surface, context)
    try:
        string = G("glGetString", S, U)
        print("Renderer:", string(0x1F01).decode(), "/", string(0x1F02).decode())
        tex, fbo = U(), U()
        G("glGenTextures", None, I, P(U))(1, ct.byref(tex))
        G("glBindTexture", None, U, U)(0x0DE1, tex)
        G("glTexImage2D", None, U, I, I, I, I, I, U, U, V)(0x0DE1, 0, 0x8814, 1801, 4, 0, 0x1908, 0x1406, None)
        for param in (0x2801, 0x2800):
            G("glTexParameteri", None, U, U, I)(0x0DE1, param, 0x2600)
        G("glGenFramebuffers", None, I, P(U))(1, ct.byref(fbo))
        G("glBindFramebuffer", None, U, U)(0x8D40, fbo)
        G("glFramebufferTexture2D", None, U, U, U, U, I)(0x8D40, 0x8CE0, 0x0DE1, tex, 0)
        assert G("glCheckFramebufferStatus", U, U)(0x8D40) == 0x8CD5, "Float framebuffer not supported"
        G("glViewport", None, I, I, I, I)(0, 0, 1801, 4)
        names = ["Fe", "Cr", "Ti", "Ni"]
        indexes = [reference.optical_constants(name) for name in names]
        f0 = np.array([reference.rgb(n, 1.0) for n in indexes], dtype=np.float32)
        f82 = np.array([reference.rgb(n, 1 / 7) for n in indexes], dtype=np.float32)
        old = render(f0, f82, False)
        corrected = render(f0, f82, True)
        c = np.cos(np.radians(np.arange(0, 90.001, 0.05)))[:, None]
        for i, name in enumerate(names):
            exact = reference.rgb(indexes[i], c)
            cpu_old = reference.schlick(f0[i].astype(float), c)
            cpu_corrected = reference.corrected(f0[i].astype(float), f82[i].astype(float), c)
            abs_error = max(np.max(np.abs(old[i] - cpu_old)), np.max(np.abs(corrected[i] - cpu_corrected)))
            original_error = np.linalg.norm(reference.lab(old[i]) - reference.lab(exact), axis=-1).max()
            corrected_error = np.linalg.norm(reference.lab(corrected[i]) - reference.lab(exact), axis=-1).max()
            assert abs_error < 1e-5 and corrected_error < original_error
            if name == "Fe":
                assert corrected_error < 1.0
            print(f"{name}: max GPU-CPU float RGB error {abs_error:.8g}; Delta E76 old {original_error:.4f}, corrected {corrected_error:.4f}")
        G("glDeleteFramebuffers", None, I, P(U))(1, ct.byref(fbo))
        G("glDeleteTextures", None, I, P(U))(1, ct.byref(tex))
    finally:
        E("eglMakeCurrent", U, V, V, V, V)(display, None, None, None)
        E("eglDestroyContext", U, V, V)(display, context)
        E("eglDestroySurface", U, V, V)(display, surface)
        E("eglTerminate", U, V)(display)


if __name__ == "__main__":
    main()
