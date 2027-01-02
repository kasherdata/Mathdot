#!/usr/bin/env python3
"""Finite authored disk lamp visibility; CPU geometry only, not ghost rendering.
Source radiance uniform, disk constant axial depth, opaque straight vertical
occluder intervals closer than lamp. No arbitrary depth reconstruction claim.
"""
import math, numpy as np, json
RADII=(.5,1.,2.,4.,8.,16.)
PHASES=[((i+.5)/8,((i*5)%8+.5)/8) for i in range(8)]
P=np.linspace(-1.6,1.6,121)
FAMILIES={"edge":[(-3.,0.)],"narrow":[(-.12,.12)],"wide":[(-.6,.6)],"two":[(-.63,-.43),(.08,.32)]}
def cdf(x):
    t=np.clip(x,-1.,1.)
    return (.5*math.pi+np.arcsin(t)+t*np.sqrt(np.maximum(0.,1-t*t)))/math.pi
def exact(intervals):
    return np.clip(1-sum(cdf(P+b)-cdf(P+a) for a,b in intervals),0,1)
def golden(n):
    k=np.arange(n);rho=np.sqrt((k+.5)/n);phi=k*math.pi*(3-math.sqrt(5))
    return rho*np.cos(phi)
def query(sorted_x,intervals,r):
    if len(sorted_x)==0:return None
    x=np.sort(sorted_x/r)
    blocked=sum(np.searchsorted(x,P+b,side="right")-np.searchsorted(x,P+a,side="left") for a,b in intervals)
    return np.clip(1-blocked/len(x),0,1)
def raster_samples(r,phase,ss):
    x=(np.arange(math.floor((phase[0]-r)*ss)-1,math.ceil((phase[0]+r)*ss)+1)+.5)/ss-phase[0]
    y=(np.arange(math.floor((phase[1]-r)*ss)-1,math.ceil((phase[1]+r)*ss)+1)+.5)/ss-phase[1]
    X,Y=np.meshgrid(x,y)
    return X[X*X+Y*Y<=r*r]
def display(v):
    # Fixed authored ghost peak 0.25 over background .08, simple Reinhard then
    # sRGB encoding. This is a code-value proxy, NOT physical ghost imagery.
    z=.08+.25*v;t=z/(1+z)
    return np.rint(255*np.where(t<=.0031308,12.92*t,1.055*t**(1/2.4)-.055))
def accum(a,b):
    d=b-a; step=np.diff(b)-np.diff(a); codes=display(b)-display(a)
    return {"n":len(a),"s2":float(np.sum(d*d)),"s2step":float(np.sum(step*step)),"nstep":len(step),"mx":float(np.max(np.abs(d))),"code2":float(np.sum(codes*codes)),"code_max":float(np.max(np.abs(codes))),"false_dark":int(np.sum((b==0)&(a>.001))),"false_bright":int(np.sum((b==1)&(a<.999)))}
def run():
    methods=["center","ideal16","ideal64","ideal256","depth_center64","depth_center256","raster1x","raster2x","raster4x"]
    for r in RADII:
        stats={m:{"n":0,"s2":0.,"s2step":0.,"nstep":0,"mx":0.,"code2":0.,"code_max":0.,"false_dark":0,"false_bright":0,"refused_frames":0,"refused_tracks":0} for m in methods}
        for phase in PHASES:
            for intervals in FAMILIES.values():
                a=exact(intervals)
                test={"center":query(np.array([0.]),intervals,r)}
                for n in (16,64,256):
                    samples=golden(n)*r
                    test["ideal"+str(n)]=query(samples,intervals,r)
                    if n in (64,256):
                        depth_x=np.floor(samples+phase[0])+.5-phase[0]
                        test["depth_center"+str(n)]=query(depth_x,intervals,r)
                for ss in (1,2,4):
                    test["raster"+str(ss)+"x"]=query(raster_samples(r,phase,ss),intervals,r)
                for m,b in test.items():
                    s=stats[m]
                    if b is None:
                        s["refused_frames"]+=len(a);s["refused_tracks"]+=1;continue
                    for k,v in accum(a,b).items():
                        if k in ("mx","code_max"):s[k]=max(s[k],v)
                        else:s[k]+=v
        ans={}
        for m,s in stats.items():
            ans[m]={"frames":s["n"],"refused_frames":s["refused_frames"],"refused_tracks":s["refused_tracks"],"visibility_rms":math.sqrt(s["s2"]/s["n"]) if s["n"] else None,"step_error_rms":math.sqrt(s["s2step"]/s["nstep"]) if s["nstep"] else None,"worst_visibility_error":s["mx"],"proxy_code_rms":math.sqrt(s["code2"]/s["n"]) if s["n"] else None,"proxy_code_max":s["code_max"],"false_dark":s["false_dark"],"false_bright":s["false_bright"]}
        print(json.dumps({"radius_px":r,"frames_expected":len(P)*len(PHASES)*len(FAMILIES),"methods":ans},sort_keys=True))
    f=85.;N=2.;u=1500.;H=1080;sw=36.;sh=24.
    focus=[]
    for x,y in ((0,0),(.1,0),(.2,.08),(.3,.12)):
        z=1.5;eu=math.sqrt(z*z+x*x+y*y)*1000
        diameter=f*f/(N*(eu-f))*abs(u-eu)/u
        focus.append({"eye_xyz_m":[x,y,z],"erroneous_radial_focus_m":eu/1000,"axial_focus_m":z,"eye_coc_diameter_px":diameter*H/sh})
    print(json.dumps({"85mm_full_frame_f2_eye_focus":focus,"ideal_cos4_corner_transmission":(1+(math.hypot(sw/2,sh/2)/f)**2)**-2,"ideal_cos4_vertical_edge":(1+(sh/2/f)**2)**-2,"ideal_cos4_horizontal_edge":(1+(sw/2/f)**2)**-2},sort_keys=True))
if __name__=="__main__":run()
