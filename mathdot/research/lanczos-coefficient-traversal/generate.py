import random,struct
from pathlib import Path
rng=random.Random(82391)
sizes=[(1,1,1,8),(1,17,19,1),(17,1,1,19),(5,7,11,13),(13,11,5,7),(8,8,16,16),(17,31,29,9),(31,17,9,29),(31,31,1,1),(127,13,3,97),(3,97,127,13),(79,81,80,83),(64,64,17,17),(19,23,19,47),(23,19,47,19),(47,19,19,19),(256,128,333,99),(256,256,127,127)]
# storage types: byte, float32, float16, uint16. Input bits are not applied sRGB transforms.
with open('cases.bin','wb') as f:
 for kind in range(4):
  for c in range(1,5):
   for z,(w,h,W,H) in enumerate(sizes):
    n=w*h*c
    a=[]
    for i in range(n):
     pattern=z%6
     u=rng.random() if pattern==0 else (i%17)/16 if pattern==1 else 1.0 if pattern==2 else float(i%(w*c)<c) if pattern==3 else float((i//c)%2) if pattern==4 else rng.random()**6
     if kind==0:a.append(round(u*255))
     elif kind==3:a.append(round(u*65535))
     else:a.append(u*40-12 if pattern!=2 else 0.125)
    if kind==0:data=bytes(a)
    elif kind==1:data=struct.pack('<%df'%n,*a)
    elif kind==2:data=struct.pack('<%de'%n,*a)
    else:data=struct.pack('<%dH'%n,*a)
    f.write(struct.pack('<6I',kind,c,w,h,W,H));f.write(data)
