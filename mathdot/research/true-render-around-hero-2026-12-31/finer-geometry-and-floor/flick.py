import sys,math
from lib import *
from scipy.ndimage import map_coordinates
P=json.load(open('params.json')) if 'json' in globals() else __import__('json').load(open('params.json'))
W,H=960,648; k=540/math.tan(math.radians(20)); D,pit=P['cams']['play']; p=math.radians(pit)
f=np.array([math.cos(p),0,-math.sin(p)]); u=np.array([math.sin(p),0,math.cos(p)]); Cz=P['tz']+D*math.sin(p)
yy,xx=np.mgrid[0:H,0:W].astype(float); s=(H/2-yy-.5)/k; dz=f[2]+s*u[2]; depth=Cz/-dz; sh=k*.058/depth  # floor shift per frame in pixels
F={}
def L(n,i):
    key=(n,i)
    if key not in F: F[key]=tone(exr(f'film/{n}_{i:03d}.exr')*10,1.4).astype(float).mean(-1)
    return F[key]
for n in sys.argv[1:]:
    A=[];big=[]
    for i in range(10,70,3):
        a,b,c=L(n,i-1),L(n,i),L(n,i+1); wa=map_coordinates(a,[yy,xx+sh],order=1,mode='nearest'); wc=map_coordinates(c,[yy,xx-sh],order=1,mode='nearest')
        bad=np.abs(map_coordinates(a,[yy,xx-sh],order=1)-b).mean()
        d=np.abs(b-(wa+wc)/2); r=(slice(100,600),slice(150,810)); A.append(d[r].mean()); big.append((np.minimum(np.abs(b-wa),np.abs(b-wc))[r]*(np.sign(b-wa)==np.sign(b-wc))[r]>25).mean()*100)
    print(n,'mean change %.2f  one-frame flashes %% of pixels %.3f'%(np.mean(A),np.mean(big)),'wrong-way check %.2f vs %.2f'%(bad,np.abs(wa-b).mean()))
