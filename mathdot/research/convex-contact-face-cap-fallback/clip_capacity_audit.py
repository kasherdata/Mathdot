from witness_final import *
def bounded_clip(a,b):
    limit=len(a)+len(b)
    if max(len(a),len(b))>MAX_N:return None,0
    p=list(a); peak=len(p)
    for x,y in edges(b):
        if not p:break
        q=[]
        for s,t in edges(p):
            u=orient(x,y,s);v=orient(x,y,t)
            if u>=0:q.append(s)
            if (u<0<v) or (v<0<u):q.append(add(s,mul(sub(t,s),u/(u-v))))
            if len(q)>limit:return None,max(peak,len(q))
        p=q;peak=max(peak,len(p))
    return p,peak
j=json.loads(next(l for l in open(sys.argv[1]) if l.startswith("{")))
cats={x["n"]:x for x in j["catalogs"]}
peak=0;checks=0
for q in j["queries"]:
    if q["far"] or q["contact_count"]>0:continue
    c=cats[q["n"]];a=ccw(c["top" if q["side"]>0 else "bottom"])
    P=c[("permuted_" if q["perm"] else "")+("bottom" if q["side"]>0 else "top")]
    m=q["matrix"];d=q["delta"];b=ccw([(m[0]*x+m[1]*y+d[0],m[2]*x+m[3]*y+d[1]) for x,y in P])
    p,k=bounded_clip(a,b)
    assert p is not None and p==clip(a,b) and len(p)>0
    peak=max(peak,k);checks+=1
r=random.Random(180467); peak2=0
for j in range(128):
    na=17+r.randrange(240);nb=17+r.randrange(240)
    a=regular(na,1.,r.uniform(-math.pi,math.pi));b=regular(nb,1.,r.uniform(-math.pi,math.pi),(r.uniform(-2,2),r.uniform(-2,2)))
    p,k=bounded_clip(a,b);assert p is not None and p==clip(a,b)
    peak2=max(peak2,k)
print(json.dumps({"native_empty_checks":checks,"native_peak_vertices":peak,"synthetic_checks":128,"synthetic_peak_vertices":peak2,"capacity_refusal_257":bounded_clip(regular(257,1.,0.),regular(32,1.,0.))[0] is None},indent=2))
