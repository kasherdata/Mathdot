import argparse, hashlib, json, itertools, sys
from pathlib import Path
from collections import Counter
BODIES=('A_base','B_tall_lean','C_short_broad','D_upper_broad','E_fuller_mid')
OUTFITS=('linen_shirt','tunic_cuff_buckle','shirt_vest_buttons','shirt_vest_open_coat','coat_mantle_free_drape')
POSES=('rest_A','walk_L','walk_R','arms_overhead','arms_forward','elbow_flex','lunge_L','seated','crossbody_twist','deep_crouch')
HELD={'crossbody_twist','deep_crouch'}
CASES=set(itertools.product(BODIES,OUTFITS,POSES))
VIEWS=set(itertools.product(range(0,360,45),(-20,0,30),(2,14)))
PALETTE={(0,0,0):'background',(0,255,0):'allowed',(255,0,0):'covered',(0,0,255):'cloth',(255,255,0):'rigid'}
BLOCKS={'blocked_body','blocked_fit','blocked_unmasked_geometry','blocked_layer_order','blocked_rigid','blocked_lod','blocked_mask','blocked_render','blocked_visual'}
def require(x,msg):
    if not x: raise ValueError(msg)
def key(r,fields): return tuple(r[x] for x in fields)
def exact_matrix(rows,expected,fields):
    keys=[key(r,fields) for r in rows]
    require(len(keys)==len(set(keys)),'duplicate matrix key')
    require(set(keys)==expected,'missing or unexpected matrix key')
def safe_art(root,receipt):
    s=receipt['file']; p=(root/s).resolve()
    require(not Path(s).is_absolute() and p.is_relative_to(root),'artifact path escapes root')
    require(p.is_file(),'artifact absent')
    data=p.read_bytes()
    require(hashlib.sha256(data).hexdigest()==receipt['sha256'],'artifact digest')
    return p,data
def qa(root,receipt,require_chart=False):
    _,b=safe_art(root,receipt); d=json.loads(b)
    require(d.get('ok') is True and d.get('body_closed') is True and d.get('exterior_checked') is True,'QA lacks body/exterior success')
    require(d.get('contact_pairs')==0 and d.get('close_pairs')==0 and d.get('unknown_pairs')==0 and not d.get('budget_exhausted',True),'QA contact/unknown/budget')
    if require_chart: require(d.get('paired_chart_gap_certified') is True,'rest chart not certified')
def image(root,receipt,ids=True):
    from PIL import Image
    p,_=safe_art(root,receipt)
    with Image.open(p) as im:
        require(im.format=='PNG' and im.size==(960,540),'image format or dimensions')
        require(im.mode=='RGB','image must retain exact RGB readback')
        raw=im.tobytes()
        if not ids: return raw,None
        counts=Counter(im.getdata())
    require(set(counts)<=set(PALETTE),'unknown ID color (AA/color conversion/calibration)')
    return raw,{PALETTE[k]:v for k,v in counts.items()}
def validate(m,root):
    # Receipt provenance must also be independently checked against actual linked engine logs.
    require(m.get('backend')=='actual_forward_plus' and m.get('renderer')=='forward_plus','not actual renderer receipt')
    require(m.get('driver') in ('vulkan','d3d12'),'unsupported driver')
    require(m.get('build')=='custom_build' and len(m.get('engine_commit',''))==40 and m.get('workflow_id'),'missing linked provenance')
    safe_art(root,m['engine_log'])
    _,counts=image(root,m['palette_calibration'])
    require(set(counts)==set(PALETTE.values()) and all(counts[x]>0 for x in counts),'incomplete palette calibration')
    rows=m['cases']; exact_matrix(rows,CASES,('body','outfit','pose'))
    out=Counter(); masks=0; captures=set()
    for case in rows:
        require(case.get('withheld') is (case['pose'] in HELD),'withheld split changed')
        require(case.get('ordinary_baseline') in ('pass','refuse','not_run'),'ordinary baseline missing')
        s=case['status']; out[s]+=1
        if s in BLOCKS:
            require(case.get('reason') and not case.get('mask_enabled',False),'blocked case without reason or masking')
            safe_art(root,case['block_evidence']); continue
        require(s=='pass_finite','unknown case status')
        require(case['ordinary_baseline']!='not_run','baseline not executed')
        safe_art(root,case['ordinary_evidence'])
        require(case.get('fit_native') is True and case.get('layer_order_validated') is True and case.get('rigid_clearance_validated') is True,'native fit/order/rigid gate')
        require(case.get('unmasked_geometry') is True,'masked geometry cannot certify')
        for k in ('fit_evidence','order_evidence','rigid_evidence','coverage_face_map','posed_cpu_bake'): safe_art(root,case[k])
        require(case.get('coverage_definition_frozen') is True and case.get('render_bake_parity_verified') is True,'coverage/skinning gate')
        qa(root,case['rest_qa'],require_chart=case.get('layer_topology')=='paired')
        qa(root,case['pose_qa'])
        lod=case['lods']; require(len(lod)>=2 and len(set(x['id'] for x in lod))==len(lod) and 0 in [x['id'] for x in lod],'missing distinct LODs')
        for x in lod: qa(root,x['unmasked_pose_qa']); safe_art(root,x['mesh_evidence'])
        enabled=case.get('mask_enabled',False)
        if enabled:
            masks+=1
            require(case.get('masked_face_count',0)>0,'mask removes no faces')
            require(case.get('mask_coverage_certified') is True,'mask not certified before render')
            safe_art(root,case['mask_evidence'])
        views=case['views']; exact_matrix(views,VIEWS,('azimuth','elevation','distance'))
        used=set(); body_covered=0; cloth_seen=0
        for view in views:
            require(view.get('actual_camera') is True,'camera render not observed')
            used.add(view['lod_id'])
            for k in ('unmasked_id','body_only_id')+(('masked_id',) if enabled else ()):
                fn=view[k]['file']; require(fn not in captures,'capture file reused'); captures.add(fn)
            ur,uc=image(root,view['unmasked_id']); _,bc=image(root,view['body_only_id'])
            require(uc.get('covered',0)==0,'covered skin visible')
            require(not bc.get('cloth',0) and not bc.get('rigid',0),'body-only pass includes garment')
            body_covered+=bc.get('covered',0); cloth_seen+=uc.get('cloth',0)+uc.get('rigid',0)
            if enabled:
                mr,_=image(root,view['masked_id']); require(mr==ur,'mask changed visible classification or silhouette')
        require(body_covered>0 and cloth_seen>0,'coverage control did not exercise garment')
        require(used==set(x['id'] for x in lod),'not all LODs observed across camera grid')
        if case['pose']=='rest_A' or case['withheld']:
            for k in ('pbr_front_near','pbr_front_far'): image(root,case[k],ids=False)
            require(case.get('appearance_review_pass') is True,'PBR appearance unreviewed')
            safe_art(root,case['appearance_review'])
    complete=bool(len(rows)==250 and out['pass_finite']==250 and masks>0)
    if complete:
        _,neg=safe_art(root,m['mask_negative_control']); negative=json.loads(neg)
        require(negative.get('unsafe_candidate_refused') is True and negative.get('inputs_unchanged') is True,'unsafe mask control not refused')
    return {'finite_view_gate_passed':complete,'universal_view_claim':False,'cases':250,'planned_views':250*len(VIEWS),'accepted_views':out['pass_finite']*len(VIEWS),'case_status':dict(out),'nonempty_certified_masks':masks}
def self_test():
    rows=[dict(body=b,outfit=o,pose=p) for b,o,p in sorted(CASES)]
    require(len(rows)==250 and len(VIEWS)==48,'matrix cardinality')
    exact_matrix(rows,CASES,('body','outfit','pose'))
    for bad in (rows[:-1],rows+[rows[0]],rows[:-1]+[rows[0]]):
        try: exact_matrix(bad,CASES,('body','outfit','pose'))
        except ValueError: continue
        raise AssertionError('matrix false accept')
    require(sum(r['pose'] in HELD for r in rows)==50,'held-out cardinality')
    print('MATRIX_SELFTEST_ONLY 250 cases 48 views/case 12000 planned; 3 malformed cases rejected; no actual engine/images')
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('manifest',nargs='?'); ap.add_argument('--self-test',action='store_true'); args=ap.parse_args()
    if args.self_test: self_test(); sys.exit(0)
    require(args.manifest,'manifest required'); p=Path(args.manifest).resolve(); result=validate(json.loads(p.read_text()),p.parent)
    print(json.dumps(result,sort_keys=True)); sys.exit(0 if result['finite_view_gate_passed'] else 2)

