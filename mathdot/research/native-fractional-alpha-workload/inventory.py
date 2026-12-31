from pathlib import Path
from PIL import Image
from collections import Counter
import sys, json
for arg in sys.argv[1:]:
    c=Counter()
    for p in Path(arg).rglob('*'):
        if p.suffix.lower() not in ('.png','.webp','.tga','.jpg','.jpeg','.bmp'): continue
        if any(b in str(p).lower() for b in ('adult','nsfw','intimate','nude','sex_scene')): continue
        try:
            with Image.open(p) as im:
                c['images']+=1
                w,h=im.size
                if not(4<=w<=4096 and 4<=h<=4096) or (w&(w-1)) or (h&(h-1)): continue
                c['eligible_shape']+=1
                bands=0
                for band in im.getbands():
                    if band not in ('R','G','B','L','A'): continue
                    hh=im.getchannel(band).histogram()
                    if len(hh)==256 and hh[0]>0 and hh[255]>0 and sum(hh[1:255])==0: bands+=1
                if bands:
                    c['binary_images']+=1
                    c['binary_bands']+=bands
        except Exception:
            c['decode_error']+=1
    print(json.dumps(dict(c),sort_keys=True))
