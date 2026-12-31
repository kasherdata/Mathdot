# Original versus optional FAST range/whole-cell path, actual cloud CPU.
import ctypes as C,numpy as np,json,time
import witness as w
from witness import *
orig=w.lib;fast=C.CDLL(str(HERE/"disk_fast.so"))
fast.reset_panes.argtypes=[];fast.add_pane.argtypes=orig.add_pane.argtypes;fast.render.argtypes=orig.render.argtypes
for z,x,y,t in glass.PANES:fast.add_pane(z,len(x),len(y),np.ascontiguousarray(x,float),np.ascontiguousarray(y,float),np.ascontiguousarray(t,float))
out={}
for name,frame,alpha,block in [("sun",0,.25,False),("wide",1,3.,False),("blocker",1,.25,True)]:
    P,N,K=view(frame,block);ok=(K>=0)&(K!=1)&(P[:,2]<3.99999);P=P[ok];N=N[ok];sx=.08+frame*.15;sy=.94-frame*.08
    times={"original":[],"fast":[]};ret={}
    for rep in range(5):
        for k,l in [("original",orig),("fast",fast)][::(1 if rep%2==0 else -1)]:
            w.lib=l;t=time.perf_counter();v,st,b=run(P,N,sx,sy,alpha,0,block=block);times[k].append(time.perf_counter()-t);ret[k]=(v,st,b)
    a,sa,ba=ret["original"];b,sb,bb=ret["fast"]
    out[name]={"queries":len(P),"max_output_delta":float(np.max(abs(a-b))),"max_bound_delta":float(np.max(abs(ba-bb))),"line_count_different":int(np.count_nonzero(sa[:,1]!=sb[:,1])),"cell_count_different":int(np.count_nonzero(sa[:,0]!=sb[:,0])),"refusal_original":int(sa[:,3].sum()),"refusal_fast":int(sb[:,3].sum()),"median_ms":{k:1000*float(np.median(t[1:])) for k,t in times.items()}}
print(json.dumps(out,indent=2))
