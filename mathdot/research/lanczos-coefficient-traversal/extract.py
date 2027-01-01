from pathlib import Path
import sys
root=Path(sys.argv[1])
s=(root/"core/io/image.cpp").read_text()
a=s.index("#define LANCZOS_TYPE 3")
b=s.index("\nstatic void _overlay",a)
code=s[a:b]
code=code.replace("memnew_arr(float, buffer_size)","new float[buffer_size]").replace("memnew_arr(float, half_kernel * 2)","new float[half_kernel * 2]").replace("memdelete_arr(kernel)","delete[] kernel").replace("memdelete_arr(buffer)","delete[] buffer")
base=code.replace("static void _scale_lanczos(","__attribute__((noinline)) static void source(")
hoist=base[base.index("template <int CC"):].replace("static void source(","static void hoist(")
# move sum outside each independent repeated color loop, preserve tap order
for ax in ["x","y"]:
 anchor=f"\n\t\t\tfor (int32_t {'buffer_y' if ax=='x' else 'dst_x'} = 0;"
 pos=hoist.index(anchor)
 hoist=hoist[:pos]+f"\n\t\t\tfloat weight = 0;\n\t\t\tfor(int32_t t=start_{ax};t<=end_{ax};t++) weight+=kernel[t-start_{ax}];\n"+hoist[pos:]
hoist=hoist.replace("\n\t\t\t\tfloat weight = 0;","").replace("\n\t\t\t\t\tweight += lanczos_val;","")
Path("bodies.inc").write_text(base+hoist)
m=(root/"core/math/math_funcs.h").read_text()
a=m.index("constexpr uint32_t halfbits_to_floatbits")
b=m.index("_ALWAYS_INLINE_ float snap_scalar",a)
Path("half.inc").write_text(m[a:b].replace("_ALWAYS_INLINE_","inline"))
