import json,sys,statistics,hashlib,math
from pathlib import Path
root=Path(sys.argv[1]);C=[[.25,.25,.25],[.6,.22,.1],[.48,.48,.48],[.18,.58,.30],[.70,.3,.5]]
def inv(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def srgb(v):return 12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055
def lin_hex(col):return [inv(int(col[i:i+2],16)/255) for i in (0,2,4)]
def quant(p):return [[round(v*255) for v in x] for x in p]
def hash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
cases={};raw={}
for p in sorted(root.glob('color*.log')):
    b=p.read_bytes();txt=b.decode('utf-16') if b.startswith((b'\xff\xfe',b'\xfe\xff')) else b.decode('utf-8-sig');lines=[x for x in txt.splitlines() if x.startswith('SDFGI_PROBE=')]
    if not lines:continue
    j=json.loads(lines[-1][12:]);tag=p.stem;raw[tag]=j;rec=j['records'][-1]
    cases[tag]={'case':j['case'],'bg':j['bg'],'direction':j['enabled'],'linear_option':j.get('linear_enabled',False),'panels':quant(rec['panels']),'reference':quant(rec['ref_swatches'][1::3]),'gpu_median':statistics.median(j['gpu_ms']),'hash':hash(root/tag/'final.png'),'log_sha':hash(p),'diagnostics':[l for l in txt.splitlines() if 'ERROR' in l or 'WARNING' in l], 'records':[{'frame':r['frame'],'bg':r.get('current_bg',j['bg']),'panels':quant(r['panels'])} for r in j['records']]}
summary={'count':len(cases),'white_black_controls':{},'disabled_parity':{},'ambient_clear_controls':{},'color_pairs':{},'dynamic':{},'diagnostics':sum(len(c['diagnostics']) for c in cases.values())}
for dmode in ('off','on'):
    lin='linear-'+dmode
    for bg in ('4d80cc','804d33','202020','ffffff','000000'):
        a=cases[f'colorfix-uniform-{dmode}-{bg}'];b=cases[f'colorfix-uniform-{lin}-{bg}'];old=cases[f'colored-uniform-{dmode}-{bg}'];summary['disabled_parity'][dmode+'-'+bg]=a['hash']==old['hash']
        if bg in ('ffffff','000000'):summary['white_black_controls'][dmode+'-'+bg]=a['hash']==b['hash']
        white=raw[f'colorfix-uniform-{dmode}-ffffff']['records'][-1]['panels'];L=lin_hex(bg)
        target=[[inv(v)*L[k] for k,v in enumerate(row)] for row in white] # explicitly removes separate normalization difference
        def stats(tag):
            p=raw[tag]['records'][-1]['panels'];errs=[abs(inv(p[i][k])-target[i][k]) for i in range(5) for k in range(3)];codes=[abs(round(p[i][k]*255)-round(srgb(target[i][k])*255)) for i in range(5) for k in range(3)]
            physical=[abs(inv(p[i][k])-C[i][k]*.4*L[k]) for i in range(5) for k in range(3)]
            return dict(mean_abs_linear_spectral=sum(errs)/15,max_abs_linear_spectral=max(errs),max_code_to_white_calibrated=max(codes),mean_abs_physical=sum(physical)/15)
        summary['color_pairs'][dmode+'-'+bg]={'off':stats(f'colorfix-uniform-{dmode}-{bg}'),'on':stats(f'colorfix-uniform-{lin}-{bg}')}
    for case in ('ambient','clear'):
        a=cases[f'colorfix-{case}-{dmode}-4d80cc'];b=cases[f'colorfix-{case}-{lin}-4d80cc'];summary['ambient_clear_controls'][dmode+'-'+case]=a['hash']==b['hash']
    for m in [dmode,lin]:
        r=cases[f'colorfix-color_cycle-{m}-4d80cc']['records'];summary['dynamic'][m]=[{'frame':x['frame'],'bg':x['bg'],'matches_static':x['panels']==cases[f"colorfix-uniform-{m}-{x['bg']}"]['panels']} for x in r]
(root/'color-analysis.json').write_text(json.dumps({'summary':summary,'cases':cases},indent=2));print(json.dumps(summary))
