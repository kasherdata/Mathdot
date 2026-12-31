import json,sys,math
prefix="MATHDOT_EXPOSURE_RECEIPT "
lines=[line[len(prefix):] for line in open(sys.argv[1],encoding="utf8") if line.startswith(prefix)]
if len(lines)!=1:raise SystemExit("REFUSED: need exactly one complete GPU receipt")
d=json.loads(lines[0]);tol=2/255;out=[];invalid=bool(d.get("failures"))
if d.get("backend")!="forward_plus" or not d.get("adapter"):invalid=True
for row in d.get("rows",[]):
    w,h=row["requested_size"];p={x["pattern"]:x for x in row["patterns"]};issues=[]
    if set(p)!={0,1,2,3}:issues.append("missing patterns")
    else:
        try:
            u,l,r,c=[p[k] for k in range(4)]
            captures=[v[s] for v in p.values() for s in ["manual","auto_early","auto_late"]]
            for v in captures:
                if v["size"]!=[w,h] or not all(math.isfinite(v[k]) for k in ["left","right","central"]):issues.append("invalid capture")
            if not (l["manual"]["left"]-l["manual"]["central"]>tol and r["manual"]["right"]-r["manual"]["central"]>tol):issues.append("strip positive control failed")
            if max(abs(z["manual"]["central"]-u["manual"]["central"]) for z in [l,r,c])>tol:issues.append("central probe differs under manual")
            if min(l["manual"]["left"],r["manual"]["right"])-max(l["manual"]["right"],r["manual"]["left"])<=tol:issues.append("manual mirrored stripe control failed")
            if max(abs(z["auto_early"]["central"]-z["auto_late"]["central"]) for z in [u,l,r,c])>tol*2:issues.append("not settled")
            al,ar=l["auto_late"]["central"],r["auto_late"]["central"]
            ac=c["auto_late"]["central"];au=u["auto_late"]["central"]
            if max(abs(au-al),abs(au-ar),abs(au-ac))<=tol:issues.append("auto exposure effect not demonstrated")
            out.append({"size":[w,h],"controls":issues,"left":al,"right":ar,"center_strip":ac,"uniform":au,
                        "right_minus_left":ar-al,"asymmetry_over_2_codes":abs(ar-al)>tol})
        except (KeyError,TypeError,ValueError) as err:issues.append("invalid capture structure: "+str(err))
    if issues:invalid=True
print(json.dumps({"valid_controls":not invalid,"control_tolerance":tol,"adapter":d.get("adapter"),"results":out,"native_failures":d.get("failures")},indent=2))
if invalid:raise SystemExit(2)
