"""Follow-up raw artifact analysis, including mismatched setups; not parity."""
import base64,collections,hashlib,itertools,json,math,struct,sys
from pathlib import Path
root=Path(sys.argv[1]);groups=collections.defaultdict(dict);runs={};pairs={}
INPUT_BYTES=('push','bones','shapes','muscles','body_stiffness','touch_stiffness')
INPUT_FIELDS=('marker','cage','point_count','expected_bytes','steps','body_stiffness_revision','touch_stiffness_revision')
def sha(b):return hashlib.sha256(b).hexdigest()
def f32(b,i):return struct.unpack_from('<f',b,i)[0]
def show(x):return x if math.isfinite(x) else str(x)
def read(d):
    s=json.loads((d/'tagged-setup.json').read_text())
    for rec in s['setup']:
        for k in ('points','point_cells','cell_points','stiffness','point_muscles','links'):
            rec[k]=base64.b64decode(rec[k],validate=True)
    r={}
    for row in map(json.loads,(d/'tagged-readback.jsonl').read_text().splitlines()):
        for k in INPUT_BYTES+('data',):row[k]=base64.b64decode(row[k],validate=True)
        assert row['sequence'] not in r
        r[row['sequence']]=row
    assert set(r)==set(range(1,len(r)+1))
    return s,r
for p in sorted(root.glob('*/*/tagged-status.json')):
    d=p.parent;s,r=read(d);name,k=d.name.rsplit('-',1);groups[name][d.parent.name+'-'+k]=(s,r)
    b=s['setup'][0]['points'];assert len(b)%48==0
    h=[f32(b,i+36) for i in range(0,len(b),48)];nf=[i for i,v in enumerate(h) if not math.isfinite(v)]
    runs[str(d.relative_to(root))]=dict(sequences=len(r),points_sha256=sha(b),count=len(h),nonfinite_hold=nf,finite_hold=len(h)-len(nf),firm_finite=sum(math.isfinite(v) and v>=400000 for v in h),output_len=len(r[1]['data']),first_output_sha256=sha(r[1]['data']),output_nonfinite_f32_words=sum(sum(not math.isfinite(v[0]) for v in struct.iter_unpack('<f',q['data'])) for q in r.values()))
for name,group in groups.items():
    pairs[name]={}
    for (la,(sa,a)),(lb,(sb,b)) in itertools.combinations(group.items(),2):
        assert set(a)==set(b)
        ds=[]
        for k in sorted(set(sa)|set(sb)):
            if k!='setup' and sa.get(k)!=sb.get(k):ds.append(dict(field=k,a=str(sa.get(k)),b=str(sb.get(k))))
        assert len(sa['setup'])==len(sb['setup'])
        for j,(u,v) in enumerate(zip(sa['setup'],sb['setup'])):
            for k in sorted(set(u)|set(v)):
                x,y=u.get(k),v.get(k)
                if x==y:continue
                if not isinstance(x,bytes) or not isinstance(y,bytes):ds.append(dict(cage=j,field=k,a=x,b=y));continue
                pos=[i for i,(q,w) in enumerate(zip(x,y)) if q!=w];q=dict(cage=j,field=k,len_a=len(x),len_b=len(y),byte_offsets=pos)
                if k=='points' and len(x)==len(y) and len(x)%48==0:
                    q['words']=[dict(point=(4*i)//48,offset=(4*i)%48,a_hex=x[4*i:4*i+4].hex(),b_hex=y[4*i:4*i+4].hex(),a_f32=show(f32(x,4*i)),b_f32=show(f32(y,4*i))) for i in sorted(set(j//4 for j in pos))]
                ds.append(q)
        ins=[i for i in sorted(a) if any(a[i][k]!=b[i][k] for k in INPUT_FIELDS+INPUT_BYTES)];outs=[]
        for i in sorted(a):
            if a[i]['data']==b[i]['data']:continue
            n=a[i]['point_count'];assert n==b[i]['point_count'];x=list(struct.iter_unpack('<4f',a[i]['data']))[:n];y=list(struct.iter_unpack('<4f',b[i]['data']))[:n];dis=[math.dist(q[:3],w[:3]) for q,w in zip(x,y)];j=max(range(n),key=dis.__getitem__)
            outs.append(dict(sequence=i,marker=a[i]['marker'],differing_vec4_count=sum(q!=w for q,w in zip(x,y)),max_xyz=dis[j],max_point=j,point496_xyz=dis[496] if n>496 else None))
        pairs[name][la+' vs '+lb]=dict(setup_exact=sa==sb,setup_differences=ds,input_mismatch_count=len(ins),first_input_mismatch=ins[0] if ins else None,output_mismatch_count=len(outs),first_output_mismatch=outs[0] if outs else None,last_output_mismatch=outs[-1]['sequence'] if outs else None,peak_xyz=max(outs,key=lambda q:q['max_xyz']) if outs else None,peak_point496=max(outs,key=lambda q:q['point496_xyz']) if outs else None)
print(json.dumps(dict(runs=runs,pairs=pairs),indent=2,allow_nan=False))
