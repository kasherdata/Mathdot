"""Copy the three failed graphics card fixtures and repair only their faults.

Usage: python make_fixed.py NEW_FOLDER
Expected values, thresholds and row counts stay as they were.
Each fixture gets an untouched "-original" copy as the control.
"""
import shutil
import sys
from pathlib import Path

RESEARCH = Path(__file__).resolve().parents[2] / "research"
OUT = Path(sys.argv[1])


def edit(path, changes):
    text = path.read_text(encoding="utf-8")
    for old, new in changes:
        if text.count(old) != 1:
            raise SystemExit(f"{path}: expected exactly one: {old[:60]}")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")


def copies(name):
    source = RESEARCH / name / "gpu-fixture"
    shutil.copytree(source, OUT / f"{name}-original")
    shutil.copytree(source, OUT / f"{name}-fixed")
    return OUT / f"{name}-fixed"


OUT.mkdir(parents=True)

# The upload cut heights off to half precision, the reference rounded them.
# A last boundary one step below 1 was also refused as an uncertain corner.
pom = copies("bilinear-pom-first-root")
edit(pom / "run.gd", [
    ("raw.encode_half(2*i,half_value(x,y,l))", "raw.encode_half(2*i,nearest_half(half_value(x,y,l)))"),
    ("func half_value(", """func nearest_half(v: float) -> float:
	if v<=0.0:return 0.0
	var step:=pow(2.0,floorf(log(v)/log(2.0)+1e-12)-10.0)
	return roundf(v/step)*step
func half_value("""),
])
edit(pom / "fixture.glsl", [("1.1920929e-7&&te<1.0)", "1.1920929e-7&&te<1.0-16.0*1.1920929e-7)")])

# atan() is too coarse for angles that are divided by 1 - g afterwards, and
# fma() may round twice, which loses the small cross product.
# w * sqrt(w) may be compiled as the root of w * w * w, which is zero for w < 2e-13.
hg = copies("stable-hg-sky-phase")
edit(hg / "fixture.glsl", [
    (""" precise float cd=c*d;
 precise float z=fma(a,b,-cd)+fma(-c,d,cd);
 return z;""", """ vec2 q=two_product(a,b),r=two_product(c,d);
 precise float high=q.x-r.x;precise float low=q.y-r.y;precise float z=high+low;
 return z;"""),
    ("float pdiff(", """vec2 two_product(float a,float b) {
 precise float p=a*b;
 precise float ca=4097.0*a;precise float ah=ca-(ca-a);precise float al=a-ah;
 precise float cb=4097.0*b;precise float bh=cb-(cb-b);precise float bl=b-bh;
 precise float e=((ah*bh-p)+ah*bl+al*bh)+al*bl;
 return vec2(p,e);
}
float small_atan(float y,float x) {
 if(x>0.0&&y<.25*x){
  float t=y/x,t2=t*t;
  return t+t*t2*(-1.0/3.0+t2*(1.0/5.0+t2*(-1.0/7.0+t2*(1.0/9.0+t2*(-1.0/11.0+t2/13.0)))));
 }
 return atan(y,x);
}
float pdiff("""),
    ("float d=1.0-a;return K*d*(1.0+a)/pow(d*d+a*term,1.5);", "float d=1.0-a,w=d*d+a*term;precise float r=inversesqrt(w);precise float p1=K*d*(1.0+a)*r;precise float p2=p1*r;precise float p3=p2*r;return p3;"),
    ("clamp(atan(length(cross_result)", "clamp(small_atan(length(cross_result)"),
])

# Multiplying w2 by itself first overflows half precision. Keep the order.
ggx = copies("anisotropic-ggx-half-product")
edit(ggx / "fixture.glsl", [(
    " return alpha2*w2*w2*half(1.0/PI);",
    " precise half first=alpha2*w2;precise half second=first*w2;precise half d=second*half(1.0/PI);return d;",
)])
print("Wrote", OUT)
