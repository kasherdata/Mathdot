from pathlib import Path
import sys
p=Path(sys.argv[1]);data=(p/'query.bin').read_bytes();assert len(data)==4096*16
with (p/'query-timing.bin').open('xb') as f:f.write(data*64)
