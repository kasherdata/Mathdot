import sys
from cmp import *
from PIL import ImageDraw,ImageFont
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
def pic(f,ss,z,box=None):
    a=load(f,ss);im=Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8))
    if box:im=im.crop(box)
    return im.resize((int(im.width*z),int(im.height*z)),Image.LANCZOS if z<1 else Image.BICUBIC)
def pair(n,title,ss=4,z=2,off='off',on='on',box=None):
    a,b=(pic(f'o/A_{n}{k}.png',ss,z,box) for k in(0,1));W=Image.new('RGB',(a.width*2+8,a.height+40),(18,18,18));W.paste(a,(0,40));W.paste(b,(a.width+8,40));d=ImageDraw.Draw(W);d.text((10,6),f'{title}: {off}',font=F,fill=(255,255,255));d.text((a.width+18,6),on,font=F,fill=(255,220,120));return W
if __name__=='__main__':
    for n in sys.argv[1:]:pair(n,n,*((3,1) if n=='night' else (4,2))).save(f'o/P_{n}.png')
