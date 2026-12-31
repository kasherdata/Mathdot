import sys,math,json,statistics
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
d=Path(sys.argv[1])
if sys.argv[2]=='prepare':
 for typ in ('checker','smooth'):
  im=Image.new('RGB',(1024,1024));pix=im.load()
  for y in range(1024):
   for x in range(1024):
    if typ=='checker':
     a=226 if ((x//16+y//16)&1) else 29
     pix[x,y]=(a,255-a,80 if x%64<4 else a)
    else:
     p=math.sin(2*math.pi*(x/64+y/123));q=math.sin(2*math.pi*(x/103-y/51))
     pix[x,y]=(round(127+100*p),round(127+100*q),round(127+80*(p*q)))
  im.save(d/(typ+'.png'))
else:
 rows=[]
 for fam,lvl,w in [('localized',1,'1.0'),('smooth',2,'4.0'),('high_freq',3,'1.0'),('diagonal',3,'1.0')]:
  for typ in ('checker','smooth'):
   ims=[Image.open(d/f'{fam}-{typ}-{v}.png').convert('RGB') for v in ('full','old','new')]
   rr=[]
   for im in ims[1:]:
    diff=ImageChops.difference(ims[0],im);st=ImageStat.Stat(diff)
    rr.append({'rms_codes':math.sqrt(sum(x*x for x in st.rms)/3),'mae_codes':sum(st.mean)/3,'peak':max(max(x) for x in diff.getextrema())})
   rows.append({'family':fam,'lod':lvl,'weight':w,'texture':typ,'old':rr[0],'new':rr[1]})
 (d/'render_metrics.json').write_text(json.dumps(rows,indent=2))
 print(json.dumps(rows))
