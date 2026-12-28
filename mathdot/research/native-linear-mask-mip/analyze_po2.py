from pathlib import Path
import json,struct,sys
p=Path(sys.argv[1]);o=json.loads((p/'oracle.json').read_text())['oracle'];b=(p/'gpu-mask-precise-po2.bin').read_bytes();base=(p/'gpu-mask-precise.bin').read_bytes();assert len(b)==len(o)*32==len(base)
s={'max_manual_mod':0,'max_manual_po2':0,'max_po2_vs_mod':0,'max_po2_color_error':0,'po2_worse_vs_hw':0,'po2_better_vs_hw':0,'po2_equal':0,'parity_other_channels':0}
for i,q in enumerate(o):
 a=struct.unpack_from('<8f',b,i*32);old=struct.unpack_from('<8f',base,i*32)
 s['parity_other_channels']+=sum(a[k]!=old[k] for k in range(6))
 m=abs(a[5]-q['p']);e=abs(a[6]-q['p']);hw=abs(a[3]-q['p']);s['max_manual_mod']=max(s['max_manual_mod'],m);s['max_manual_po2']=max(s['max_manual_po2'],e);s['max_po2_vs_mod']=max(s['max_po2_vs_mod'],abs(a[6]-a[5]));s['max_po2_color_error']=max(s['max_po2_color_error'],e*max(q['sensitivity'].values()))
 if e>hw+1e-12:s['po2_worse_vs_hw']+=1
 elif e<hw-1e-12:s['po2_better_vs_hw']+=1
 else:s['po2_equal']+=1
print(json.dumps(s))
