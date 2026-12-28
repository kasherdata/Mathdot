from pathlib import Path
import json,sys
p=Path(sys.argv[1]);raw=(p/'input.bin').read_bytes();oracle=json.loads((p/'oracle.json').read_text())['oracle']
assert len(raw)==len(oracle)*128
count=262144
for name,status in [('common',1),('mixed',2),('refused',0)]:
 rows=[raw[i*128:(i+1)*128] for i,z in enumerate(oracle) if z['status']==status]
 assert rows
 block=b''.join(rows)
 n,rest=divmod(count,len(rows))
 with (p/f'timing_{name}.bin').open('xb') as f:
  for _ in range(n):f.write(block)
  f.write(b''.join(rows[:rest]))
 assert (p/f'timing_{name}.bin').stat().st_size==count*128
 print(name,len(rows),count)
