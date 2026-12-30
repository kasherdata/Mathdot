from PIL import Image,ImageDraw,ImageFont
import glob
F=lambda s,b=1:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if b else ''),s)
def sheet(out,cols,rows,W,crop=None,left=0):
 T=78;ims=[[Image.open(p).convert('RGB') if p else None for p in r[1]] for r in rows]
 w,h=W,int(W*(crop[3]-crop[1])/(crop[2]-crop[0])) if crop else W
 S=Image.new('RGB',(left+len(cols)*(w+8)+8,T+len(rows)*(h+8)),(245,243,238));d=ImageDraw.Draw(S)
 for i,(a,b) in enumerate(cols):
  x=left+8+i*(w+8);d.text((x,12),a,font=F(20),fill=(20,20,30));d.text((x,42),b,font=F(16,0),fill=(70,70,80))
 for j,r in enumerate(rows):
  y=T+j*(h+8)
  if left: 
   for k,t in enumerate(r[0].split('\n')): d.text((10,y+10+k*24),t,font=F(17,k==0),fill=(20,20,30))
  for i,im in enumerate(ims[j]):
   if im is None: continue
   if crop: im=im.crop(crop)
   S.paste(im.resize((w,h),Image.LANCZOS),(left+8+i*(w+8),y))
   cap=r[2][i] if len(r)>2 else None
   if cap: 
    x=left+8+i*(w+8)+8;tw=d.textlength(cap,font=F(15));d.rectangle((x-4,y+h-30,x+tw+4,y+h-6),fill=(255,255,255));d.text((x,y+h-28),cap,font=F(15),fill=(150,20,20) if 'refuse' in cap else (20,20,30))
 S.save(out,quality=90);print(out,S.size)
s='shots/'
sheet('panel.jpg',[('Original','8,192 triangles'),("Dot's version",'128 triangles'),("Godot's own version",'256 triangles, made on import'),('No real grooves','2 triangles, normal + height map')],
 [('',[s+f'p_{k}0.png' for k in 'abcd']),('',[s+f'p_{k}1.png' for k in 'abc']+[None])],400)
R=[('Column,\nstraight grooves','column_straight_flutes',"1,920 triangles",'2,304 triangles'),('Panel, grooves\nwith round ends','flutes_with_round_ends','it refuses this shape','2,048 triangles'),('Bricks','bricks','it refuses this shape','2,048 triangles'),('Carved rosette','carved_rosette','it refuses this shape','2,048 triangles'),('Staggered\nroof tiles','roof_staggered_tiles','it refuses this shape','2,048 triangles')]
D=[36864]+[32768]*4
sheet('shapes.jpg',[('Original','33,000 to 37,000 triangles'),("Dot's method",'its best try with up to 2,048'),("Godot's own version",'the one near 2,048')],[(n,[s+f'{f}.{k}.png' for k in('den','dot','god')],(None,a,b)) for n,f,a,b in R],330,left=190)
