import math, struct
f=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
bits=lambda x:struct.pack('<f',x)
diff=0;maxerr=0;count=0
for m in [4,7,8,11,16,32,64,127,128,257,1024,4096]:
 c,s=f(math.cos(math.tau/m)),f(math.sin(math.tau/m))
 x,z=0.,1.
 for i in range(m+1):
  u=f(f(i)/m)
  a,b=(0.,1.) if i==m else (f(math.sin(u*math.tau)), f(math.cos(u*math.tau)))
  # Give recurrence exact explicit final seam too.
  if i==m:x,z=0.,1.
  diff+=bits(x)!=bits(a) or bits(z)!=bits(b)
  maxerr=max(maxerr,abs(x-a),abs(z-b))
  count+=1
  x,z=f(f(x*c)+f(z*s)), f(f(z*c)-f(x*s))
print("F32 ordinary rotation recurrence differing angular pairs",diff,"/",count,"maximum component error",maxerr)
