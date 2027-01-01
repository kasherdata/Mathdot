import math,itertools,json
R=.065;V=2*math.pi*R**3/3;Cs=[(-.0702,0.),(.0702,0.)];o=[]
for h in (.0252,.0126,.0084,.0063):
 for sh in ((0.,0.,0.),(.37*h,.21*h,0.)):
  for c2 in Cs:
   c=(*c2,0.);lower=[math.floor((c[i]-R-sh[i])/h) for i in range(2)]+[0];upper=[math.floor((c[i]+R-sh[i])/h)+1 for i in range(2)]+[math.ceil(R/h)];counts=[0,0,0];outside=0
   for k in itertools.product(*(range(l,u) for l,u in zip(lower,upper))):
    lo=[h*k[i]+sh[i] for i in range(3)];hi=[x+h for x in lo];mi=sum(max(l-x,x-u,0.)**2 for l,u,x in zip(lo,hi,c));ma=sum(max((l-x)**2,(u-x)**2) for l,u,x in zip(lo,hi,c));mid=sum(((l+u)/2-x)**2 for l,u,x in zip(lo,hi,c))
    counts[0]+=ma<=R*R;counts[1]+=mid<R*R;counts[2]+=mi<R*R;outside+=(mid<R*R and ma>R*R)
   o.append(dict(h=h,shift=sh,center=c2,inside=counts[0],center_selected=counts[1],positive_intersection=counts[2],boundary_selected=outside,inside_vol_ratio=counts[0]*h**3/V,center_vol_ratio=counts[1]*h**3/V,full_intersection_ratio=counts[2]*h**3/V))
print(json.dumps(o,indent=2))
