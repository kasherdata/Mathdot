from study import *

def negative():
  data=[]
  x,y=grid(256)
  for k,W in enumerate(WAVES):
    for dep in [.4,.8,1.3]:
      h,_,_=hfun(x,y,W,.29);a,b,w=mapping(x,y,W,.29,dep)
      hit=np.zeros_like(x,dtype=bool)
      for s in np.linspace(.001,.999,96):
        z=h-s*(h+dep);hv=hfun(x+s*(a-x),y+s*(b-y),W,.29)[0]
        hit|=z>hv+1e-10
      # actual blocker on plane z=-dep/2, rectangular footprint
      s=(h+dep*.5)/(h+dep);bx=(x+s*(a-x))%L;by=(y+s*(b-y))%L
      block=(bx>1.0)&(bx<2.2)&(by>1.25)&(by<2.3)
      a0=histogram(a,b,w)*(N/256)**2;r=histogram(a,b,w*(~block)*(~hit))*(N/256)**2
      data.append([k,dep,float(hit.mean()),float(block.mean()),metric(filtered(a0),filtered(r)),float((w*block).sum()/w.sum())])
  print(json.dumps(data))
negative()
