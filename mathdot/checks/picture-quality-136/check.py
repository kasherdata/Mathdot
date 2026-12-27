"""CPU reconstruction model based on the supplied reviewed round18 TAA check.
This is not the renderer or a GPU performance test.
"""
import ast
import argparse
from pathlib import Path
import numpy as np

source = Path(__file__).resolve().parents[2] / "research/picture-quality/checks/round18/taa.py"
tree = ast.parse(source.read_text())
# Only the reviewed model definitions, not the omitted external texture loader.
names = {"halton", "bi", "bc", "hist", "truth"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
scope = {"np": np, "S": 128, "sc": 2.0}
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), scope)
halton, bi, bc, hist, truth = (scope[n] for n in ("halton", "bi", "bc", "hist", "truth"))
J = np.array([[halton(k, 2), halton(k, 3)] for k in range(1, 17)]) - .5
X, Y = np.meshgrid(np.arange(128) + .5, np.arange(128) + .5)

def proposed(f):
    C = .6
    return np.array([-C*f*(1-f)**2, 1+f*f*((C-3)+(2-C)*f),
                     f*(C+f*((3-2*C)+(C-2)*f)), -C*f*f*(1-f)])

def encoded(x):
    x = np.clip(x,0,1)
    return np.where(x <= .0031308, 12.92*x, 1.055*x**(1/2.4)-.055)

def score(err):
    return -10*np.log10(np.mean(err**2))

def model(T, v, on):
    v = np.array(v, float)
    moving = on and np.any(v != 0.)
    weight = proposed if moving else bc(0, .5)
    f = v - np.floor(v)
    blend = 1/16 + (1/6-1/16)*max(4*f*(1-f)) if moving else 1/16
    ln = np.hypot(*v)/1080
    t = np.clip(1-ln/.02,0,1)
    bx = 1.25*t*t*(3-2*t)
    h = None
    errs = []
    for k in range(48):
        j = J[k%16]
        o = v*k
        c = bi(T,(X+j[0]+o[0])*2,(Y+j[1]+o[1])*2)
        if h is None:
            h = c
            continue
        p = hist(h,v,weight)
        nb = [np.roll(c,(a,b),(0,1)) for a in (-1,0,1) for b in (-1,0,1)]
        m = sum(nb)/9
        s = np.sqrt(abs(sum(n*n for n in nb)/9-m*m))*bx
        p = np.maximum(np.clip(p,m-s,m+s),1e-9)
        pr, cr = p/(1+p), c/(1+c)
        l0,l1 = np.maximum(cr,1e-4),np.maximum(pr,1e-4)
        df = (1-abs(l0-l1)/np.maximum(l0,np.maximum(l1,1.001)))**2
        r = pr+(cr-pr)*np.clip(blend*df,0,1)
        h = r/(1-r)
        if k >= 40:
            errs.append(encoded(h)-encoded(truth(T,o)))
    return h, np.stack(errs)

f = np.linspace(0,1,10001)
w = proposed(f)
assert np.max(abs(w.sum(0)-1)) < 1e-14
assert np.max(abs(w-w[::-1,::-1])) < 1e-14
assert np.array_equal(proposed(0), np.array([0,1,0,0]))
assert np.array_equal(proposed(1), np.array([0,0,1,0]))
y,x = np.mgrid[:512,:512]
images = {
    'wires': np.where((abs((x*.97+y*.24)%37-18)<.8)|(abs((x*-.3+y*.95)%53-20)<1.2),.9,.05),
    'checker': np.where(((x*.9+y*.43)%80<40)^((y*.9-x*.43)%80<40),.8,.08),
    'sine': .5+.22*np.sin(.21*x+.13*y)+.18*np.cos(.31*y-.08*x),
}
velocities = [(0,0),(.5,.5),(.3,.1),(1.37,.62),(3.21,-.4),(8.43,2.77)]
gains = []
for name,T in images.items():
    for v in velocities:
        old, a = model(T,v,False)
        new, b = model(T,v,True)
        if v == (0,0):
            assert np.array_equal(old,new) and np.array_equal(a,b)
            print(name, "still pixel-exact MODEL")
        else:
            gain = score(b)-score(a)
            steadiness=score(np.diff(b,axis=0))-score(np.diff(a,axis=0))
            gains.append(gain)
            print(name,v,"dB gain %.3f steadiness %.3f"%(gain,steadiness))
assert min(gains) > 0
met = sum(g >= 1.5 for g in gains)
print("Model gains:", met, "of", len(gains), "meet 1.5 dB; min", min(gains))
parser = argparse.ArgumentParser()
parser.add_argument("--strict", action="store_true", help="Require every synthetic moving case to meet 1.5 dB.")
if parser.parse_args().strict:
    assert met == len(gains), "Not every synthetic model reaches the target; graphical acceptance remains pending."
