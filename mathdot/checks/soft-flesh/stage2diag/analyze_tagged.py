"""Compare actual origin-tagged neutral numerical traces. Never infer input parity.
One result per sequence, exact serialized input fields and exact buffer bytes.
"""
import argparse,base64,itertools,json,math,struct
from pathlib import Path
INPUT_BYTES=('push','bones','shapes','muscles','body_stiffness','touch_stiffness')
INPUT_FIELDS=('marker','cage','point_count','expected_bytes','steps','body_stiffness_revision','touch_stiffness_revision')
def readp(p):
    setup=json.loads((p/'tagged-setup.json').read_text())
    status=json.loads((p/'tagged-status.json').read_text())
    rows=[json.loads(s) for s in (p/'tagged-readback.jsonl').read_text().splitlines() if s.strip()]
    if not rows:raise ValueError('empty records')
    seq=[r['sequence'] for r in rows];gens={r['generation'] for r in rows}
    if len(gens)!=1 or setup.get('generation') not in gens or any(not isinstance(s,int) or s<=0 for s in seq) or len(set(seq))!=len(seq) or sorted(seq)!=list(range(1,len(seq)+1)):raise ValueError('missing/duplicate/generation')
    if status.get('failed',-1)!=0 or status.get('pending',-1)!=0 or not status.get('complete') or status.get('missing_markers')!=[]:raise ValueError(f'native queue fault {status}')
    if status.get('generation') not in gens or sorted(r['arrival'] for r in rows)!=list(range(1,len(rows)+1)):raise ValueError('arrival or generation mismatch')
    if len(base64.b64decode(setup['front'],validate=True))!=36 or not setup['setup']:raise ValueError('bad setup')
    for record in setup['setup']:
        for field in ('points','point_cells','cell_points','stiffness','point_muscles','links'):base64.b64decode(record[field],validate=True)
        # ABI: GpuPoint is 48 bytes: four initial floats, eight uint16,
        # inverse_mass/hold floats, then two uint32. Never reinterpret integer
        # fields as float. The setup must be finite before comparison.
        pts=base64.b64decode(record['points'],validate=True)
        if not pts or len(pts)%48:raise ValueError('invalid GpuPoint setup size')
        for i in range(len(pts)//48):
            off=48*i
            floats=(*struct.unpack_from('<4f',pts,off),*struct.unpack_from('<2f',pts,off+32))
            if not all(math.isfinite(x) for x in floats):
                bad=[k for k,value in zip(('rest_x','rest_y','rest_z','outside','inverse_mass','hold'),floats) if not math.isfinite(value)]
                raise ValueError(f'nonfinite GpuPoint setup cage={record.get("cage")} point={i} fields={bad}')
            if floats[4]<=0 or floats[5]<0:raise ValueError(f'invalid point mass or hold cage={record.get("cage")} point={i}')
    if any(status.get(k)!=len(rows) for k in ('executed','submitted','completed','queued_sequence','last_sequence','fixture_received')):raise ValueError('native count mismatch')
    markers={r['marker'] for r in rows}
    missing=list(set(range(301))-markers)
    if missing:raise ValueError(f'missing fixture markers {missing[:12]}')
    for r in rows:
        r['data']=base64.b64decode(r['data'],validate=True)
        if len(r['data'])!=r['expected_bytes'] or len(r['data'])<16*r['point_count'] or not all(math.isfinite(x[0]) for x in struct.iter_unpack('<f',r['data'][:16*r['point_count']])):raise ValueError('byte count or nonfinite display')
        for k in INPUT_BYTES:
            r[k]=base64.b64decode(r[k],validate=True)
        if len(r['push'])!=224:raise ValueError('unexpected push ABI')
        if any(struct.unpack_from('<I',r['push'],i*112+12)[0]&8 for i in range(2)):raise ValueError('zero control used glide')
    return setup,{r['sequence']:r for r in rows}
def compare(a,b):
    sa,aa=a;sb,bb=b
    out={'submission_count_a':len(aa),'submission_count_b':len(bb),'setup_exact':sa==sb,'input_mismatch_count':0,'first_input_mismatch':None,'output_mismatch_count':0,'first_output_mismatch':None,'comparison_ready':False}
    # Generation IDs are fixture-local but should each be one stable value.
    # Exact setup is required; seq count and marker order must match.
    if sa!=sb or aa.keys()!=bb.keys():return out
    for k in sorted(aa):
        x,y=aa[k],bb[k]
        fields=[f for f in INPUT_FIELDS+INPUT_BYTES if x[f]!=y[f]]
        if fields:
            out['input_mismatch_count']+=1
            if out['first_input_mismatch'] is None:out['first_input_mismatch']={'sequence':k,'marker_a':x['marker'],'marker_b':y['marker'],'fields':fields}
    if out['input_mismatch_count']:return out
    out['comparison_ready']=True
    for k in sorted(aa):
        x,y=aa[k],bb[k]
        if x['data']!=y['data']:
            out['output_mismatch_count']+=1
            if out['first_output_mismatch'] is None:
                n=x['point_count']*16
                pairs=list(zip(struct.iter_unpack('<f',x['data'][:n]),struct.iter_unpack('<f',y['data'][:n])))
                values=[abs(a[0]-b[0]) for a,b in pairs]
                out['first_output_mismatch']={'sequence':k,'marker':x['marker'],'max_display_component_m':max(values) if values and all(math.isfinite(v) for v in values) else None,'tail_diff':x['data'][n:]!=y['data'][n:]}
    return out
def main(root):
    out={'scope':'Raw readback trace diagnostics; no physical acceptance or GPU hardware claim.','cases':{},'missing_or_invalid':{},'grid_preflight':{},'queue_status':{}}
    for scene in ('standing','lean75','inverted','front_press','side_press','sudden_stop'):
        data={}
        for mode in ('candidate','legacy'):
            for rep in (1,2) if scene in ('lean75','sudden_stop') else (1,):
                name=f'{mode}-{rep}'
                try:
                    case_path=root/mode/f'{scene}-{rep}'
                    data[name]=readp(case_path)
                    status=json.loads((case_path/'tagged-status.json').read_text())
                    out['queue_status'][scene+'/'+name]={k:status.get(k) for k in ('complete','queued_sequence','out_of_order','max_drained_batch','failed')}
                except Exception as e:out['missing_or_invalid'][scene+'/'+name]=str(e)
        out['cases'][scene]={x+' vs '+y:compare(data[x],data[y]) for x,y in itertools.combinations(data,2)}
    for scene in ('front_press','side_press'):
        for fine in ('0','.0084'):
            name=f'grid-{scene}-{fine}'
            try:
                p=json.loads((root/'candidate'/name/'grid_preflight.json').read_text())
                if p['failures'] or not p['info']['ready']:raise ValueError('invalid native grid preflight')
                keys=['glide_body_grid']+(['glide_touch_grid'] if fine!='0' else [])
                for key in keys:
                    r=p['info'][key]
                    if r['moving_point_count']+r['still_point_count']!=r['point_count'] or not r.get('scan_performed'):raise ValueError('partition or scan missing')
                    total=sum(r[k] for k in ('rejected_nonpositive_or_nan_base','rejected_firm','rejected_no_match','rejected_ambiguous','rejected_weight_or_amount','rejected_reducible','selected_before_cage_gate'))
                    if total!=r['moving_point_count']:raise ValueError('gate accounting mismatch')
                    if r['geometry_unique_moving']+r['geometry_ambiguous_moving']>r['moving_point_count'] or r['geometry_unique_still']+r['geometry_ambiguous_still']>r['still_point_count']:raise ValueError('geometry accounting mismatch')
                out['grid_preflight'][name]={k:p['info'][k] for k in keys}
                out['grid_preflight'][name]['refused']=p['info']['glide_refused']
            except Exception as e:out['missing_or_invalid'][name]=str(e)
    if not any((x.get('max_drained_batch') or 0)>1 for x in out['queue_status'].values()):out['missing_or_invalid']['queue_control']='No multi-completion drain observed.'
    print(json.dumps(out,indent=2,allow_nan=False))
    (root/'tagged-report.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    # This follow-up isolates a known uninitialized accumulator; require all
    # exact finite zero-mode pairs. This is not physical acceptance.
    bad=[(scene,pair) for scene,cases in out['cases'].items() for pair,r in cases.items() if not r['comparison_ready'] or r['output_mismatch_count']]
    pair_count=sum(len(cases) for cases in out['cases'].values())
    return 2 if out['missing_or_invalid'] else (3 if bad or pair_count!=16 else 0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);raise SystemExit(main(p.parse_args().root))
