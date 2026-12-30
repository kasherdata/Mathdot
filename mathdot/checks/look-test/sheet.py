import sys
from PIL import Image,ImageDraw,ImageFont
# sheet.py out cols "label=path"...
out,cols=sys.argv[1],int(sys.argv[2]); it=[a.split('=',1) for a in sys.argv[3:]]
im=[Image.open(p).convert('RGB') for _,p in it]; w=max(i.width for i in im);h=max(i.height for i in im); rows=-(-len(im)//cols)
f=ImageFont.load_default(20); S=Image.new('RGB',(cols*w+(cols-1)*6,rows*(h+30)),(20,20,20)); d=ImageDraw.Draw(S)
for k,((l,_),i) in enumerate(zip(it,im)):
    x,y=k%cols*(w+6),k//cols*(h+30); S.paste(i,(x,y+30)); d.text((x+8,y+3),l,font=f,fill=(255,255,255))
S.save(out)
