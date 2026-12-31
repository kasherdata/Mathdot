import sys; sys.path.insert(0,'/tmp/w')
from lib import *
from PIL import ImageDraw,ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
def cyc(k):
    c=exr(f'/tmp/w/out/c_{k}.exr'); e=exr(f'/tmp/w/out/e_{k}.exr'); m=np.load('/tmp/w/masks.npz')['eye']
    from scipy.ndimage import binary_dilation,gaussian_filter
    w=gaussian_filter(binary_dilation(m,iterations=2).astype('f'),1)[...,None]*(e.sum(2,keepdims=True)>0); return c*(1-w)+e*w
T=['Mathdot today','Cloud Claude\'s skin, hair and eyes','+ real strands (test)','Blender Cycles']
I={k:[tone(exr(f'/tmp/w/out/{k[0]}_{n}.exr')*10) for n in('today','new','strands')]+[tone(cyc(k))] for k in('day','lamp')}
def grid(box,size,p,W=2):
    x0,y0,x1,y1=box; w,h=size; H=52; im=Image.new('RGB',(4*w+3*6,2*h+6+H),'#111'); d=ImageDraw.Draw(im)
    for r,k in enumerate(('day','lamp')):
        for c in range(4): im.paste(Image.fromarray(I[k][c][y0:y1,x0:x1]).resize((w,h),Image.LANCZOS),(c*(w+6),H+r*(h+6)))
    for c in range(4): d.text((c*(w+6)+w/2,H/2),T[c],font=F(26),fill='white',anchor='mm')
    im.save(p,quality=92)
grid((400,120,1260,1080),(774,864),'/mnt/project-files/skin-and-hair/skin-and-hair-side-by-side.jpg')
grid((760,340,1220,800),(780,780),'/mnt/project-files/skin-and-hair/skin-and-eyes-close.jpg')
