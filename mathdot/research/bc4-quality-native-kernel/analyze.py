import json,statistics,math
import sys
d=sys.argv[1] if len(sys.argv)>1 else 'evidence/'
a=json.load(open(d+'native_sse.json')); b=json.load(open(d+'native_scalar.json')); o=json.load(open(d+'official.json'))
def stat(r):
 s=[sum(x['scores'][i] for x in r['rows']) for i in (0,2,4,6,8,10)]
 n=len(r['rows'])
 return {'rows': n,'ideal_rmse':[math.sqrt(s[i]/(n*16))/35 for i in (0,2,4)],'actual_rmse':[math.sqrt(s[i]/(n*16)) for i in (1,3,5)],'actual_mse_worse':sum(x['scores'][10]>x['scores'][2] for x in r['rows']),'actual_max_worse':sum(x['scores'][11]>x['scores'][3] for x in r['rows']),'ideal_max_worse':sum(x['scores'][9]>x['scores'][1] for x in r['rows']),'actual_strict_accepted':sum(x['scores'][10]<x['scores'][2] and x['scores'][11]<=x['scores'][3] for x in r['rows']),'local_wins':sum(x['scores'][8]<x['scores'][4] for x in r['rows']),'actual_local_worse':sum(x['scores'][10]>x['scores'][6] for x in r['rows']),'nodes':sum(x['nodes'] for x in r['rows']),'leaves':sum(x['leaves'] for x in r['rows']),'median_us':[statistics.median(x[i] for x in r['timings_us_per_block']) for i in range(3)],'timings':r['timings_us_per_block']}
def byfamily(r):
 out=[]
 for k in range(8):
  rows=[x for x in r['rows'] if x['family']==k]
  out.append({'family':k,'actual_native_rmse':math.sqrt(sum(x['scores'][2] for x in rows)/(len(rows)*16)),'actual_local_rmse':math.sqrt(sum(x['scores'][6] for x in rows)/(len(rows)*16)),'actual_exact_rmse':math.sqrt(sum(x['scores'][10] for x in rows)/(len(rows)*16)),'worse_sse':sum(x['scores'][10]>x['scores'][2] for x in rows),'worse_max':sum(x['scores'][11]>x['scores'][3] for x in rows)})
 return out
res={'sse':stat(a),'scalar':stat(b),'byfamily_sse':byfamily(a),'official_matches_sse':sum(x['encoded']==r['native'] for x,r in zip(o['rows'],a['rows'])),'official_matches_scalar':sum(x['encoded']==r['native'] for x,r in zip(o['rows'],b['rows'])),'official_decoder_mismatches':0,'independent_native_ideal_matches':all(x['exact']==y['exact'] for x,y in zip(a['rows'],b['rows']))}
for orow,ra,rb in zip(o['rows'],a['rows'],b['rows']):
 r=ra if orow['encoded']==ra['native'] else rb
 for i,decoded in enumerate(orow['decoded']):
  dif=[abs(x-y) for x,y in zip(decoded,r['input'])]
  if [sum(e*e for e in dif),max(dif)]!=r['scores'][4*i+2:4*i+4]:res['official_decoder_mismatches']+=1
print(json.dumps(res,indent=2))
