# Original small extension: fixed author weights/fraction baked into one uniform chord atlas.
import sys,json,numpy as np
from pathlib import Path
def build(name,source=None):
    if source is not None:sys.path.insert(0,str(source))
    import ring as R
    E=R.preset(name);s,w=R.slope_nodes(E.rho,96)
    maxth=np.rad2deg(np.arctan2(1,R.maxslope(E.rho)))-1e-5
    cm=2*np.sin(np.deg2rad(maxth)/2)
    out={}
    for n in [256,512]:
        q=np.linspace(0,cm,n)
        H=1-.5*q*q
        A=np.array([[b*((1-E.fraction)*R.Dggx(h,a)+E.fraction*np.sum(w*np.sqrt(1+s*s)*R.ring_D(h,s,a))) for a,b in zip(E.alpha,E.weights)] for h in H])
        P=A.astype('<f2').view('<u2')
        out[str(n)]={'words':P.astype(int).tolist(),'F64':A.tolist()}
    return {'name':name,'chordMax':float(cm),'atlas':out}
if __name__=='__main__':
    print(json.dumps([build(n,Path(sys.argv[1])) for n in ['medium','oily','deep']],separators=(',',':'),allow_nan=False))
