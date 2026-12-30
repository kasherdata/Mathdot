import json
from pathlib import Path
p=Path(__file__).resolve().parent
d={'old':{},'native':{}}
for asset in ['wood_floor','fabric_leather_01','denim_fabric','rock_04','ToyCar']:
 q=json.loads((p/('prior-baseline-'+asset+'.json')).read_text());d['old'][asset]=q['old'];d['native'][asset]=q['native']
for name,assets in [('corrected-wood',['wood_floor']),('corrected-fabric',['fabric_leather_01','denim_fabric']),('corrected-rock-ood',['rock_04','ToyCar'])]:
 (p/(name+'.txt')).write_text(''.join('ROW='+json.dumps({a:d['old'][a]})+'\n' for a in assets))
(p/'native-mips.txt').write_text(''.join('ROW='+json.dumps({a:v})+'\n' for a,v in d['native'].items()))
