import os,sys,base64,json
from PIL import Image,ImageDraw,ImageFont
p=sys.argv[1];out=p
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
def sheet(directory,view,groups,name,caption):
 r=json.load(open(directory+'/results.json'))[view];n=Image.open(directory+f'/{view}-{groups[0][0][0]}.png').width
 # 160px source remains native pixel count; scale only display sheet by nearest 2x for legibility
 sc=2 if n==160 else 1;w=n*sc
 ncols=max(map(len,groups))
 im=Image.new('RGB',(w*ncols,(w+52)*len(groups)+32),(15,18,23));d=ImageDraw.Draw(im);d.text((8,8),caption,font=font,fill='white')
 for i,g in enumerate(groups):
  for j,(k,label) in enumerate(g):
   x=j*w;y=32+i*(w+52);d.text((x+5,y+4),label,font=font,fill='white')
   pic=Image.open(directory+f'/{view}-{k}.png').convert('RGB')
   if sc>1:pic=pic.resize((w,w),Image.Resampling.NEAREST)
   im.paste(pic,(x,y+26));err=r['metrics'][str(k)]['display_rmse']
   d.text((x+5,y+29+w),'Display RMS '+f'{err:.4f}',font=small,fill='#b9c1cb')
 jpgname=out+'/'+name+'.jpg';im.save(jpgname,quality=94,subsampling=0)
 raw=base64.b64encode(open(jpgname,'rb').read()).decode();W,H=im.size
 open(out+'/'+name+'.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}"><image width="{W}" height="{H}" xlink:href="data:image/jpeg;base64,{raw}"/></svg>')
sheet(p,1,[[('opaque','Ordinary opaque'),('0','Entry refraction'),('12','12 internal hits'),('96','96-hit reference')],[('3','3 internal hits'),('48','48 internal hits'),('nondisp','No dispersion'),('adaptive','Adaptive tail stop')]],'gem-oblique','Actual CPU optical rays | oblique, authored n=1.76 | 160px native')
sheet(p+'/high',0,[[('opaque','Ordinary opaque'),('0','Entry refraction'),('12','12 internal hits'),('256','256-hit reference')],[('48','48 internal hits'),('spectral3','3 wavelengths'),('spectral5','5 wavelengths'),('adaptive','Adaptive tail stop')]],'gem-high','Actual CPU optical rays | high-IOR crown | 256px native; 9-wavelength reference')
