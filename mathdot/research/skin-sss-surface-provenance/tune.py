from probe import *

cases=[('flat',0,0),('slope',0,1.4),('curve',0,.5),('separate',8,.25),('fold',8,.7),('oval',5,.4),('near',.1,.25),('coplanar',0,.25),('hole',8,.25),('constant',0,1.4)]
summary=[]
for cutoff in [.25,.5,1.25,2.5,4,8,16]:
    err={}
    for kind,gap,slope in cases:
        f=make(kind,gap,slope,1.75);r=blur(f,'oracle',4.5)
        err[kind]=stats(blur(f,'normal-depth',4.5,cutoff),r,f)
    summary.append(dict(cutoff=cutoff,error=err))
print(json.dumps(summary))
