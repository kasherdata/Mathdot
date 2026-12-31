"""Offline explicit-corner normal QA, never modifies a mesh or guesses smoothing groups.
Usage: python qa.py input.json > qa_report.json
Input: one object {positions:[[x,y,z],...], groups:[0,...], flip:false,
  optional native_normals:[null or [x,y,z],...]} in expanded triangle-corner order.
Only finite represented binary32 POSITION values, explicitly supplied smooth groups.
"""
import json,sys,math,collections
import numpy as np
from analyze import groups_for,deviation

def refuse(msg):
    print(json.dumps({"status":"REFUSED","reason":msg}))
    raise SystemExit(2)
def main():
    if len(sys.argv)!=2:refuse("expected one explicit-corner JSON input")
    try:
        c=json.load(open(sys.argv[1],encoding="utf8"))
    except (OSError,ValueError):refuse("invalid input JSON")
    if not isinstance(c,dict):refuse("expected object")
    p=c.get("positions");g=c.get("groups");flip=c.get("flip")
    if not isinstance(p,list) or not p or len(p)>12000 or len(p)%3:refuse("nonempty triangle corners, max12000")
    if not isinstance(g,list) or len(g)!=len(p) or any(type(v) is not int or v<-1 or v>=2**32-1 for v in g):refuse("explicit smoothing group per corner, -1 flat or 0…4294967294")
    if type(flip) is not bool:refuse("explicit boolean flip/orientation")
    for v in p:
        if not isinstance(v,list) or len(v)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>np.finfo(np.float32).max for x in v):refuse("finite binary32-range position triples")
    represented=np.array(p,dtype=np.float32).astype(np.float64)
    count=collections.Counter((tuple(v),k) for v,k in zip(represented,g) if k>=0)
    if count and max(count.values())>256:refuse("exact-oracle group contribution budget 256; split audit or use wider implementation")
    nn=c.get("native_normals",None)
    if nn is not None:
        if not isinstance(nn,list) or len(nn)!=len(p):refuse("native normals correspond to original ordered corners")
        for v in nn:
            if v is not None and (not isinstance(v,list) or len(v)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in v)):refuse("native normals must be finite triples or null")
    modeled={"positions":represented.tolist(),"groups":g,"flip":flip}
    _,keys,results=groups_for(modeled)
    report=[]
    for i,key in enumerate(keys):
        r=results[key];suggest=None
        if nn is None:
            if r["certificate"]:suggest=list(r["candidate"])
            status="CERTIFIED_REPRESENTED_DIRECTION" if suggest else ("EXACT_ZERO_NO_DIRECTION" if r["exact_zero"] else "REFUSED_UNCERTAIN")
        else:
            v=nn[i];invalid=v is None or abs(math.hypot(*v)-1)>1e-3
            if r["exact_zero"]:
                status="EXACT_ZERO_NO_DIRECTION" if v is not None and math.hypot(*v)<1e-8 else "MISMATCH_ZERO_EXPECTED_NO_REPAIR"
            elif r["certificate"] and (invalid or deviation(v,r["candidate"])>1e-3):
                suggest=list(r["candidate"])
                status="CERTIFIED_DIAGNOSTIC_SUGGESTION"
            elif r["certificate"]:status="NATIVE_WITHIN_TOLERANCE"
            else:status="REFUSED_UNCERTAIN"
        if suggest is not None:suggest=[float(np.float32(v)) for v in suggest]
        report.append({"corner":i,"status":status,"suggested_normal":suggest,"arithmetic_angle_bound_rad":r["angle_bound"] if math.isfinite(r["angle_bound"]) else None,"face_risk":r["face_risk"],"degenerate_incident":r["degenerate"],"near_collinear_incident":r["near_collinear"],"condition":r["condition"]})
    print(json.dumps({"status":"READ_ONLY_QA","corners":len(p),"input_components_changed_by_binary32_cast":int(np.count_nonzero(np.array(p,dtype=np.float64)!=represented)),"notes":"Directions of represented geometry only. Does not repair topology, recover lost coordinates, infer authored smoothing groups/normals, or write assets.", "report":report},indent=2,allow_nan=False))
if __name__=="__main__":main()
