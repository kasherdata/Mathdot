import json
r=json.load(open('receipt.json'))['rows']
with open('timing.txt','w') as f:
 for c in r:
  if c['fam']=='ordinary':
   print(c['fam'],c['input'][10],c['input'][14],c['new'],file=f)
