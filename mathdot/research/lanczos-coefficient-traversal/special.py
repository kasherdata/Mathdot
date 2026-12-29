import struct,random
rng=random.Random(99222)
with open('special.bin','wb') as f:
 for c in range(1,5):
  for i in range(12):
   w,h,W,H=[(3,7,11,9),(13,11,7,5),(1,7,9,1),(16,16,23,11)][i%4]
   f.write(struct.pack('<6I',1,c,w,h,W,H))
   vals=[0,0x80000000,1,0x80000001,0x7f7fffff,0xff7fffff,0x7f800000,0xff800000,0x7fc12345,0xffc12345,0x3f800000,0xbf800000]
   for j in range(w*h*c):
    f.write(struct.pack('<I',rng.choice(vals)))
