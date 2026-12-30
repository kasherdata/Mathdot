import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
D={}
for p in ['corrected-wood','corrected-fabric','corrected-rock-ood']:
 for l in (HERE/(p+'.txt')).read_text().splitlines():
  if l.startswith('ROW='):D.update(json.loads(l[4:]))
A={}
for l in (HERE/'native-mips.txt').read_text().splitlines():
 if l.startswith('ROW='):A.update(json.loads(l[4:]))
out={}
for asset,r in D.items():
 out[asset]={}
 for mode in ['wave64-r2-full-overlap','wave128-r3-full-discrete-quintic','wave128-r3-height-discrete-quintic','exemplar16-overlap','RPN-train-exemplar']:
  rr={}
  for i,v in r['heldout'].items():
   m=v['metrics'][mode];d=m['detail_stats'];base=v['metrics']['low-native'];low=A[asset][i]['low-direct-native'];ratio=m['motion_delta_rms']/max(m['motion_delta_rms_ref'],1e-12)
   g=dict(authored_stochastic=asset!='ToyCar',stationarity=v['stationary_rms_shift']<=.25,peak=max(r['train_diagnostics']['max_peak10'],v['source_peak10'])<=.2,rms=d['rms_rel_mean']<=.25,corr=d['cross_corr_rmse']<=.15,spectrum=d['spectral_shape_l1']<=.45,shade=m['shade_distribution']['quantile_mae']<=max(.001,.55*base['shade_distribution']['quantile_mae']),aniso=m['aniso8_distribution']['quantile_mae']<=1.1*low['aniso8_distribution']['quantile_mae'],motion=.6<=ratio<=1.4)
   if 'height' in mode:g['physical']=max(r['train_diagnostics']['mean_curl'],v['source_curl'])<=.1
   rr[i]={'pass':all(g.values()),'failed':[k for k,v in g.items() if not v],'aniso_ratio':m['aniso8_distribution']['quantile_mae']/low['aniso8_distribution']['quantile_mae']}
  out[asset][mode]=rr
print(json.dumps(out))
