import sys,json,math
from lib import *
P=json.load(open('params.json'))
def proj(cam,pts):
    D,pit=P['cams'][cam]; p=math.radians(pit); T=np.array([P['tx'],P['ty'],P['tz']]); d=np.array([-math.cos(p),0,math.sin(p)]); C=T+d*D; f=-d; r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,f)
    v=np.asarray(pts,float)-C; z=v@f; k=540/math.tan(math.radians(20)); return np.stack([960+k*(v@r)/z,540-k*(v@u)/z],-1)
def mask(cam,R=2.4,soft=.8,hard=False,center=(.5,.3)):
    # ground distance for every pixel, taken at three heights so standing people stay inside
    H=np.zeros((1080,1920),'f'); D,pit=P['cams'][cam]; p=math.radians(pit); T=np.array([P['tx'],P['ty'],P['tz']]); d=np.array([-math.cos(p),0,math.sin(p)]); C=T+d*D; f=-d; r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,f); k=540/math.tan(math.radians(20))
    x,y=np.meshgrid(np.arange(1920)+.5,np.arange(1080)+.5); w=f+((x-960)/k)[...,None]*r+((540-y)/k)[...,None]*u
    for h in np.linspace(0,1.9,8):
        t=(h-C[2])/w[...,2]; q=C+w*t[...,None]; g=np.hypot(q[...,0]-center[0],q[...,1]-center[1]); g[t<0]=1e9
        s=np.clip((R-g)/soft+.0,0,1); H=np.maximum(H,s*s*(3-2*s))
    return H
def rgb8diff(a,b): return np.abs(a.astype(int)-b.astype(int)).max(-1)
