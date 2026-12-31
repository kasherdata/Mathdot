from sheet import *
import os
a=load('o/A_full.png',2);h,w,_=a.shape;yy,xx=np.mgrid[0:h,0:w];r=np.hypot((xx-1010)/w*1.0,(yy-545)/h*.72)
t=np.clip((r-.17)/(.52-.17),0,1);t=(t*t*(3-2*t))[...,None];l=lum(a)[...,None];b=l+(a-l)*(1-.38*t);b=b*(1-.24*t);b=b+(0)*t
for k,v in((0,a),(1,b)):Image.fromarray(np.clip(v+.5,0,255).astype(np.uint8)).save(f'o/A_calm{k}.png')
V=[Image.open(f'v{k}/045.png') for k in(0,1)]
for k in(0,1):V[k].save(f'o/A_walk{k}.png')
P=[pair('night','1  Light he carries, in the dark',3,1,'without','with, and it casts shadows'),pair('spell','2  Spell','4' and 4,2,'only glows','really lights the scene'),
pair('walk','3  Walking','2' and 2,2,'nothing reacts','cape, dust, prints, grass'),pair('marble','4  Polished floor',4,2,'without','mirrors the people'),
pair('bump','5  Cobbles',4,2,'painted flat','really raised'),pair('calm','6  Whole picture',1,.5,'as it is','calmer toward the edges'),
pair('light','7  Edge light by day',4,2,'without','with'),pair('shade','8  In shade',4,2,'dark only at the feet','wide soft darkening')]
h=max(p.height for p in P);W=Image.new('RGB',(P[0].width*2+24,(h+16)*4),(60,60,60))
for i,p in enumerate(P):W.paste(p,((i%2)*(p.width+24),(i//2)*(h+16)))
print(W.size);D='/mnt/project-files/novel-math/';W.save(D+'hero-aura.png');W.resize((W.width//2,W.height//2),Image.LANCZOS).save('o/sheet_small.png')
sys.exit()
os.makedirs('vf',exist_ok=True)
for i in range(120):
    I=[Image.fromarray(np.clip(load(f'v{k}/{i:03d}.png',2)+.5,0,255).astype(np.uint8)).resize((960,540),Image.BICUBIC) for k in(0,1)]
    X=Image.new('RGB',(1928,584),(18,18,18));X.paste(I[0],(0,44));X.paste(I[1],(968,44));d=ImageDraw.Draw(X);d.text((12,8),'Nothing reacts',font=F,fill=(255,255,255));d.text((980,8),'Cape, dust, footprints and grass react',font=F,fill=(255,220,120));X.save(f'vf/{i:03d}.png')
